"""Voice / typed navigation commands in English, Hindi (incl. romanised), Kannada, Tamil and Telugu.

Two stages:
1. High-precision rules over normalised text (whole-utterance phrases for stop/repeat/back,
   verb + target patterns for navigation, calls, maps and language switches).
2. Nearest-neighbour over a multilingual-e5 exemplar bank (ai_server/data/intent_exemplars.json)
   for short paraphrases, with a similarity threshold and a margin over the "chat" class so real
   health and scheme questions are not mistaken for commands.
Anything uncertain is "chat": answering a question is always a safe default.
"""

from __future__ import annotations

import json
import logging
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import numpy as np

from .config import LANGUAGES
from .text import plain, stem_phrase

log = logging.getLogger("sehat.intents")


class Embedder(Protocol):
    def encode_queries(self, texts: list[str]) -> np.ndarray: ...


# ------------------------------------------------------------------ lexicons

FILLERS = {
    "please", "pls", "plz", "kindly", "now", "ok", "okay", "hey", "hi", "hello", "sehat", "saathi", "saathy",
    "sathi", "assistant", "ji", "jee", "kripya", "zara", "jara", "bhai", "just", "can", "you", "could", "will",
    "would", "the", "for", "me", "us", "to", "a", "an", "app", "page", "screen", "section", "tab",
    "कृपया", "ज़रा", "जरा", "अब", "जी", "भाई", "सेहत", "साथी", "ओके", "प्लीज़", "प्लीज",
    "ದಯವಿಟ್ಟು", "ಸ್ವಲ್ಪ", "ಈಗ", "ಸರಿ",
    "தயவுசெய்து", "கொஞ்சம்", "இப்போ", "இப்போது", "சரி",
    "దయచేసి", "కొంచెం", "ఇప్పుడు", "సరే",
}

STOP_PHRASES = [
    "stop", "stop it", "stop talking", "stop speaking", "be quiet", "quiet", "shut up", "enough", "silence",
    "pause", "cancel", "that's enough", "thats enough", "that is enough", "stop stop",
    "रुको", "रुकिए", "रुक जाओ", "रुक जाइए", "बस", "बस करो", "बस कीजिए", "चुप", "चुप हो जाओ", "बंद करो",
    "बोलना बंद करो", "ठहरो", "रोको", "स्टॉप",
    "ruko", "rukiye", "ruk jao", "ruk jaiye", "bas", "bas karo", "bas kijiye", "chup", "chup ho jao",
    "band karo", "bolna band karo", "thehro", "roko", "bas bas",
    "ನಿಲ್ಲಿಸು", "ನಿಲ್ಲಿಸಿ", "ಸಾಕು", "ಸುಮ್ಮನಿರು", "ಸುಮ್ಮನಿರಿ", "ನಿಲ್ಲು", "ಮಾತು ನಿಲ್ಲಿಸು", "ಮಾತನಾಡಬೇಡ", "ಸ್ಟಾಪ್",
    "நிறுத்து", "நிறுத்துங்கள்", "நிறுத்துங்க", "போதும்", "அமைதி", "பேசாதே", "நில்", "பேசுவதை நிறுத்து", "ஸ்டாப்",
    "ఆపు", "ఆపండి", "చాలు", "ఆగు", "ఆగండి", "మాట్లాడటం ఆపు", "నిశ్శబ్దం", "ఆపేయి", "స్టాప్",
]
REPEAT_PHRASES = [
    "repeat", "repeat that", "repeat it", "repeat please", "say again", "say that again", "say it again",
    "once more", "again", "pardon", "what did you say", "come again", "one more time", "tell me again",
    "फिर से बोलो", "दोबारा बोलो", "फिर से कहो", "दोबारा", "फिर से", "फिर से बताओ", "दोहराओ", "दोहराइए",
    "क्या कहा", "एक बार और", "फिर से बोलिए", "दोबारा बताइए",
    "phir se bolo", "fir se bolo", "dobara bolo", "dobara", "phir se", "fir se", "repeat karo",
    "phir se batao", "kya kaha", "ek baar aur", "dobara batao", "phir se boliye",
    "ಮತ್ತೆ ಹೇಳು", "ಮತ್ತೆ ಹೇಳಿ", "ಮತ್ತೊಮ್ಮೆ ಹೇಳಿ", "ಇನ್ನೊಮ್ಮೆ ಹೇಳಿ", "ಮತ್ತೆ", "ಪುನರಾವರ್ತಿಸು", "ಏನು ಹೇಳಿದಿರಿ",
    "ಇನ್ನೊಂದು ಸಲ ಹೇಳಿ", "ಮತ್ತೊಮ್ಮೆ",
    "மீண்டும் சொல்", "மீண்டும் சொல்லுங்கள்", "மறுபடி சொல்லு", "மறுபடியும் சொல்லுங்க", "திரும்பச் சொல்",
    "மீண்டும்", "இன்னொரு முறை சொல்லுங்கள்", "என்ன சொன்னீர்கள்", "மறுபடியும்", "திரும்ப சொல்லுங்க",
    "మళ్ళీ చెప్పు", "మళ్లీ చెప్పు", "మళ్ళీ చెప్పండి", "మళ్లీ చెప్పండి", "ఇంకోసారి చెప్పు", "మళ్ళీ", "మళ్లీ",
    "మరోసారి చెప్పండి", "ఏమన్నారు", "ఇంకొకసారి చెప్పండి",
]
CLEAR_PHRASES = [
    "clear chat", "clear the chat", "clear conversation", "clear the conversation", "new chat", "start over",
    "start again", "delete chat", "delete the chat", "reset chat", "reset", "clear history", "clear everything",
    "fresh start", "new conversation", "erase chat",
    "चैट साफ़ करो", "चैट साफ करो", "बातचीत मिटाओ", "नई बातचीत", "नया चैट", "सब मिटा दो", "चैट हटाओ",
    "चैट डिलीट करो", "बातचीत साफ़ करो", "शुरू से शुरू करो",
    "chat clear karo", "chat saaf karo", "chat saf karo", "nayi baat", "nayi baatchit", "naya chat",
    "sab mita do", "chat delete karo", "chat hatao", "shuru se karo", "baatchit mitao",
    "ಚಾಟ್ ಅಳಿಸು", "ಚಾಟ್ ಅಳಿಸಿ", "ಹೊಸ ಚಾಟ್", "ಸಂಭಾಷಣೆ ಅಳಿಸಿ", "ಎಲ್ಲಾ ಅಳಿಸು", "ಮೊದಲಿನಿಂದ ಶುರು ಮಾಡು",
    "ಚಾಟ್ ಕ್ಲಿಯರ್ ಮಾಡು", "ಹೊಸ ಸಂಭಾಷಣೆ",
    "அரட்டையை அழி", "புதிய அரட்டை", "உரையாடலை அழி", "எல்லாவற்றையும் அழி", "முதலிலிருந்து தொடங்கு",
    "சாட் கிளியர் செய்", "புதிய உரையாடல்", "சாட்டை அழி",
    "చాట్ క్లియర్ చేయి", "చాట్ క్లియర్ చెయ్యి", "కొత్త చాట్", "సంభాషణ తొలగించు", "అన్నీ తుడిచివేయి",
    "మొదటి నుండి మొదలుపెట్టు", "చాట్ తొలగించు", "కొత్త సంభాషణ",
]
BACK_PHRASES = [
    "back", "go back", "previous screen", "previous page", "take me back", "return", "back please",
    "go to previous", "one step back", "back to the previous page", "back to the previous screen", "go back one screen",
    "go back one page", "go back a page", "go back a screen", "back one page", "back one screen", "previous",
    "go to the previous page", "go to the previous screen",
    "वापस जाओ", "पीछे जाओ", "वापस", "पीछे", "पिछली स्क्रीन", "वापस चलो", "पिछला पेज", "वापस जाइए",
    "wapas jao", "vapas jao", "wapas", "vapas", "peeche jao", "piche jao", "back jao", "pichli screen",
    "wapas chalo", "peeche", "पीछे चलो", "पिछले पेज पर जाओ", "पिछली स्क्रीन पर जाओ", "peeche chalo", "piche chalo",
    "pichhle page pe jao", "pichle page pe jao", "pichhle page par jao", "pichli screen pe jao", "pichhli screen pe jao",
    "wapas le chalo", "vapas le chalo",
    "ಹಿಂದೆ ಹೋಗು", "ಹಿಂದೆ ಹೋಗಿ", "ಹಿಂದಕ್ಕೆ", "ವಾಪಸ್", "ಹಿಂದಿನ ಪುಟ", "ಹಿಂದೆ", "ಹಿಂದಿನ ಪರದೆ", "ಹಿಂದಕ್ಕೆ ಹೋಗು",
    "ಹಿಂದಕ್ಕೆ ಹೋಗಿ", "ಹಿಂದಿನ ಪೇಜ್", "ಹಿಂದಿನ ಪೇಜ್ಗೆ ಹೋಗು", "ಹಿಂದಿನ ಪುಟಕ್ಕೆ ಹೋಗು", "ವಾಪಸ್ ಹೋಗು", "ಬ್ಯಾಕ್",
    "பின்னாடி போ", "பின்னாடி போங்க", "பின்னாடி", "திரும்பி போ", "திரும்பி போங்க", "முந்தின பக்கம்",
    "முந்தின பக்கத்துக்கு போ", "முன்னாடி இருந்த பக்கத்துக்கு போ", "முன்னாடி இருந்த பக்கம்", "முந்தைய பக்கத்துக்கு போ",
    "பேக் போ", "பேக்", "முன்னாடி பக்கம்", "திரும்பிப் போங்க",
    "பின்னால் செல்", "பின்னே போ", "திரும்பிப் போ", "முந்தைய பக்கம்", "பின்னால்", "பின்னால் போ", "முந்தைய திரை",
    "వెనక్కి పో", "వెనక్కి పోండి", "వెనక్కు", "ఇంతకు ముందు పేజీకి వెళ్ళు", "ముందు పేజీకి వెళ్ళు",
    "మునుపటి పేజీకి వెళ్ళు", "వెనక్కి వెళ్ళిపో", "బ్యాక్", "వెనక్కి వెళ్లు",
    "వెనక్కి వెళ్ళు", "వెనక్కి", "వెనుకకు", "మునుపటి పేజీ", "వెనక్కి వెళ్ళండి", "వెనక్కు వెళ్ళు", "మునుపటి స్క్రీన్",
]

OPEN_VERBS = [
    "open", "show", "go to", "go back to", "goto", "take me to", "display", "navigate to", "launch", "switch to", "bring up",
    "let me see", "i want to see", "see", "view", "move to", "jump to", "visit",
    "खोलो", "खोलिए", "खोलें", "खोल", "दिखाओ", "दिखाइए", "दिखाएं", "दिखाएँ", "दिखा", "ले चलो", "पर जाओ",
    "में जाओ", "पे जाओ", "चलो", "देखना है", "ओपन",
    "kholo", "kholiye", "khol", "dikhao", "dikhaiye", "dikha", "le chalo", "pe jao", "par jao", "mein jao",
    "me jao", "chalo", "dekhna hai", "dekhao",
    "ತೆರೆ", "ತೆರೆಯಿರಿ", "ತೆರೆಯು", "ತೋರಿಸು", "ತೋರಿಸಿ", "ತೋರ್ಸು", "ಹೋಗು", "ಹೋಗಿ", "ಓಪನ್", "ನೋಡಬೇಕು",
    "திற", "திறந்து", "திறக்க", "திறங்க", "காட்டு", "காட்டுங்கள்", "காட்டுங்க", "காண்பி", "க்குப் போ", "க்கு போ",
    "ஓப்பன்",
    "பார்க்கணும்",
    "తెరువు", "తెరవండి", "తెరిచి", "తెరువ", "చూపించు", "చూపించండి", "చూపు", "చూపండి", "వెళ్ళు", "వెళ్ళండి",
    "ఓపెన్", "చూడాలి",
]
SCREEN_WORDS: dict[str, list[str]] = {
    "schemes": ["scheme", "schemes", "yojana", "yojna", "yojanas", "government schemes", "sarkari yojana",
                "योजना", "योजनाएं", "योजनाएँ", "योजनाओं", "स्कीम", "सरकारी योजना",
                "ಯೋಜನೆ", "ಯೋಜನೆಗಳು", "ಯೋಜನೆಗಳನ್ನು", "ಸ್ಕೀಮ್",
                "திட்ட", "திட்டங்கள்", "திட்டங்களை", "திட்டம்", "ஸ்கீம்",
                "పథక", "పథకాలు", "పథకాల", "స్కీమ్", "స్కీములు"],
    "health": ["health topics", "health topic", "health info", "health information", "health tips", "health",
               "health library", "sehat jankari", "swasthya jankari",
               "स्वास्थ्य जानकारी", "सेहत की जानकारी", "स्वास्थ्य विषय", "स्वास्थ्य", "सेहत", "हेल्थ",
               "ಆರೋಗ್ಯ ಮಾಹಿತಿ", "ಆರೋಗ್ಯ ವಿಷಯ", "ಆರೋಗ್ಯ", "ಹೆಲ್ತ್",
               "சுகாதார தகவல்", "உடல்நலத் தகவல்", "சுகாதாரத் தலைப்பு", "சுகாதார", "உடல்நல", "ஹெல்த்",
               "ఆరోగ్య సమాచారం", "ఆరోగ్య అంశాలు", "ఆరోగ్య", "హెల్త్"],
    "hospitals": ["hospitals", "hospital list", "hospital page", "hospital", "aspatal", "hospitals list",
                  "अस्पताल", "अस्पतालों", "हॉस्पिटल",
                  "ಆಸ್ಪತ್ರೆ", "ಆಸ್ಪತ್ರೆಗಳು", "ಆಸ್ಪತ್ರೆಗಳ", "ಹಾಸ್ಪಿಟಲ್",
                  "மருத்துவமனை", "மருத்துவமனைகள்", "ஆஸ்பத்திரி", "ஹாஸ்பிடல்",
                  "ఆసుపత్రి", "ఆసుపత్రులు", "ఆసుపత్రుల", "హాస్పిటల్"],
    "emergency": ["emergency", "emergency help", "emergency numbers", "sos", "imergency",
                  "आपातकाल", "आपातकालीन", "इमरजेंसी", "एमरजेंसी",
                  "ತುರ್ತು", "ಎಮರ್ಜೆನ್ಸಿ",
                  "அவசர", "அவசரம்", "எமர்ஜென்சி",
                  "అత్యవసర", "ఎమర్జెన్సీ"],
    "settings": ["settings", "setting", "options", "preferences", "setting page",
                 "सेटिंग", "सेटिंग्स", "सेटिंग्ज़",
                 "ಸೆಟ್ಟಿಂಗ್", "ಸೆಟ್ಟಿಂಗ್ಸ್", "ಸೆಟ್ಟಿಂಗ್‌ಗಳು",
                 "அமைப்பு", "அமைப்புகள்", "செட்டிங்", "செட்டிங்ஸ்",
                 "సెట్టింగ్", "సెట్టింగ్స్", "సెట్టింగులు", "సెట్టింగ్‌లు"],
    "chat": ["chat", "home", "assistant", "main screen", "home screen", "talk screen",
             "होम", "चैट", "मुख्य स्क्रीन", "बातचीत",
             "ಚಾಟ್", "ಮುಖಪುಟ", "ಹೋಮ್",
             "முகப்பு", "அரட்டை", "சாட்", "ஹோம்",
             "చాట్", "హోమ్", "ముఖ్య పేజీ"],
}
# Strong question cues: if present (and no command verb), the utterance is a question → chat.
QUESTION_CUES = [
    "how", "why", "what", "when", "which", "who", "should", "is it", "are there", "am i", "eligible",
    "eligibility", "apply", "benefit", "benefits", "documents", "register", "cost", "free", "cover", "covers",
    "kaise", "kyon", "kyun", "kya", "kab", "kaun", "kitna", "kitne", "patra", "aavedan", "avedan", "milega",
    "कैसे", "क्यों", "क्या", "कब", "कौन", "कितना", "कितने", "पात्र", "आवेदन", "मिलेगा", "फायदा", "फ़ायदा",
    "ಹೇಗೆ", "ಏಕೆ", "ಯಾಕೆ", "ಏನು", "ಯಾವಾಗ", "ಯಾರು", "ಎಷ್ಟು", "ಅರ್ಹ", "ಅರ್ಜಿ", "ಸಿಗುತ್ತ", "ಯಾವುದು",
    "எப்படி", "ஏன்", "என்ன", "எப்போது", "யார்", "எவ்வளவு", "தகுதி", "விண்ணப்ப", "கிடைக்கும்",
    "ఎలా", "ఎందుకు", "ఏమిటి", "ఏమి", "ఎప్పుడు", "ఎవరు", "ఎంత", "అర్హ", "దరఖాస్తు", "వస్తుంది", "ఏంటి", "ఏది",
]
# Scheme names: questions mentioning a scheme by name are chat, never navigation.
NAMED_SCHEMES = [
    "ayushman", "ayushmaan", "pmjay", "pm jay", "pm-jay", "jan arogya", "arogya karnataka", "arogyasri",
    "aarogyasri", "janani", "jsy", "jssk", "matru vandana", "pmmvy", "abha", "cmchis", "chief minister",
    "mukhyamantri", "pmsby", "pmjjby", "jeevan jyoti", "suraksha bima", "e shram", "eshram", "ration card",
    "rbsk", "nikshay", "poshan", "anganwadi", "jan aushadhi", "janaushadhi", "golden card", "health card",
    "आयुष्मान", "जन आरोग्य", "जननी", "मातृ वंदना", "आभा", "राशन कार्ड", "गोल्डन कार्ड", "निक्षय", "जन औषधि",
    "मुख्यमंत्री", "पोषण",
    "ಆಯುಷ್ಮಾನ್", "ಆರೋಗ್ಯ ಕರ್ನಾಟಕ", "ಜನನಿ", "ಮಾತೃ ವಂದನ", "ಆಭಾ", "ರೇಷನ್ ಕಾರ್ಡ್", "ಜನ ಔಷಧಿ", "ಮುಖ್ಯಮಂತ್ರಿ",
    "ஆயுஷ்மான்", "ஜனனி", "மாத்ரு வந்தனா", "ரேஷன் கார்டு", "முதலமைச்சர்", "மக்களைத் தேடி", "ஜன் ஔஷதி",
    "ఆయుష్మాన్", "ఆరోగ్యశ్రీ", "ఆరోగ్య శ్రీ", "జనని", "మాతృ వందన", "రేషన్ కార్డు", "ముఖ్యమంత్రి", "జన ఔషధి",
]

CALL_VERBS = [
    "call", "dial", "phone", "ring", "contact", "get me", "bulao", "bulaiye", "bula do", "call karo",
    "call kar", "phone karo", "phone lagao", "lagao", "milao", "call kijiye",
    "कॉल", "फोन", "फ़ोन", "बुलाओ", "बुलाइए", "बुला दो", "लगाओ", "मिलाओ", "डायल",
    "ಕರೆ ಮಾಡಿ", "ಕರೆ ಮಾಡು", "ಕಾಲ್", "ಫೋನ್", "ಕರೆಸಿ", "ಕರೆಸು", "ಕರೆ", "ಕರೀರಿ", "ಕರೆಯಿರಿ", "ಕರ್ಸಿ", "ಕರೀ",
    "அழை", "அழைக்க", "அழையுங்கள்", "கால்", "போன்", "கூப்பிடு", "கூப்பிடுங்க", "வரவழை", "வரச்சொல்லு",
    "வர சொல்லு", "வரச் சொல்லு", "வரச்சொல்லுங்க", "கூப்டு", "கூப்டுங்க",
    "కాల్", "ఫోన్", "పిలువు", "పిలవండి", "పిలిపించు", "రప్పించు",
]
# "Need/send" verbs count as a call only together with an ambulance word or an explicit helpline number.
NEED_VERBS = ["need", "send", "want", "get", "chahiye", "bhejo", "चाहिए", "भेजो", "ಬೇಕು", "ಕಳುಹಿಸಿ", "வேண்டும்",
              "வேணும்", "அனுப்பு", "కావాలి", "పంపండి", "పంపు"]
# Words that may appear in a navigation command without changing its meaning.
NAV_SAFE_TOKENS = {
    "go", "take", "let", "want", "i", "see", "all", "list", "page", "screen", "government", "sarkari", "available",
    "my", "section", "tab", "menu", "of", "on", "ko", "ki", "ka", "ke", "do", "de", "dena", "please", "now",
    "information", "info", "topics", "topic", "tips", "numbers", "number", "help", "jankari", "wala", "wali",
    "back", "again", "main", "the", "to", "me", "for", "us", "show", "open", "lists", "pages", "options",
    "सरकारी", "सूची", "को", "की", "का", "के", "पर", "पे", "में", "मे", "से", "जाओ", "जाइए", "चलो", "करो", "दो", "दे",
    "दीजिए", "जानकारी", "वाला", "वाली", "पेज", "स्क्रीन", "मुझे", "सारी", "सभी", "सब", "लिस्ट", "नंबर", "मदद",
    "ಸರ್ಕಾರಿ", "ಪುಟ", "ಪಟ್ಟಿ", "ಮಾಹಿತಿ", "ನನಗೆ", "ಎಲ್ಲಾ", "ಪೇಜ್", "ಸಂಖ್ಯೆ", "ಸಹಾಯ", "ವಿಷಯ", "ವಿಷಯಗಳು",
    "அரசு", "பக்கம்", "பக்கத்தை", "பட்டியல்", "தகவல்", "தகவல்கள்", "எனக்கு", "எல்லா", "பேஜ்", "எண்கள்", "உதவி",
    "ప్రభుత్వ", "పేజీ", "జాబితా", "సమాచారం", "నాకు", "అన్ని", "పేజ్", "నంబర్లు", "సహాయం", "అంశాలు",
}
AMBULANCE_WORDS = ["ambulance", "ambulence", "ambulans", "एम्बुलेंस", "एंबुलेंस", "ऐम्बुलेंस", "ಆಂಬ್ಯುಲೆನ್ಸ್",
                   "ಆಂಬುಲೆನ್ಸ್", "ஆம்புலன்ஸ்", "அம்புலன்ஸ்", "అంబులెన్స్", "ఆంబులెన్స్"]
POLICE_WORDS = ["police", "पुलिस", "ಪೊಲೀಸ್", "காவல்", "போலீஸ்", "పోలీస్", "पोलिस"]
MANAS_WORDS = ["tele manas", "telemanas", "tele-manas", "mental health helpline", "टेली मानस", "टेलीमानस",
               "ಟೆಲಿ ಮಾನಸ್", "டெலி மனாஸ்", "టెలి మానస్"]
ALLOWED_NUMBERS = {"100", "101", "102", "104", "108", "112", "181", "1098", "14416", "15400", "1075"}
# Speech recognisers (IndicConformer in particular) write helpline numbers as words.
SPOKEN_NUMBERS: dict[str, list[str]] = {
    "108": ["one zero eight", "one oh eight", "one hundred eight", "one hundred and eight", "hundred and eight",
            "ek sau aath", "ek sau ath", "ek zero aath", "एक सौ आठ", "एक शून्य आठ", "एक जीरो आठ", "एक ज़ीरो आठ",
            "ಒಂದು ನೂರು ಎಂಟು", "ನೂರ ಎಂಟು", "ನೂರಾ ಎಂಟು", "ನೂರೆಂಟು", "ಒಂದು ಸೊನ್ನೆ ಎಂಟು",
            "நூற்றி எட்டு", "நூற்று எட்டு", "நூத்தி எட்டு", "நூற்றெட்டு", "ஒன்று பூஜ்ஜியம் எட்டு",
            "నూట ఎనిమిది", "నూటఎనిమిది", "నూటెనిమిది", "వంద ఎనిమిది", "ఒకటి సున్నా ఎనిమిది"],
    "112": ["one one two", "one hundred twelve", "one hundred and twelve", "ek sau barah", "एक सौ बारह",
            "एक एक दो", "ಒಂದು ನೂರು ಹನ್ನೆರಡು", "ನೂರ ಹನ್ನೆರಡು", "ನೂರಾ ಹನ್ನೆರಡು", "ಒಂದು ಒಂದು ಎರಡು",
            "நூற்றி பன்னிரண்டு", "நூற்று பன்னிரண்டு", "நூத்தி பன்னிரண்டு", "ஒன்று ஒன்று இரண்டு",
            "నూట పన్నెండు", "వంద పన్నెండు", "ఒకటి ఒకటి రెండు"],
}
NUMBER_WORDS = ["number", "नंबर", "ಸಂಖ್ಯೆ", "எண்", "నంబర్"]
# (Indic stems: ದ್ದರೆ covers ಇದ್ದರೆ / ಲಕ್ಷಣಗಳಿದ್ದರೆ, ந்தால் covers இருந்தால் / வந்தால்)
CONDITIONAL_CUES = ["if", "agar", "अगर", "यदि", "karna chahiye", "करना चाहिए", "ದ್ದರೆ", "ந்தால்", "வேண்டுமா",
                    "ఉంటే", "చేయాలా", "ಮಾಡಿದ್ರೆ", "ಮಾಡಿದರೆ", "பண்ணா", "செஞ்சா", "చేస్తే"]
# Cost / payment questions about a helpline are questions, never a call ("does calling 108 cost money?").
COST_WORDS = ["cost", "costs", "charge", "charges", "money", "fee", "fees", "paisa", "paise", "पैसे", "पैसा", "शुल्क",
              "मुफ्त", "मुफ़्त", "ದುಡ್ಡು", "ಹಣ", "ಉಚಿತ", "ಶುಲ್ಕ", "காசு", "பணம்", "இலவச", "கட்டணம்", "డబ్బు", "ఉచిత",
              "ఛార్జ్", "రుసుము"]

FACILITY_WORDS: list[tuple[str, str]] = [
    # (phrase, english facility)
    ("jan aushadhi", "Jan Aushadhi Kendra"), ("जन औषधि", "Jan Aushadhi Kendra"),
    ("primary health centre", "primary health centre"), ("primary health center", "primary health centre"),
    ("phc", "primary health centre"), ("chc", "community health centre"), ("health centre", "health centre"),
    ("health center", "health centre"), ("hospital", "hospital"), ("hospitals", "hospital"),
    ("aspatal", "hospital"), ("aspataal", "hospital"), ("davakhana", "clinic"), ("dawakhana", "clinic"),
    ("clinic", "clinic"), ("dispensary", "dispensary"), ("doctor", "doctor"), ("pharmacy", "pharmacy"),
    ("medical shop", "pharmacy"), ("medical store", "pharmacy"), ("chemist", "pharmacy"),
    ("अस्पताल", "hospital"), ("हॉस्पिटल", "hospital"), ("दवाखाना", "clinic"), ("क्लिनिक", "clinic"),
    ("डॉक्टर", "doctor"), ("मेडिकल स्टोर", "pharmacy"), ("दवा की दुकान", "pharmacy"),
    ("स्वास्थ्य केंद्र", "health centre"), ("पीएचसी", "primary health centre"),
    ("ಆಸ್ಪತ್ರೆ", "hospital"), ("ಹಾಸ್ಪಿಟಲ್", "hospital"), ("ಕ್ಲಿನಿಕ್", "clinic"), ("ವೈದ್ಯರ", "doctor"),
    ("ಡಾಕ್ಟರ್", "doctor"), ("ಔಷಧಿ ಅಂಗಡಿ", "pharmacy"), ("ಮೆಡಿಕಲ್", "pharmacy"), ("ಆರೋಗ್ಯ ಕೇಂದ್ರ", "health centre"),
    ("மருத்துவமனை", "hospital"), ("ஆஸ்பத்திரி", "hospital"), ("ஹாஸ்பிடல்", "hospital"), ("கிளினிக்", "clinic"),
    ("மருத்துவர்", "doctor"), ("டாக்டர்", "doctor"), ("மருந்தகம்", "pharmacy"), ("மருந்துக் கடை", "pharmacy"),
    ("மருந்து கடை", "pharmacy"), ("சுகாதார நிலைய", "health centre"),
    ("ఆసుపత్రి", "hospital"), ("హాస్పిటల్", "hospital"), ("దవాఖాన", "hospital"), ("క్లినిక్", "clinic"),
    ("డాక్టర్", "doctor"), ("వైద్యుడ", "doctor"), ("మందుల షాపు", "pharmacy"), ("మెడికల్ షాప్", "pharmacy"),
    ("ఆరోగ్య కేంద్ర", "health centre"),
]
GOVERNMENT_WORDS = ["government", "govt", "sarkari", "सरकारी", "ಸರ್ಕಾರಿ", "அரசு", "ప్రభుత్వ"]
NEAR_CUES = [
    "near", "nearby", "nearest", "closest", "around", "close to", "near me", "find", "locate", "search",
    "where is", "where can i find", "where's", "in my area", "directions",
    "paas", "pass", "najdeek", "nazdeek", "najdiki", "nazdiki", "kahan", "kaha hai", "dhundo", "dhoondo", "dhundho",
    "पास", "नज़दीक", "नजदीक", "नज़दीकी", "नजदीकी", "कहाँ", "कहां", "ढूंढो", "ढूँढो", "खोजो", "आसपास",
    "ಹತ್ತಿರ", "ಸಮೀಪ", "ಎಲ್ಲಿದೆ", "ಎಲ್ಲಿ", "ಹುಡುಕು", "ಹುಡುಕಿ",
    "அருகில்", "அருகிலுள்ள", "அருகே", "பக்கத்தில்", "எங்கே", "எங்க", "கண்டுபிடி", "தேடு", "தேடுங்க", "பக்கத்துல",
    "கிட்ட", "கிட்டக்க",
    "దగ్గర", "దగ్గరలో", "దగ్గరి", "సమీప", "ఎక్కడ", "వెతుకు", "వెతకండి",
]
MAPS_VETO = [
    "how", "why", "should", "when", "what", "which doctor", "kaise", "kyon", "kyun", "kab", "chahiye", "kya karu",
    "कैसे", "क्यों", "कब", "चाहिए", "क्या करें", "क्या करूँ", "नहीं है",
    "ಹೇಗೆ", "ಯಾಕೆ", "ಏಕೆ", "ಯಾವಾಗ", "ಬೇಕಾ", "ಏನು ಮಾಡ",
    "எப்படி", "ஏன்", "எப்போது", "வேண்டுமா", "என்ன செய்",
    "ఎలా", "ఎందుకు", "ఎప్పుడు", "వెళ్ళాలా", "ఏం చేయాలి",
]

LANGUAGE_NAMES_ANY: dict[str, list[str]] = {
    "en": ["english", "angrezi", "angreji", "inglish", "अंग्रेज़ी", "अंग्रेजी", "इंग्लिश", "ಇಂಗ್ಲಿಷ್", "ಇಂಗ್ಲೀಷ್",
           "ಆಂಗ್ಲ", "ஆங்கில", "இங்கிலீஷ்", "ఇంగ్లీష్", "ఇంగ్లిష్", "ఆంగ్ల"],
    "hi": ["hindi", "हिंदी", "हिन्दी", "ಹಿಂದಿ", "இந்தி", "ஹிந்தி", "హిందీ", "హింది"],
    "kn": ["kannada", "kannad", "कन्नड़", "कन्नड", "ಕನ್ನಡ", "கன்னட", "కన్నడ"],
    "ta": ["tamil", "तमिल", "ತಮಿಳು", "ತಮಿಳ", "தமிழ்", "தமிழ", "తమిళ"],
    "te": ["telugu", "तेलुगु", "तेलगू", "तेलुगू", "ತೆಲುಗು", "தெலுங்கு", "తెలుగు"],
}
SWITCH_CUES = [
    "language", "speak", "talk", "reply", "answer", "switch", "change", "use", "set", "respond", "in",
    "bhasha", "bolo", "boliye", "baat karo", "baat kijiye", "mein bolo", "me bolo", "badlo", "badal do", "mein baat",
    "भाषा", "बोलो", "बोलिए", "बात करो", "बात कीजिए", "बदलो", "बदल दो", "जवाब दो", "में बोलो", "लैंग्वेज",
    "ಭಾಷೆ", "ಮಾತನಾಡು", "ಮಾತಾಡು", "ಮಾತನಾಡಿ", "ಮಾತಾಡಿ", "ಬದಲಾಯಿಸು", "ಬದಲಿಸಿ", "ಬದಲಾಯಿಸಿ", "ಉತ್ತರಿಸು", "ಲ್ಲಿ ಹೇಳು",
    "மொழி", "பேசு", "பேசுங்கள்", "பேசுங்க", "மாற்று", "மாற்றவும்", "மாத்து", "பதில் சொல்", "ல சொல்லு", "ல பேசு",
    "భాష", "మాట్లాడు", "మాట్లాడండి", "మార్చు", "మార్చండి", "జవాబు", "లో చెప్పు",
]

# ------------------------------------------------------------------ replies

CONFIRM: dict[str, dict[str, str]] = {
    "navigate:schemes": {"en": "Opening government schemes.", "hi": "सरकारी योजनाएँ खोली जा रही हैं।",
                         "kn": "ಸರ್ಕಾರಿ ಯೋಜನೆಗಳನ್ನು ತೆರೆಯುತ್ತಿದ್ದೇನೆ.", "ta": "அரசு திட்டங்களைத் திறக்கிறேன்.",
                         "te": "ప్రభుత్వ పథకాలను తెరుస్తున్నాను."},
    "navigate:health": {"en": "Opening health topics.", "hi": "स्वास्थ्य जानकारी खोली जा रही है।",
                        "kn": "ಆರೋಗ್ಯ ಮಾಹಿತಿಯನ್ನು ತೆರೆಯುತ್ತಿದ್ದೇನೆ.", "ta": "சுகாதாரத் தகவல்களைத் திறக்கிறேன்.",
                        "te": "ఆరోగ్య సమాచారాన్ని తెరుస్తున్నాను."},
    "navigate:hospitals": {"en": "Opening hospitals.", "hi": "अस्पतालों की सूची खोली जा रही है।",
                           "kn": "ಆಸ್ಪತ್ರೆಗಳ ಪುಟವನ್ನು ತೆರೆಯುತ್ತಿದ್ದೇನೆ.", "ta": "மருத்துவமனைகள் பக்கத்தைத் திறக்கிறேன்.",
                           "te": "ఆసుపత్రుల పేజీని తెరుస్తున్నాను."},
    "navigate:emergency": {"en": "Opening emergency help.", "hi": "आपातकालीन मदद खोली जा रही है।",
                           "kn": "ತುರ್ತು ಸಹಾಯವನ್ನು ತೆರೆಯುತ್ತಿದ್ದೇನೆ.", "ta": "அவசர உதவியைத் திறக்கிறேன்.",
                           "te": "అత్యవసర సహాయాన్ని తెరుస్తున్నాను."},
    "navigate:settings": {"en": "Opening settings.", "hi": "सेटिंग्स खोली जा रही हैं।",
                          "kn": "ಸೆಟ್ಟಿಂಗ್‌ಗಳನ್ನು ತೆರೆಯುತ್ತಿದ್ದೇನೆ.", "ta": "அமைப்புகளைத் திறக்கிறேன்.",
                          "te": "సెట్టింగ్‌లను తెరుస్తున్నాను."},
    "navigate:chat": {"en": "Back to the chat.", "hi": "चैट खोली जा रही है।", "kn": "ಚಾಟ್ ತೆರೆಯುತ್ತಿದ್ದೇನೆ.",
                      "ta": "உரையாடலைத் திறக்கிறேன்.", "te": "చాట్ తెరుస్తున్నాను."},
    "call": {"en": "Calling {number}. Please confirm on the screen.",
             "hi": "{number} पर कॉल करने के लिए स्क्रीन पर पुष्टि कीजिए।",
             "kn": "{number} ಗೆ ಕರೆ ಮಾಡಲು ಪರದೆಯ ಮೇಲೆ ಖಚಿತಪಡಿಸಿ.",
             "ta": "{number} ஐ அழைக்க திரையில் உறுதிப்படுத்துங்கள்.",
             "te": "{number} కి కాల్ చేయడానికి స్క్రీన్‌పై నిర్ధారించండి."},
    "open_maps": {"en": "Opening maps for {query}.",
                  "hi": "नज़दीकी अस्पताल खोजने के लिए नक्शा खोला जा रहा है।",
                  "kn": "ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆ ಹುಡುಕಲು ನಕ್ಷೆ ತೆರೆಯುತ್ತಿದ್ದೇನೆ.",
                  "ta": "அருகிலுள்ள மருத்துவமனையைத் தேட வரைபடத்தைத் திறக்கிறேன்.",
                  "te": "దగ్గరలోని ఆసుపత్రిని వెతకడానికి మ్యాప్ తెరుస్తున్నాను."},
    "set_language": {"en": "Okay, I will speak in English now.", "hi": "ठीक है, अब बातचीत हिंदी में होगी।",
                     "kn": "ಸರಿ, ಇನ್ನು ಮುಂದೆ ಕನ್ನಡದಲ್ಲಿ ಮಾತನಾಡುತ್ತೇನೆ.", "ta": "சரி, இனி தமிழில் பேசுகிறேன்.",
                     "te": "సరే, ఇకపై తెలుగులో మాట్లాడతాను."},
    "clear": {"en": "Starting a new chat.", "hi": "नई बातचीत शुरू करते हैं।", "kn": "ಹೊಸ ಸಂಭಾಷಣೆ ಶುರು ಮಾಡೋಣ.",
              "ta": "புதிய உரையாடலைத் தொடங்குவோம்.", "te": "కొత్త సంభాషణ మొదలుపెడదాం."},
    "back": {"en": "Going back.", "hi": "पिछली स्क्रीन पर लौट रहे हैं।", "kn": "ಹಿಂದಿನ ಪುಟಕ್ಕೆ ಹೋಗುತ್ತಿದ್ದೇನೆ.",
             "ta": "முந்தைய பக்கத்திற்குச் செல்கிறேன்.", "te": "వెనక్కి వెళ్తున్నాను."},
    "stop": {"en": "", "hi": "", "kn": "", "ta": "", "te": ""},
    "repeat": {"en": "", "hi": "", "kn": "", "ta": "", "te": ""},
}
# Commands whose confirmation is spoken. Stop/repeat are handled silently by the app.
SPOKEN_COMMANDS = {"navigate", "call", "open_maps", "set_language", "clear", "back"}


@dataclass
class IntentResult:
    intent: str = "chat"
    action: dict[str, Any] | None = None
    confidence: float = 1.0
    confirmation_text: str = ""
    reply_language: str = "en"
    source: str = "default"  # rule | embedding | default
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def is_command(self) -> bool:
        return self.intent != "chat"

    def event(self) -> dict[str, Any]:
        return {"intent": self.intent, "action": self.action, "confidence": round(float(self.confidence), 3)}


# ------------------------------------------------------------------ matching helpers


def _phrase_in(text: str, phrase: str) -> bool:
    p = plain(phrase)
    if not p:
        return False
    if p.isascii():
        return re.search(r"(?<![a-z0-9])" + re.escape(p) + r"(?![a-z0-9])", text) is not None
    return stem_phrase(p) in text


def _any_in(text: str, phrases: list[str]) -> bool:
    return any(_phrase_in(text, p) for p in phrases)


def _last_match(text: str, mapping: dict[str, list[str]]) -> str | None:
    best: tuple[int, str] | None = None
    for key, phrases in mapping.items():
        for phrase in phrases:
            p = plain(phrase)
            if not p:
                continue
            if p.isascii():
                for m in re.finditer(r"(?<![a-z])" + re.escape(p), text):
                    if best is None or m.start() > best[0]:
                        best = (m.start(), key)
            else:
                idx = text.rfind(stem_phrase(p))
                if idx >= 0 and (best is None or idx > best[0]):
                    best = (idx, key)
    return best[1] if best else None


def _strip_fillers(tokens: list[str]) -> list[str]:
    kept = [t for t in tokens if t not in FILLERS]
    return kept or tokens


_STOP_SET = {plain(p) for p in STOP_PHRASES}
_REPEAT_SET = {plain(p) for p in REPEAT_PHRASES}
_BACK_SET = {plain(p) for p in BACK_PHRASES}
_CLEAR_LIST = [plain(p) for p in CLEAR_PHRASES]


class IntentDetector:
    def __init__(
        self,
        exemplars_path: Path | None = None,
        embedder: Embedder | None = None,
        threshold: float = 0.87,
        margin: float = 0.025,
        extra_scheme_names: list[str] | None = None,
        cache_dir: Path | None = None,
    ) -> None:
        self.embedder = embedder
        self.threshold = threshold
        self.margin = margin
        self.exemplars_path = exemplars_path
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.extra_scheme_names = [n for n in (extra_scheme_names or []) if len(n) >= 4]
        self._bank_labels: list[str] = []
        self._bank_vectors: np.ndarray | None = None
        self._lock = threading.Lock()

    # -------------------------------------------------------------- exemplar bank
    def load_exemplars(self) -> dict[str, dict[str, list[str]]]:
        if not self.exemplars_path or not Path(self.exemplars_path).exists():
            return {}
        with open(self.exemplars_path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data.get("intents", data)

    def _ensure_bank(self) -> bool:
        if self.embedder is None:
            return False
        if self._bank_vectors is not None:
            return True
        with self._lock:
            if self._bank_vectors is not None:
                return True
            bank = self.load_exemplars()
            labels: list[str] = []
            texts: list[str] = []
            for label, by_lang in bank.items():
                for phrases in by_lang.values():
                    for phrase in phrases:
                        labels.append(label)
                        texts.append(phrase)
            if not texts:
                return False
            cache = self._bank_cache_path(texts)
            vectors = None
            if cache is not None and cache.exists():
                try:
                    vectors = np.load(cache)
                    if vectors.shape[0] != len(texts):
                        vectors = None
                except (OSError, ValueError):
                    vectors = None
            if vectors is None:
                vectors = self.embedder.encode_queries(texts)
                if cache is not None:
                    try:
                        cache.parent.mkdir(parents=True, exist_ok=True)
                        np.save(cache, np.asarray(vectors, dtype=np.float32))
                    except OSError:
                        pass
            self._bank_labels = labels
            self._bank_vectors = np.asarray(vectors, dtype=np.float32)
            log.info("intent exemplar bank ready: %d exemplars, %d classes", len(texts), len(set(labels)))
        return True

    def _bank_cache_path(self, texts: list[str]) -> Path | None:
        if self.cache_dir is None:
            return None
        import hashlib

        model = str(getattr(self.embedder, "model_name", "embedder")).replace("/", "_")
        digest = hashlib.sha256("\n".join(texts).encode("utf-8")).hexdigest()[:20]
        return self.cache_dir / f"intents-{model}-{digest}.npy"

    def warmup(self) -> None:
        self._ensure_bank()

    # -------------------------------------------------------------- detection
    def detect(self, text: str, language: str = "en") -> IntentResult:
        language = language if language in LANGUAGES else "en"
        flat = plain(text)
        tokens = flat.split()
        if not tokens:
            return IntentResult(reply_language=language)
        result = self._rules(flat, tokens, language)
        if result is None:
            result = self._nearest(text, flat, tokens, language)
        if result is None:
            return IntentResult(reply_language=language, confidence=1.0)
        return self._finalize(result, language)

    def _named_scheme(self, flat: str) -> bool:
        return _any_in(flat, NAMED_SCHEMES) or _any_in(flat, self.extra_scheme_names)

    def _rules(self, flat: str, tokens: list[str], language: str) -> IntentResult | None:
        core_tokens = _strip_fillers(tokens)
        core = " ".join(core_tokens)
        n = len(tokens)

        # 1. whole-utterance short commands
        if n <= 6:
            if core in _STOP_SET or flat in _STOP_SET:
                return IntentResult("stop", {"type": "stop"}, 0.97, source="rule")
            if core in _REPEAT_SET or flat in _REPEAT_SET:
                return IntentResult("repeat", {"type": "repeat"}, 0.96, source="rule")
            if core in _BACK_SET or flat in _BACK_SET:
                return IntentResult("back", {"type": "back"}, 0.95, source="rule")
            if any(re.search(r"(?<!\S)" + re.escape(p) + r"(?!\S)", flat) for p in _CLEAR_LIST):
                return IntentResult("clear", {"type": "clear"}, 0.94, source="rule")

        question = _any_in(flat, QUESTION_CUES)
        named = self._named_scheme(flat)

        # 2. calls (allowed in longer emergency sentences)
        how_question = _any_in(flat, ["how", "what is", "what's", "kaise", "kya hai", "कैसे",
                                      "ಹೇಗೆ", "எப்படி", "ఎలా", "when", "should"])
        # "ambulance number?" asks for the number; "108 number pe call karo" names it
        asks_number = _any_in(flat, NUMBER_WORDS) and not self._explicit_number(flat)
        # "if there are danger signs, call 108" describes or asks; it is not a command
        conditional = _any_in(flat, CONDITIONAL_CUES)
        if n <= 20 and not how_question and not asks_number and not conditional and not _any_in(flat, COST_WORDS):
            if _any_in(flat, CALL_VERBS):
                number = self._extract_number(flat)
                if number:
                    return IntentResult("call", {"type": "call", "number": number}, 0.95, source="rule")
            if _any_in(flat, NEED_VERBS) and (_any_in(flat, AMBULANCE_WORDS) or self._explicit_number(flat)):
                number = self._explicit_number(flat) or "108"
                return IntentResult("call", {"type": "call", "number": number}, 0.92, source="rule")

        # 3. language switch
        if n <= 10:
            target = _last_match(flat, LANGUAGE_NAMES_ANY)
            if target and _any_in(flat, SWITCH_CUES) and not _any_in(flat, ["what is", "meaning", "translate",
                                                                             "मतलब", "matlab", "ಅರ್ಥ", "அர்த்தம்",
                                                                             "అర్థం", "how do you say"]):
                return IntentResult("set_language", {"type": "set_language", "language": target}, 0.93,
                                    source="rule", reply_language=target)

        # 4. maps
        facility = self._facility(flat)
        if facility and n <= 14 and _any_in(flat, NEAR_CUES) and not _any_in(flat, MAPS_VETO) and not named:
            query = self._maps_query(flat, facility)
            return IntentResult("open_maps", {"type": "open_maps", "query": query}, 0.9, source="rule",
                                meta={"query": query})

        # 4b. a named place + facility + show verb is a map search, not the hospitals screen
        # ("மதுரைல ஆஸ்பத்திரி காட்டு", "मैसूर में अस्पताल दिखाओ", "ಮೈಸೂರಲ್ಲಿ ಆಸ್ಪತ್ರೆ ತೋರಿಸು")
        if facility and n <= 7 and not question and not named and not _any_in(flat, MAPS_VETO) \
                and _any_in(flat, OPEN_VERBS):
            place = self._extract_place(flat)
            if place and self._real_place(place):
                query = self._maps_query(flat, facility)
                return IntentResult("open_maps", {"type": "open_maps", "query": query}, 0.88, source="rule",
                                    meta={"query": query})

        # 5. navigation to screens
        if named:
            return IntentResult("chat", None, 0.95, source="rule")
        screen = self._screen(flat)
        has_verb = _any_in(flat, OPEN_VERBS)
        if screen and n <= 10:
            strong = _any_in(flat, ["how", "why", "kaise", "kyon", "कैसे", "क्यों", "ಹೇಗೆ", "ಯಾಕೆ", "எப்படி",
                                    "ஏன்", "ఎలా", "ఎందుకు", "apply", "eligible", "आवेदन", "पात्र", "ಅರ್ಜಿ",
                                    "விண்ணப்ப", "దరఖాస్తు", "what", "क्या", "ಏನು", "என்ன", "ఏమిటి"])
            uncovered = [t for t in tokens if not self._nav_token(t)]
            if not uncovered and not (strong and not has_verb):
                if has_verb or len(core_tokens) <= 2:
                    confidence = 0.92 if has_verb else 0.88
                    return IntentResult("navigate", {"type": "navigate", "screen": screen}, confidence,
                                        source="rule")
        if question and not has_verb:
            return IntentResult("chat", None, 0.9, source="rule")
        return None

    @staticmethod
    def _nav_token(token: str) -> bool:
        """True when a token is part of a plain navigation command (verb, screen word, filler)."""
        if token in FILLERS or token in NAV_SAFE_TOKENS:
            return True
        for word in OPEN_VERBS:
            p = plain(word)
            if p.isascii():
                if token in p.split():
                    return True
            elif stem_phrase(p) in token or (len(token) >= 2 and token in p.split()):
                return True
        for words in SCREEN_WORDS.values():
            for word in words:
                p = plain(word)
                if p.isascii():
                    if token in p.split() or (len(token) > 4 and token.rstrip("s") in p.split()):
                        return True
                elif any(stem_phrase(part) in token for part in p.split()):
                    return True
        return False

    @staticmethod
    def _real_place(place: str) -> bool:
        """False when the "place" is really a facility/screen word or a filler (ஹாஸ்பிடல் -> ஹாஸ்பிட்)."""
        core = plain(place).rstrip("்್్्")
        if len(core) < 2 or IntentDetector._nav_token(plain(place)):
            return False
        words = [plain(p) for p, _ in FACILITY_WORDS] + [plain(w) for ws in SCREEN_WORDS.values() for w in ws]
        return not any(core in w for w in words)

    @staticmethod
    def _explicit_number(flat: str) -> str | None:
        for m in re.finditer(r"\d{3,5}", flat):
            if m.group(0) in ALLOWED_NUMBERS:
                return m.group(0)
        for number, phrases in SPOKEN_NUMBERS.items():
            if _any_in(flat, phrases):
                return number
        return None

    @staticmethod
    def _screen(flat: str) -> str | None:
        # specific multi-word phrases first, then single words; emergency/settings beat generic words
        order = ["emergency", "settings", "schemes", "hospitals", "health", "chat"]
        for screen in order:
            words = sorted(SCREEN_WORDS[screen], key=len, reverse=True)
            if _any_in(flat, words):
                return screen
        return None

    @staticmethod
    def _extract_number(flat: str) -> str | None:
        number = IntentDetector._explicit_number(flat)
        if number:
            return number
        if _any_in(flat, MANAS_WORDS):
            return "14416"
        if _any_in(flat, AMBULANCE_WORDS):
            return "108"
        if _any_in(flat, POLICE_WORDS):
            return "112"
        if _any_in(flat, ["emergency", "इमरजेंसी", "आपातकाल", "ತುರ್ತು", "அவசர", "అత్యవసర"]):
            return "112"
        return None

    @staticmethod
    def _facility(flat: str) -> str | None:
        for phrase, english in FACILITY_WORDS:
            if _phrase_in(flat, phrase):
                return english
        return None

    @staticmethod
    def _extract_place(flat: str) -> str | None:
        stop = {"me", "my", "here", "us", "home", "this", "the", "village", "area", "town", "city"}
        m = re.search(r"(?:near|in|at|around|close to|nearby)\s+([a-z][a-z .'-]{1,40})$", flat)
        if m:
            words = [w for w in m.group(1).split() if w not in stop and w not in {"please", "now"}]
            words = [w for w in words if w not in {"hospital", "hospitals", "clinic", "phc", "doctor", "pharmacy"}]
            if words:
                return " ".join(w.capitalize() for w in words[:3])
        m = re.search(r"([a-z][a-z.'-]{2,30})\s+(?:(?:ke|ki)\s+(?:paas|pass|najdeek|nazdeek)|mein|mai)\b", flat)
        hinglish_stop = {"mere", "hamare", "yaha", "yahan", "aas", "ghar", "gaon", "near", "nearby", "hospital",
                         "aspatal", "paas", "pass", "clinic", "doctor", "sabse", "kahan", "dhundo"}
        if m and m.group(1) not in hinglish_stop | stop:
            return m.group(1).capitalize()
        # Indic: token before a postposition
        patterns = [
            r"(\S+)\s+(?:के|की)\s+(?:पास|नज़दीक|नजदीक|आसपास)",
            r"(\S+)\s+में\s",
            r"(\S+?)(?:ನಲ್ಲಿ|ದಲ್ಲಿ|ಅಲ್ಲಿ)?\s+(?:ಹತ್ತಿರ|ಸಮೀಪ)",
            r"(\S+?)(?:ನಲ್ಲಿ|ದಲ್ಲಿ)\s",
            r"(\S+?)(?:க்கு)?\s+(?:அருகில்|அருகே|பக்கத்தில்|பக்கத்துல|கிட்ட)",
            r"(\S+?)(?:ில்|ல்)\s",
            r"(\S+?)(?:ல|லே)\s",
            r"(\S+?)ಲ್ಲಿ\s",
            r"(\S+?)\s+(?:దగ్గర|దగ్గరలో|సమీపంలో)",
            r"(\S+?)లో\s",
        ]
        ignore = {"मेरे", "हमारे", "यहाँ", "यहां", "घर", "गाँव", "गांव", "इलाके", "शहर", "ನನ್ನ", "ನಮ್ಮ", "ಇಲ್ಲಿ",
                  "ಮನೆ", "ಊರಿನ", "ಊರ", "ಹತ್ತಿರದ", "என்", "எங்கள்", "இங்கே", "வீட்டு", "ஊர்", "அருகிலுள்ள",
                  "నా", "మా", "ఇక్కడ", "ఇంటి", "ఊరి", "దగ్గరలోని", "ఊరు", "பக்கத்து", "பக்கத்துல", "இங்க", "ஊரு",
                  "எங்க", "ಇ", "ಎ", "ఇంతకు"}
        facility_words = {plain(p) for p, _ in FACILITY_WORDS}
        for pattern in patterns:
            m = re.search(pattern, flat + " ")
            if m:
                word = m.group(1).strip()
                if word and word not in ignore and word not in facility_words and not word.isascii():
                    if pattern.endswith("(?:ில்|ல்)\\s") and not word.endswith("்"):
                        word = word + "்" if word[-1:] and "க" <= word[-1] <= "ஹ" else word
                    return word
        return None

    def _maps_query(self, flat: str, facility: str) -> str:
        if _any_in(flat, GOVERNMENT_WORDS) and facility in {"hospital", "health centre"}:
            facility = "government " + facility
        place = self._extract_place(flat)
        return f"{facility} near {place}" if place else f"{facility} near me"

    # -------------------------------------------------------------- embedding fallback
    def _nearest(self, text: str, flat: str, tokens: list[str], language: str) -> IntentResult | None:
        if len(tokens) > 8 or self._named_scheme(flat):
            return None
        try:
            if not self._ensure_bank():
                return None
            assert self._bank_vectors is not None
            query = np.asarray(self.embedder.encode_queries([text]), dtype=np.float32)[0]  # type: ignore[union-attr]
        except Exception:  # noqa: BLE001 - embedding problems must never break a turn
            log.warning("intent embedding failed; falling back to chat")
            return None
        sims = self._bank_vectors @ query
        best_by_label: dict[str, float] = {}
        for label, sim in zip(self._bank_labels, sims.tolist()):
            if sim > best_by_label.get(label, -1.0):
                best_by_label[label] = sim
        if not best_by_label:
            return None
        label, best = max(best_by_label.items(), key=lambda kv: kv[1])
        chat_best = best_by_label.get("chat", -1.0)
        if label == "chat" or best < self.threshold or best - chat_best < self.margin:
            return None
        confidence = float(min(0.99, max(0.5, (best - 0.75) / 0.25)))
        return self._from_label(label, flat, confidence, language)

    def _from_label(self, label: str, flat: str, confidence: float, language: str) -> IntentResult | None:
        if label.startswith("navigate_"):
            screen = label.split("_", 1)[1]
            return IntentResult("navigate", {"type": "navigate", "screen": screen}, confidence, source="embedding")
        if label == "call":
            if _any_in(flat, CONDITIONAL_CUES) or _any_in(flat, COST_WORDS) or _any_in(flat, QUESTION_CUES):
                return None
            if _any_in(flat, NUMBER_WORDS) and not self._explicit_number(flat):
                return None  # "ambulance number?" asks for the number
            number = self._extract_number(flat) or "108"
            return IntentResult("call", {"type": "call", "number": number}, confidence, source="embedding")
        if label == "open_maps":
            query = self._maps_query(flat, self._facility(flat) or "hospital")
            return IntentResult("open_maps", {"type": "open_maps", "query": query}, confidence, source="embedding",
                                meta={"query": query})
        if label == "set_language":
            target = _last_match(flat, LANGUAGE_NAMES_ANY)
            if not target:
                return IntentResult("navigate", {"type": "navigate", "screen": "settings"}, confidence,
                                    source="embedding")
            return IntentResult("set_language", {"type": "set_language", "language": target}, confidence,
                                source="embedding", reply_language=target)
        if label in {"stop", "repeat", "clear", "back"}:
            return IntentResult(label, {"type": label}, confidence, source="embedding")
        return None

    # -------------------------------------------------------------- confirmation text
    def _finalize(self, result: IntentResult, language: str) -> IntentResult:
        if result.intent == "chat":
            result.reply_language = language
            result.action = None
            return result
        if result.intent != "set_language":
            result.reply_language = language
        key = result.intent
        if result.intent == "navigate" and result.action:
            key = f"navigate:{result.action.get('screen')}"
        template = CONFIRM.get(key, {}).get(result.reply_language, "")
        if result.intent == "call" and result.action:
            template = template.format(number=result.action.get("number", "108"))
        elif result.intent == "open_maps" and result.action:
            template = template.format(query=result.action.get("query", "hospital near me"))
        result.confirmation_text = template
        return result
