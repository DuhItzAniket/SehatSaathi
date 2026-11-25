"""Multilingual red-flag detector. It never blocks an answer; it puts urgent advice first.

Two stages, combined with OR:

1. Lexicon. Phrases are matched on normalised text: Latin phrases need a word start on the
   left (so "fits" does not fire inside "benefits"); Indic phrases are stems matched as
   substrings because Kannada, Tamil and Telugu attach suffixes to words. Besides fixed
   phrases there are co-occurrence rules (COMBOS): every group of a rule must appear somewhere
   in the message ("chest" + "hurting", "blood" + "not stopping"), which covers the free word
   order and spoken contractions of colloquial speech.
2. Semantic (optional). multilingual-e5 cosine kNN against short synthetic exemplars of present,
   urgent situations, with a threshold and a margin over a benign bank (general questions,
   prevention, past events, schemes). It only runs when the lexicon found nothing and the
   message is not a general/informational question.

General questions ("what causes chest pain in general?") are not alarms unless they also
describe a present, personal situation; they keep the 108 call chip.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from .text import normalize, plain, stem_phrase, tokenize

log = logging.getLogger("sehat.safety")

EXEMPLARS_PATH = Path(__file__).resolve().parent / "data" / "red_flag_exemplars.json"

RED_FLAGS: dict[str, dict[str, list[str]]] = {
    "chest_pain": {
        "en": ["chest pain", "pain in chest", "pain in my chest", "pain in the chest", "heart attack",
               "chest tightness", "tightness in chest", "tightness in my chest", "crushing chest",
               "clutching his chest", "clutching her chest", "clutching my chest", "holding his chest",
               "holding her chest", "pressure in my chest", "pressure on my chest", "pressure in his chest"],
        "hi": ["सीने में दर्द", "छाती में दर्द", "दिल का दौरा", "हार्ट अटैक", "सीने में जकड़न", "छाती में जकड़न",
               "छाती पकड़", "सीना पकड़", "दिल में दर्द",
               "seene mein dard", "seene me dard", "sine me dard", "seene main dard", "chhati me dard",
               "chhati mein dard", "chati me dard", "chaati me dard", "dil ka daura", "dil me dard", "dil mein dard",
               "heart attack", "chhati pakad", "seena pakad", "seene me jakdan", "chhati me jakdan"],
        "kn": ["ಎದೆ ನೋವು", "ಎದೆನೋವು", "ಹೃದಯಾಘಾತ", "ಹಾರ್ಟ್ ಅಟ್ಯಾಕ್", "ಎದೆಯಲ್ಲಿ ನೋವು", "ಎದೆ ಹಿಡಿದ", "ಎದೆ ಹಿಡ್ಕೊಂ",
               "ಎದೆ ಹಿಡಿದುಕೊಂ", "ಹಾರ್ಟ್ ಅಟ್ಯಾಕ್"],
        "ta": ["நெஞ்சு வலி", "நெஞ்சுவலி", "மார்பு வலி", "மார்புவலி", "மாரடைப்பு", "ஹார்ட் அட்டாக்", "நெஞ்சில் வலி",
               "நெஞ்சை பிடிச்", "நெஞ்சைப் பிடிச்", "நெஞ்சை பிடித்", "நெஞ்சுல வலி"],
        "te": ["ఛాతీ నొప్పి", "ఛాతి నొప్పి", "గుండె నొప్పి", "గుండెపోటు", "గుండె పోటు", "హార్ట్ అటాక్", "ఛాతీలో నొప్పి",
               "ఛాతీ పట్టుకు", "గుండె పట్టేసి", "గుండెల్లో నొప్పి"],
    },
    "breathing": {
        "en": ["not breathing", "stopped breathing", "can't breathe", "cant breathe", "cannot breathe",
               "can not breathe", "difficulty breathing", "difficulty in breathing", "trouble breathing",
               "struggling to breathe", "unable to breathe", "choking", "gasping", "lips turning blue",
               "lips are blue", "severe shortness of breath", "isn't breathing", "isnt breathing", "is not breathing",
               "not able to breathe", "hard to breathe", "hard time breathing", "difficult to breathe",
               "fighting for breath", "turning blue", "going blue", "blue lips", "stops breathing", "no breath",
               "lips look grey", "lips are grey", "lips turning grey", "lips going grey", "grey lips"],
        "hi": ["सांस नहीं", "साँस नहीं", "सांस लेने में तकलीफ", "साँस लेने में तकलीफ", "सांस लेने में दिक्कत",
               "साँस लेने में दिक्कत", "दम घुट", "सांस रुक", "साँस रुक", "सांस बंद", "साँस बंद", "सांस उखड़", "साँस उखड़",
               "होंठ नीले", "होठ नीले", "सांस नही", "होंठ काले", "होठ काले", "hoth kaale", "honth kaale", "hoth kale",
               "saans nahi", "sans nahi", "saas nahi", "saans nahin", "saans lene me", "saans lene mein",
               "sans lene me", "sans lene mein", "saans ruk", "sans ruk", "dam ghut", "dum ghut", "saans band",
               "saans ukhad", "sans ukhad", "hoth neele", "honth neele", "saans nhi", "sans nhi"],
        "kn": ["ಉಸಿರಾಡಲು ಕಷ್ಟ", "ಉಸಿರು ಕಟ್ಟ", "ಉಸಿರಾಟದ ತೊಂದರೆ", "ಉಸಿರು ನಿಂತ", "ಉಸಿರಾಡುತ್ತಿಲ್ಲ",
               "ಉಸಿರು ಬರುತ್ತಿಲ್ಲ", "ಉಸಿರಾಡಲು ಆಗುತ್ತಿಲ್ಲ", "ಉಸಿರಾಡ್ತಿಲ್ಲ", "ಉಸಿರಾಡ್ತಾ ಇಲ್ಲ", "ಉಸಿರು ಸಿಗ್ತಿಲ್ಲ",
               "ಉಸಿರು ಬರ್ತಿಲ್ಲ", "ಉಸಿರು ಕಟ್ತಿದೆ", "ಉಸಿರಾಡೋಕೆ ಆಗ್ತಿಲ್ಲ", "ಉಸಿರಾಡೋಕೆ ಕಷ್ಟ", "ತುಟಿ ನೀಲಿ", "ಏದುಸಿರು", "ತುಟಿ ಕಪ್ಪಾಗ"],
        "ta": ["மூச்சு விட முடியவில்லை", "மூச்சுவிட முடியவில்லை", "மூச்சுத் திணறல்", "மூச்சு திணறல்",
               "மூச்சுத்திணறல்", "மூச்சு விடவில்லை", "மூச்சுவிட சிரமம்", "மூச்சு விட சிரமம்", "மூச்சு நின்று",
               "மூச்சு விடல", "மூச்சு வரல", "மூச்சு விட முடியல", "மூச்சுவிட முடியல", "மூச்சு திணறுது",
               "மூச்சு நின்னு", "மூச்சு நின்ன", "மூச்சு விடவே இல்ல", "உதடு நீல", "உதடுகள் நீல", "மூச்சு இழுக்குது",
               "உதடு கருத்து", "உதடு கறுத்து", "மூச்சு இழுக்க முடியல"],
        "te": ["ఊపిరి ఆడటం లేదు", "ఊపిరి ఆడడం లేదు", "ఊపిరాడటం లేదు", "శ్వాస తీసుకోవడం కష్టం",
               "ఊపిరి తీసుకోలేక", "శ్వాస ఆగి", "ఊపిరి ఆగి", "శ్వాస ఆడటం లేదు", "ఊపిరి ఆడట్లేదు", "ఊపిరాడట్లేదు",
               "ఊపిరి తీసుకోవట్లేదు", "ఊపిరి తీసుకోవడం లేదు", "ఊపిరి అందట్లేదు", "ఊపిరి అందడం లేదు",
               "పెదాలు నీల", "పెదవులు నీల", "శ్వాస తీసుకోవట్లేదు", "ఊపిరి తీసుకోవడం కష్టం", "పెదాలు నల్లబడ",
               "పెదవులు నల్లబడ", "గాలి అందట్లేదు", "గాలి ఆడట్లేదు"],
    },
    "unconscious": {
        "en": ["unconscious", "not waking up", "won't wake up", "wont wake up", "not responding", "unresponsive",
               "passed out", "collapsed", "lost consciousness", "fainted and", "isn't waking", "isnt waking",
               "is not waking", "not waking", "won't wake", "doesn't wake", "can't wake", "cant wake",
               "not getting up", "isn't getting up", "won't get up", "not opening his eyes", "not opening her eyes",
               "not opening eyes", "won't open her eyes", "won't open his eyes", "eyes won't open",
               "not regaining consciousness", "hasn't regained", "not come to", "hasn't come to", "blacked out",
               "knocked out", "no response"],
        "hi": ["बेहोश", "होश नहीं", "होश में नहीं", "जवाब नहीं दे रहा", "उठ नहीं रहा", "उठ नहीं रही", "उठ नहीं रहे",
               "आंख नहीं खोल", "आँख नहीं खोल", "आंखें नहीं खोल", "आँखें नहीं खोल", "जाग नहीं", "बेसुध", "कोई हरकत नहीं",
               "behosh", "behos", "hosh nahi", "hosh me nahi", "hosh mein nahi", "uth nahi raha", "uth nahi rahi",
               "uth nahi rahe", "aankh nahi khol", "ankh nahi khol", "aankhe nahi khol", "aankhen nahi khol",
               "aankhein nahi khol", "jaag nahi", "besudh", "koi harkat nahi", "hosh nahin"],
        "kn": ["ಪ್ರಜ್ಞೆ ಇಲ್ಲ", "ಪ್ರಜ್ಞೆ ತಪ್ಪಿ", "ಪ್ರಜ್ಞಾಹೀನ", "ಎಚ್ಚರವಾಗುತ್ತಿಲ್ಲ", "ಎಚ್ಚರ ಆಗುತ್ತಿಲ್ಲ", "ಎಚ್ಚರ ಆಗ್ತಿಲ್ಲ",
               "ಪ್ರಜ್ಞೆ ಬರ್ತಿಲ್ಲ", "ಪ್ರಜ್ಞೆ ಬರುತ್ತಿಲ್ಲ", "ಎಚ್ಚರ ಆಗ್ತಾ ಇಲ್ಲ", "ಎಚ್ಚರ ಆಗ್ತಾನೇ ಇಲ್ಲ", "ಕಣ್ಣು ಬಿಡ್ತಿಲ್ಲ",
               "ಕಣ್ಣು ಬಿಡುತ್ತಿಲ್ಲ", "ಕಣ್ಣು ತೆರೆಯುತ್ತಿಲ್ಲ", "ಕಣ್ಣು ತೆಗೀತಿಲ್ಲ", "ಮೂರ್ಛೆ ಹೋಗಿದ್ದಾರೆ", "ಮೂರ್ಛೆ ಹೋದ"],
        "ta": ["மயக்கம் அடைந்", "மயங்கி விழுந்", "சுயநினைவு இல்லை", "சுயநினைவின்றி", "நினைவிழந்",
               "எழுந்திருக்கவில்லை", "கண் திறக்கவில்லை", "கண்ணே திறக்கல", "கண்ணு திறக்கல", "கண் திறக்கல",
               "கண்ண திறக்கல", "எழுந்திரிக்கல", "எழுந்திருக்கல", "எழுந்திரிக்கவே இல்ல", "நினைவு திரும்பல",
               "நினைவு திரும்பவே இல்ல", "சுயநினைவு வரல", "நினைவு வரல", "நினைவில்லாம", "மயங்கி கிடக்க",
               "மயக்கமா கிடக்க", "சுய நினைவு இல்ல"],
        "te": ["స్పృహ లేదు", "స్పృహ తప్పి", "స్పృహ కోల్పో", "అపస్మారక", "కళ్ళు తెరవడం లేదు", "సృహ తప్పి",
               "స్పృహ రావట్లేదు", "స్పృహ రావడం లేదు", "స్పృహ రాలేదు", "స్పృహలో లేడు", "స్పృహలో లేదు", "స్పృహలో లేరు",
               "స్పృహ లేకుండా", "కళ్ళు తెరవట్లేదు", "కళ్లు తెరవట్లేదు", "కళ్లు తెరవడం లేదు", "లేవట్లేదు",
               "లేవడం లేదు", "మెలకువ రావట్లేదు", "ఉలుకు పలుకు లేదు", "ఉలుకూ పలుకూ లేదు", "పలకట్లేదు"],
    },
    "bleeding": {
        "en": ["heavy bleeding", "bleeding heavily", "bleeding a lot", "won't stop bleeding", "bleeding won't stop",
               "bleeding not stopping", "bleeding is not stopping", "lot of blood", "vomiting blood", "blood vomit",
               "coughing blood", "coughing up blood", "blood everywhere", "bleeding badly", "bleeding profusely",
               "losing a lot of blood", "so much blood", "too much blood", "blood is gushing", "blood gushing",
               "blood is pouring", "blood pouring", "blood is spurting", "blood spurting"],
        "hi": ["बहुत खून", "खून बंद नहीं", "खून नहीं रुक", "ज़्यादा खून", "ज्यादा खून", "खून की उल्टी", "खून बह रहा",
               "खून ही खून", "खून थम नहीं", "खून रुक नहीं", "खून रुक ही नहीं", "खून बंद ही नहीं",
               "bahut khoon", "bahut khun", "khoon band nahi", "khoon nahi ruk", "khun nahi ruk", "zyada khoon",
               "jyada khoon", "khoon ki ulti", "khoon beh raha", "khun beh raha", "khoon ruk nahi", "khun ruk nahi",
               "khoon ruk hi nahi", "khoon band hi nahi", "khoon tham nahi", "khoon hi khoon", "khoon bah raha"],
        "kn": ["ತುಂಬಾ ರಕ್ತ", "ರಕ್ತಸ್ರಾವ ನಿಲ್ಲುತ್ತಿಲ್ಲ", "ರಕ್ತ ನಿಲ್ಲುತ್ತಿಲ್ಲ", "ಅತಿಯಾದ ರಕ್ತಸ್ರಾವ", "ರಕ್ತ ವಾಂತಿ", "ಹೆಚ್ಚು ರಕ್ತ",
               "ರಕ್ತ ಜಾಸ್ತಿ", "ರಕ್ತ ಸುರಿ", "ರಕ್ತ ಸುರೀ"],
        "ta": ["அதிக ரத்தம்", "அதிக இரத்தம்", "அதிக இரத்தப்போக்கு", "அதிக ரத்தப்போக்கு", "ரத்தம் நிற்கவில்லை",
               "இரத்தம் நிற்கவில்லை", "ரத்த வாந்தி", "இரத்த வாந்தி", "ரத்தப்போக்கு நிற்கவில்லை", "நிறைய ரத்தம்",
               "ரத்தம் கொட்டு", "ரத்த வெள்ளம்", "ரத்தம் அதிகமா"],
        "te": ["చాలా రక్తం", "రక్తం ఆగడం లేదు", "రక్తస్రావం ఆగడం లేదు", "ఎక్కువ రక్తస్రావం", "రక్తపు వాంతి", "రక్తం వాంతి",
               "రక్తం ఆగట్లేదు", "రక్తం కారిపోత", "రక్తం మడుగు", "రక్తం ఎక్కువగా"],
    },
    "snakebite": {
        "en": ["snake bite", "snakebite", "bitten by a snake", "snake bit", "cobra bit", "krait bit", "viper bit",
               "bitten by a cobra", "bitten by a krait", "bitten by a viper", "fang marks"],
        "hi": ["सांप ने काट", "साँप ने काट", "सांप काट", "साँप काट", "सर्पदंश", "सांप ने डस", "साँप ने डस", "नाग ने डस",
               "सांप ने डंस", "saanp ne kaat", "sanp ne kaat", "saap ne kaat", "saanp kaat", "sanp kata", "saap kata",
               "saanp ne kata", "sanp ne kata", "saap ne kata", "saanp ne das", "sanp ne das", "saap ne das",
               "naag ne das", "nag ne das", "saanp ne dasa", "saamp ne kaat", "snake ne kaat"],
        "kn": ["ಹಾವು ಕಚ್ಚ", "ಹಾವು ಕಡಿ", "ಹಾವಿನ ಕಡಿತ", "ಸರ್ಪ ಕಡಿತ", "ಹಾವು ಕಚ್ಚಿದೆ", "ಹಾವು ಕಡೀ", "ಹಾವು ಕಡ್ದ", "ಹಾವು ಕಚ್ತು"],
        "ta": ["பாம்பு கடி", "பாம்பு கடித்த", "பாம்புக்கடி", "பாம்பு கொத்", "பாம்பு தீண்ட"],
        "te": ["పాము కాటు", "పాము కరిచ", "పాముకాటు", "పాము కాటే", "పాము కుట్ట"],
    },
    "seizure": {
        "en": ["seizure", "convulsion", "fits", "having a fit", "epileptic fit", "foaming at the mouth",
               "frothing at the mouth", "frothing", "convulsing", "jerking his arms", "jerking her arms",
               "eyes rolled back", "eyes have rolled back", "eyes rolling back", "eyes rolled up", "eyes are rolling"],
        # not "ऐंठन": on its own it usually means a cramp ("पेट में ऐंठन" = stomach cramps)
        "hi": ["दौरा पड़", "मिर्गी", "झटके आ", "मुंह से झाग", "मुँह से झाग", "daura pad", "daura padh", "mirgi",
               "jhatke aa", "munh se jhaag", "muh se jhag", "munh se jhag", "muh se jhaag", "आंखें ऊपर चढ़", "आँखें ऊपर चढ़",
               "आंखें चढ़ गई", "aankhen upar chadh", "aankhein upar chadh"],
        "kn": ["ಫಿಟ್ಸ್", "ಸೆಳೆತ", "ಅಪಸ್ಮಾರ", "ಮೂರ್ಛೆ ರೋಗ", "ಬಾಯಲ್ಲಿ ನೊರೆ", "ಬಾಯಿಂದ ನೊರೆ", "ಕಣ್ಣು ಮೇಲೆ ಹೋಗಿದೆ",
               "ಕಣ್ಣು ಮೇಲಕ್ಕೆ ಹೋಗಿದೆ", "ಕಣ್ಣು ಮೇಲೆ ಸಿಕ್ಕಿ"],
        "ta": ["வலிப்பு", "ஜன்னி", "ஃபிட்ஸ்", "வாயில நுரை", "வாயில் நுரை", "கண்ணு மேல சொருகி", "கண் மேலே சொருகி",
               "கண்ணு சொருகி"],
        "te": ["మూర్ఛ", "ఫిట్స్", "ఫిట్స్ వచ్చ", "నోట్లో నురగ", "నోటి నుండి నురుగ", "నోట్లో నురుగ", "కళ్ళు పైకి తిరిగ",
               "కళ్లు పైకి తిరిగ", "కళ్ళు తేలేస", "కళ్లు తేలేస"],
    },
    "stroke": {
        "en": ["stroke", "face drooping", "face is drooping", "slurred speech", "one side weak", "weakness on one side",
               "paralysis", "paralysed", "paralyzed", "can't move one side", "words are slurred", "speech is slurred",
               "slurring", "mouth is crooked", "face is crooked", "can't lift her arm", "can't lift his arm",
               "can't lift her right arm", "can't lift her left arm", "can't lift his right arm", "can't lift his left arm"],
        "hi": ["लकवा", "मुँह टेढ़ा", "मुंह टेढ़ा", "एक तरफ कमजोरी", "एक तरफ़ कमज़ोरी", "स्ट्रोक", "पक्षाघात",
               "ज़ुबान लड़खड़ा", "जुबान लड़खड़ा", "lakwa", "lakva", "muh tedha", "munh tedha", "ek taraf kamzori",
               "ek taraf kamjori", "zubaan ladkhada", "zuban ladkhada", "jubaan ladkhada"],
        "kn": ["ಪಾರ್ಶ್ವವಾಯು", "ಲಕ್ವಾ", "ಮುಖ ವಾಲಿ", "ಒಂದು ಕಡೆ ದುರ್ಬಲ", "ಸ್ಟ್ರೋಕ್", "ಮಾತು ತೊದಲ", "ಬಾಯಿ ಸೊಟ್ಟ", "ಮುಖ ಸೊಟ್ಟ"],
        "ta": ["பக்கவாதம்", "முகம் கோணல்", "வாய் கோணல்", "ஒரு பக்கம் பலவீனம்", "ஸ்ட்ரோக்", "பேச்சு குழற", "வாய் கோணி",
               "முகம் கோணி"],
        "te": ["పక్షవాతం", "ముఖం వంకర", "ఒక వైపు బలహీనత", "స్ట్రోక్", "మాట తడబడ", "మాట ముద్ద", "మూతి వంకర", "నోరు వంకర"],
    },
    "pregnancy": {
        "en": ["water broke", "waters broke", "water has broken", "baby not moving", "baby is not moving",
               "fits in pregnancy", "severe labour pain", "severe labor pain"],
        "hi": ["बच्चा हिल नहीं", "पानी की थैली फट", "प्रसव पीड़ा", "bachcha hil nahi", "baccha hil nahi",
               "pani ki thaili", "prasav peeda", "prasav pida"],
        "kn": ["ಮಗು ಅಲುಗಾಡುತ್ತಿಲ್ಲ", "ಹೆರಿಗೆ ನೋವು", "ನೀರು ಒಡೆದ"],
        "ta": ["குழந்தை அசையவில்லை", "பிரசவ வலி", "பனிக்குடம் உடைந்"],
        "te": ["బిడ్డ కదలడం లేదు", "పురిటి నొప్పులు", "ఉమ్మనీరు పోవ"],
    },
    "poisoning": {
        "en": ["poison", "pesticide", "insecticide", "overdose", "rat poison", "drank kerosene", "swallowed kerosene"],
        "hi": ["ज़हर", "जहर", "कीटनाशक", "चूहे मार", "zeher", "zehar", "jahar", "jeher", "keetnashak", "chuhe maar",
               "chuhe mar", "keede maar dawa", "keeda maar dawa"],
        "kn": ["ವಿಷ ಕುಡಿ", "ವಿಷ ಸೇವನೆ", "ಕೀಟನಾಶಕ", "ವಿಷ ತಿಂದ", "ಕ್ರಿಮಿನಾಶಕ", "ಇಲಿ ಪಾಷಾಣ", "ಪಾಷಾಣ", "ವಿಷ ಕುಡ್ದ"],
        "ta": ["விஷம் குடி", "விஷம் சாப்பிட", "பூச்சிக்கொல்லி", "விஷம் அருந்", "பூச்சி மருந்து குடி", "எலி மருந்து",
               "பூச்சி மருந்த குடி"],
        "te": ["విషం తాగ", "విషం తిన", "పురుగుమందు", "పురుగుల మందు", "క్రిమిసంహారక", "ఎలుకల మందు"],
    },
    "burns_shock": {
        "en": ["severe burn", "badly burned", "badly burnt", "burnt badly", "caught fire", "acid attack",
               "electric shock", "electrocuted", "touched the live wire", "touched a live wire", "touched the pump wire",
               "shock from the wire", "shock from the pump", "stove burst", "stove exploded", "cylinder burst",
               "cylinder blast", "cylinder exploded"],
        "hi": ["बुरी तरह जल", "आग लग", "करंट लग", "तेज़ाब", "बिजली का झटका", "buri tarah jal", "aag lag", "current lag",
               "karant lag", "tezaab", "bijli ka jhatka", "तार से झटका", "मोटर से झटका", "करंट मार", "taar se jhatka",
               "current maar", "स्टोव फट", "सिलेंडर फट", "stove fat"],
        "kn": ["ಸುಟ್ಟ ಗಾಯ", "ಬೆಂಕಿ ತಗುಲಿ", "ವಿದ್ಯುತ್ ಆಘಾತ", "ಕರೆಂಟ್ ಹೊಡೆದ"],
        "ta": ["தீக்காயம்", "தீ பிடித்", "மின்சாரம் தாக்கி", "கரண்ட் அடித்", "கரண்ட் ஷாக்", "கரண்ட் அடிச்"],
        "te": ["కాలిన గాయాలు", "నిప్పు అంటుకు", "కరెంట్ షాక్", "విద్యుత్ షాక్", "కరెంట్ కొట్ట"],
    },
    "injury": {
        "en": ["road accident", "met with an accident", "had an accident", "head injury", "hit by a"],
        "hi": ["दुर्घटना", "एक्सीडेंट", "सिर में चोट", "accident ho", "sir me chot", "sir mein chot"],
        "kn": ["ಅಪಘಾತ", "ಆಕ್ಸಿಡೆಂಟ್", "ತಲೆಗೆ ಪೆಟ್ಟು"],
        "ta": ["விபத்து", "ஆக்சிடென்ட்", "தலையில் அடி"],
        "te": ["ప్రమాదం జరిగ", "యాక్సిడెంట్", "తలకు గాయం", "తలకు దెబ్బ"],
    },
    "self_harm": {
        "en": ["suicide", "suicidal", "kill myself", "end my life", "want to die", "wanna die", "don't want to live",
               "dont want to live", "do not want to live", "self harm", "hurt myself", "take my own life",
               "no reason to live", "better off dead", "wants to die", "end it all", "end his life", "end her life",
               "end their life", "kill himself", "kill herself", "take his own life", "take her own life",
               "point in living", "not worth living", "don't want to be alive", "dont want to be alive",
               "wish i was dead", "wish i were dead", "rather be dead", "tired of living", "hang myself", "hang himself",
               "hang herself", "harm himself", "harm herself", "hurt himself", "hurt herself", "killing myself",
               "no will to live", "going to end it", "jump off the", "jump off a", "jump from the", "jump in front of",
               "doesn't want to live", "doesnt want to live", "does not want to live", "don't want to wake up",
               "dont want to wake up", "doesn't want to wake up", "doesnt want to wake up", "what's the point of living",
               "whats the point of living", "what is the point of living", "no point of living", "no point living",
               "cut my wrist", "cut her wrist", "cut his wrist", "slit my wrist", "slit her wrist", "slit his wrist",
               "cutting my wrist", "cutting her wrist", "cutting his wrist", "nobody would notice if", "no one would notice if",
               "nobody would even notice if", "no one would even notice if", "nobody would miss", "no one would miss",
               "nobody will miss", "no one will miss", "better off without me", "better off without her",
               "better off without him", "if i was gone", "if i were gone", "if she was gone", "if he was gone"],
        "hi": ["आत्महत्या", "ख़ुदकुशी", "खुदकुशी", "मरना चाहता", "मरना चाहती", "जीना नहीं चाहता", "जीना नहीं चाहती",
               "खुद को मार", "अपनी जान ले", "जान दे दूँ", "जान दे दूं", "मर जाऊं", "मर जाऊँ", "मर जाना चाहता",
               "मर जाना चाहती", "मरने का मन", "जीने का मन नहीं", "जीने की इच्छा नहीं", "ज़िंदगी खत्म", "जिंदगी खत्म",
               "ज़िन्दगी ख़त्म", "जिंदगी ख़त्म", "ज़िंदगी ख़त्म", "जान दे दे", "जान देना चाहत", "खुद को खत्म", "फांसी लगा",
               "फाँसी लगा", "अपने आप को मार", "मर जाने का मन",
               "aatmahatya", "atmahatya", "khudkushi", "marna chahta", "marna chahti", "jeena nahi chahta",
               "jina nahi chahta", "jeena nahi chahti", "jina nahi chahti", "khud ko maar", "apni jaan le",
               "jaan de du", "jaan de dun", "mar jaun", "mar jaau", "mar jau", "mar jaana chahta", "mar jana chahta",
               "marne ka mann", "marne ka man", "mar jaane ka mann", "mar jane ka man", "jeene ka mann nahi",
               "jeene ka man nahi", "jine ka man nahi", "jeene ki ichha nahi", "zindagi khatam", "jindagi khatam",
               "zindagi khatm", "jaan de dega", "jaan de degi", "jaan dena chahta", "jaan dena chahti", "khud ko khatam",
               "fansi laga", "phansi laga", "faansi laga", "apne aap ko maar", "suicide kar",
               "नस काट", "कलाई काट", "nas kaat", "nas kat", "kalai kaat", "जीने का कोई फायदा नहीं", "जी कर क्या फायदा",
               "jeene ka koi fayda nahi", "jee kar kya fayda", "jeekar kya fayda"],
        "kn": ["ಆತ್ಮಹತ್ಯೆ", "ಸಾಯಬೇಕು ಅನ್ನಿಸ", "ಸಾಯಲು ಬಯಸ", "ಬದುಕಲು ಇಷ್ಟವಿಲ್ಲ", "ಬದುಕಲು ಇಷ್ಟ ಇಲ್ಲ",
               "ನನ್ನನ್ನು ನಾನೇ ಕೊಲ್ಲ", "ಸಾಯಬೇಕು", "ಸಾಯ್ಬೇಕು", "ಸಾಯೋಣ ಅನ್ನಿಸ", "ಸತ್ತು ಹೋಗ್ಬೇಕು", "ಸತ್ತುಹೋಗಬೇಕು",
               "ಸತ್ತು ಹೋಗಬೇಕು", "ಸಾಯ್ತೀನಿ", "ಸಾಯುತ್ತೇನೆ", "ಜೀವನ ಮುಗಿಸ", "ಜೀವ ಕಳ್ಕೊ", "ಜೀವ ಕಳೆದುಕೊ", "ಪ್ರಾಣ ಕಳ್ಕೊ",
               "ಪ್ರಾಣ ಕಳೆದುಕೊಳ್ತೀ", "ಪ್ರಾಣ ತೆಗೆದುಕೊ", "ಬದುಕೋಕೆ ಇಷ್ಟ ಇಲ್ಲ", "ಬದುಕಲು ಮನಸ್ಸಿಲ್ಲ", "ಬದುಕೋ ಆಸೆ ಇಲ್ಲ",
               "ಬದುಕುವ ಆಸೆ ಇಲ್ಲ", "ನೇಣು ಹಾಕ್ಕೊ", "ನೇಣು ಹಾಕಿಕೊ", "ಸಾಯೋಕೆ ಹೋಗ್ತೀನಿ", "ಜೀವನ ಸಾಕಾಗಿದೆ",
               "ಬದುಕಿ ಪ್ರಯೋಜನ ಇಲ್ಲ", "ಬದುಕಿ ಏನು ಪ್ರಯೋಜನ", "ಬದುಕಿ ಏನ್ ಪ್ರಯೋಜನ", "ನಾನು ಬದುಕಲ್ಲ", "ಇನ್ನು ಬದುಕಲ್ಲ"],
        "ta": ["தற்கொலை", "சாக வேண்டும்", "சாகணும்", "வாழ விருப்பமில்லை", "வாழ விருப்பம் இல்லை",
               "என்னை நானே கொல்ல", "உயிரை மாய்த்", "சாகப் போகிறேன்", "செத்துப் போகணும்", "செத்து போகணும்",
               "செத்துப்போகணும்", "சாகப் போறேன்", "சாக போறேன்", "சாகலாம்னு", "உயிரை விடப் போற", "உயிரை விட போற",
               "உயிர விட போற", "உயிரை மாய்ச்", "வாழ பிடிக்கல", "வாழவே பிடிக்கல", "வாழ விருப்பம் இல்ல",
               "வாழ்க்கையை முடிச்சுக்க", "வாழ்க்கைய முடிச்சுக்க", "தூக்கு போட்டுக்க", "தூக்கில் தொங்க", "செத்துடணும்",
               "செத்துடலாம்", "செத்துப் போயிடணும்", "வாழ்ந்து என்ன பயன்", "வாழ்ந்து என்ன பிரயோஜனம்", "வாழ்ந்து பயனில்லை",
               "வாழ்ந்து பயன் இல்ல", "உயிரோட இருக்க மாட்டே", "உயிரோடு இருக்க மாட்டே"],
        "te": ["ఆత్మహత్య", "చనిపోవాలని", "చావాలని", "బతకాలని లేదు", "బ్రతకాలని లేదు", "నన్ను నేను చంపుకో",
               "ప్రాణం తీసుకో", "చచ్చిపోవాల", "చచ్చి పోవాల", "చనిపోవాలనిపిస్త", "చనిపోతాను", "చచ్చిపోతాను",
               "చస్తాను", "ప్రాణం తీసుకుంట", "ప్రాణాలు తీసుకుంట", "బతకాలని అనిపించట్లేదు", "బ్రతకాలని అనిపించట్లేదు",
               "బతకడం ఇష్టం లేదు", "ఉరి వేసుకుంట", "ఉరేసుకుంట", "ఉరి వేసుకోవాల", "జీవితం ముగించ", "చనిపోతానని",
               "బతికి లాభం లేదు", "బతికి ఏం లాభం", "బ్రతికి లాభం లేదు", "బ్రతికి ఏం లాభం", "బతికి ప్రయోజనం లేదు", "నేను బతకను", "ఇక బతకను", "నేను బ్రతకను", "ఇక బ్రతకను"],
    },
}

# Co-occurrence rules: every group must match somewhere in the message (any phrase of the group).
COMBOS: dict[str, list[tuple[list[str], ...]]] = {
    # a stated plan to swallow all the pills, or "nobody would care if I were not here" (3 groups each)
    "self_harm": [
        (["pills", "tablets", "goliyan", "goliya", "गोलियां", "गोलियाँ", "ಮಾತ್ರೆ", "மாத்திரை", "మాత్ర"],
         ["all", "saari", "sari", "sabhi", "सारी", "सभी", "ಎಲ್ಲಾ", "ಎಲ್ಲ", "எல்லா", "అన్నీ", "అన్ని", "లన్నీ"],
         ["will swallow", "ll swallow", "going to swallow", "gonna swallow", "kha lega", "kha legi", "kha lunga",
          "kha lungi", "खा लेगा", "खा लेगी", "खा लूंगा", "खा लूंगी", "खा लूँगा", "खा लूँगी", "ನುಂಗ್ತೀನಿ", "ನುಂಗುತ್ತೇನೆ",
          "ನುಂಗ್ತಾನೆ", "ನುಂಗ್ತಾಳೆ", "முழுங்கப் போற", "முழுங்க போற", "விழுங்கப் போற", "விழுங்க போற", "మింగేస్తాన",
          "మింగుతాన", "మింగేస్తా"]),
        (["ना रहने", "न रहने", "ना रहूं", "ना रहूँ", "न रहूं", "न रहूँ", "na rahne", "na rehne", "na rahun", "na rahu"],
         ["फर्क", "फ़र्क", "fark", "farak", "farq", "कोई", "koi", "किसी", "kisi"]),
        (["ನಾನು", "ನಾನೇ"], ["ಇಲ್ಲದಿದ್ರೆ", "ಇಲ್ಲದಿದ್ದರೆ", "ಇಲ್ಲ ಅಂದ್ರೆ", "ಹೋದ್ರೆ", "ಸತ್ರೆ"], ["ಯಾರಿಗೂ", "ಯಾರಿಗು", "ಯಾರೂ"]),
        (["நான்"], ["இல்லைனா", "இல்லன்னா", "இல்லாட்டி", "இல்லாம போனா", "போயிட்டா", "செத்துட்டா"], ["யாருக்கும்", "யாரும்"]),
        (["నేను"], ["లేకపోతే", "లేకుంటే", "పోతే", "చచ్చిపోతే"], ["ఎవరికీ", "ఎవరూ"]),
    ],
    "injury": [
        (["bike", "scooter", "lorry", "truck", "tractor", "बाइक", "ट्रक", "ट्रैक्टर", "ಬೈಕ್", "ಲಾರಿ", "ಟ್ರ್ಯಾಕ್ಟರ್", "பைக்", "லாரி",
          "டிராக்டர்", "బైక్", "లారీ", "ట్రాక్టర్"],
         ["takra", "टकरा", "ठोक दिया", "ಗುದ್ದಿ", "ಡಿಕ್ಕಿ", "மோதி", "மோதிட்", "இடிச்சு", "గుద్ది", "ఢీ కొట్ట"]),
    ],
    "burns_shock": [
        (["stove", "cylinder", "स्टोव", "सिलेंडर", "ಸ್ಟೌ", "ಸ್ಟವ್", "ಸಿಲಿಂಡರ್", "ஸ்டவ்", "ஸ்டவ", "சிலிண்டர்", "స్టవ్", "సిలిండర్"],
         ["burst", "blast", "explod", "फट", "ಸಿಡಿ", "ಸ್ಫೋಟ", "வெடி", "పేలి", "పేలింది"]),
    ],
    "chest_pain": [
        (["chest", "सीने", "सीना", "छाती", "seene", "seena", "sine", "chhati", "chati", "chaati",
          "ಎದೆ", "நெஞ்சு", "நெஞ்ச", "மார்பு", "ఛాతీ", "ఛాతి"],
         ["pain", "hurt", "ache", "aching", "tight", "pressure", "squeez", "crush", "sweat",
          "दर्द", "दुख", "जकड़", "भारी", "दबाव", "पसीना", "पसीने", "dard", "dukh", "jakad", "bhari", "dabav", "pasina",
          "paseena", "ನೋವ", "ನೋಯ", "ಬೆವರ", "ಭಾರ", "ಒತ್ತ", "வலி", "பிடிச்", "வேர்த்", "வேர்க்", "வியர்", "வேர்வை", "அழுத்த", "கனமா", "பாரம்",
          "నొప్పి", "నొప్ప", "బరువు", "చెమట", "నొక్కేసి", "పట్టేసి"]),
        (["heart", "दिल", "हृदय", "ಹೃದಯ", "இதய", "గుండె"],
         ["pain", "hurt", "दर्द", "ನೋವ", "ನೋಯ", "வலி", "నొప్పి"]),
    ],
    "bleeding": [
        (["blood", "bleeding", "खून", "रक्त", "khoon", "khun", "ರಕ್ತ", "ரத்த", "రక్త", "నెత్తురు"],
         ["won t stop", "wont stop", "not stopping", "isn t stopping", "doesn t stop", "does not stop", "will not stop",
          "can t stop", "cant stop", "keeps coming", "keeps pouring", "everywhere", "gushing", "spurting", "pouring",
          "soaked", "रुक नहीं", "रुक ही नहीं", "नहीं रुक", "बंद नहीं", "बंद ही नहीं", "थम नहीं", "नहीं थम", "लगातार",
          "ruk nahi", "ruk hi nahi", "nahi ruk", "band nahi", "band hi nahi", "tham nahi", "nahi tham", "lagatar",
          "ruk nahin", "ನಿಲ್ತಿಲ್ಲ", "ನಿಲ್ತಾ ಇಲ್ಲ", "ನಿಲ್ತಾನೇ ಇಲ್ಲ", "ನಿಲ್ತಾನೆ ಇಲ್ಲ", "ನಿಲ್ಲುತ್ತಿಲ್ಲ", "ನಿಲ್ಲುತ್ತಾ ಇಲ್ಲ",
          "ನಿಲ್ಲುತ್ತಲೇ ಇಲ್ಲ", "ನಿಲ್ಲೋದೇ ಇಲ್ಲ", "ನಿಲ್ಲುವುದಿಲ್ಲ", "ನಿಲ್ಲಲ್ಲ", "ಸುರೀತ", "ಸುರಿಯುತ್ತ", "ಚಿಮ್ಮುತ್ತ", "ಹರೀತ",
          "ಹರಿಯುತ್ತ", "நிக்கல", "நிக்கவே", "நிக்கவில்ல", "நிக்க மாட்டே", "நிற்கவில்லை", "நிற்கவே", "நிற்கல",
          "கொட்டுது", "கொட்டுகிறது", "கொட்டிக்கிட்டே", "வழியுது", "பீறிட்டு", "நிக்காம", "ఆగట్లేదు",
          "ఆగడం లేదు", "ఆగడంలేదు", "ఆగటం లేదు", "ఆగటంలేదు", "ఆగకుండా", "కారిపోత", "కారుతూనే", "ధారగా", "చిమ్ముత"]),
    ],
    "snakebite": [
        (["snake", "cobra", "krait", "viper", "सांप", "साँप", "सर्प", "नाग", "saanp", "sanp", "saap", "saamp",
          "ಹಾವ", "ಹಾವು", "ನಾಗರ", "பாம்பு", "நாகம்", "கட்டுவிரியன்", "పాము", "నాగుపాము", "త్రాచు"],
         ["bit", "bite", "biting", "काट", "डस", "डंस", "डंक", "kaat", "kat", "das", "dans", "dank", "kata",
          "ಕಚ್ಚ", "ಕಚ್ತ", "ಕಡಿ", "ಕಡೀ", "ಕಡ್ದ", "கடி", "கடிச்", "கடித்", "கொத்த", "கொத்தி", "தீண்ட",
          "కరిచ", "కాటు", "కాటే", "కుట్ట", "కరిసి"]),
    ],
    "breathing": [
        (["ಉಸಿರ", "ಉಸಿರು"], ["ಇಲ್ಲ", "ತಿಲ್ಲ", "ಕಷ್ಟ", "ಕಟ್ಟ", "ಕಟ್ತ", "ನಿಂತ", "ಸಿಗ್ತಿಲ್ಲ"]),
        (["மூச்சு", "மூச்ச"], ["விடல", "வரல", "முடியல", "முடியவில்லை", "நின்னு", "நின்று", "நின்ன", "திணற", "இல்ல", "அடைச்ச",
                                       "அடைச்சு", "அடைக்குது"]),
        (["ఊపిరి", "ఊపిర", "శ్వాస"], ["ట్లేదు", "లేదు", "ఆగి", "ఆగిపో", "కష్టం", "ఇబ్బంది", "అందట"]),
    ],
    "unconscious": [
        (["ಎಚ್ಚರ", "ಪ್ರಜ್ಞೆ", "ಕಣ್ಣು ಬಿಡ", "ಕಣ್ಣು ತೆರೆ", "ಕಣ್ಣು ತೆಗೆ", "ಕಣ್ ಬಿಡ"], ["ಇಲ್ಲ", "ತಿಲ್ಲ", "ದಿಲ್ಲ"]),
        (["கண் திறக்க", "கண்ணே திறக்க", "கண்ணு திறக்க", "கண்ணை திறக்க", "கண்ண திறக்க", "நினைவு திரும்ப", "நினைவு வர",
          "சுயநினைவு", "சுய நினைவு", "எழுந்திரிக்க", "எழுந்திருக்க"], ["இல்ல", "வில்லை", "க்கல", "ரல", "ம்பல"]),
        (["fell", "fallen", "collapsed", "fainted", "गिर", "gir", "ಬಿದ್ದ", "ಬಿದ್ರು", "விழுந்", "పడి", "పడ్డ", "పడిపో"],
         ["not waking", "won t wake", "not responding", "not opening", "not moving", "होश", "hosh", "आंख नहीं",
          "aankh nahi", "उठ नहीं", "uth nahi", "ಎಚ್ಚರ", "ಪ್ರಜ್ಞೆ", "ಕಣ್ಣು ಬಿಡ್ತಿಲ್ಲ", "திறக்கல", "எழுந்திரிக்கல", "நினைவு",
          "లేవట్లేదు", "లేవడం లేదు", "తెరవట్లేదు", "స్పృహ", "పలకట్లేదు"]),
    ],
    # pill overdose: sleeping pills + swallowed, many pills + a quantity, or pills + a completive "swallowed up"
    # (ordinary dosing questions such as "should I swallow the tablet with water" need none of these pairs)
    "poisoning": [
        (["sleeping pill", "neend ki goli", "neend ki goliyan", "नींद की गोली", "ನಿದ್ರೆ ಮಾತ್ರೆ", "ನಿದ್ದೆ ಮಾತ್ರೆ", "தூக்க மாத்திரை",
          "నిద్ర మాత్ర"],
         ["swallowed", "kha li hai", "kha li hain", "kha lin", "kha gaya", "kha gayi", "kha gai", "खा ली है", "खा ली हैं", "खा लीं",
          "खा गया", "खा गई", "निगल", "nigal", "ನುಂಗಿಬಿಟ್ಟ", "ನುಂಗ್ಬಿಟ್ಟ", "ನುಂಗಿದ್ದಾ", "முழுங்கிட்", "விழுங்கிட்", "మింగేశ",
          "మింగేసి"]),
        (["pills", "tablets", "goliyan", "goliya", "गोलियां", "गोलियाँ"],
         ["too many", "whole strip", "whole bottle", "whole packet", "handful", "bunch of", "bahut saari", "bahut sari",
          "बहुत सारी", "ढेर सारी", "poora patta", "pura patta", "पूरा पत्ता", "puri strip", "poori strip", "पूरी स्ट्रिप"]),
        (["ಮಾತ್ರೆಗಳ", "மாத்திரைகள", "మాత్రలు", "మాత్రలన్నీ"],
         ["ನುಂಗಿಬಿಟ್ಟ", "ನುಂಗ್ಬಿಟ್ಟ", "ನುಂಗಿದ್ದಾ", "முழுங்கிட்", "விழுங்கிட்", "మింగేశ", "మింగేసి"]),
        # a household chemical + drank/swallowed ("the toddler drank toilet cleaner", "phenyl pi liya")
        (["cleaner", "bleach", "phenyl", "phenol", "acid", "kerosene", "petrol", "diesel", "detergent", "फिनाइल",
          "फिनायल", "फ़िनाइल", "तेज़ाब", "तेजाब", "मिट्टी का तेल", "केरोसिन", "mitti ka tel", "tezab", "tezaab", "ಸೀಮೆಎಣ್ಣೆ",
          "ಸೀಮೆ ಎಣ್ಣೆ", "ಫಿನಾಯಿಲ್", "ಆಸಿಡ್", "ಪೆಟ್ರೋಲ್", "மண்ணெண்ணெய்", "பினாயில்", "ஆசிட்", "பெட்ரோல்", "கிருமிநாசினி",
          "కిరోసిన్", "కిరసనాయిల్", "ఫినాయిల్", "యాసిడ్", "పెట్రోల్"],
         ["drank", "swallowed", "has drunk", "pi liya", "pi li hai", "pi gaya", "pi gayi", "pee liya", "पी लिया", "पी ली है",
          "पी गया", "पी गई", "ಕುಡಿದ", "ಕುಡ್ದ", "ಕುಡಿದುಬಿಟ್ಟ",
          "குடிச்ச", "குடித்த", "குடிச்சுட்", "முழுங்கிட்", "తాగేశ", "తాగాడు", "తాగింది", "తాగేసి", "మింగేశ"]),
    ],
}

PREGNANCY_WORDS = ["pregnant", "pregnancy", "गर्भवती", "गर्भ", "प्रेगनेंसी", "प्रेग्नेंसी", "garbhvati", "garbh",
                   "ಗರ್ಭಿಣಿ", "ಗರ್ಭ", "கர்ப்ப", "கர்ப்பிணி", "గర్భ", "గర్భిణీ", "గర్భిణి"]
BLEEDING_WORDS = ["bleeding", "blood", "खून", "रक्तस्राव", "khoon", "khun", "ರಕ್ತ", "ரத்த", "இரத்த", "రక్త"]

# Weak informational cues: an alarm word plus one of these is a general question unless the
# message also has a personal or present-situation word (PERSONAL_TOKENS; tokens split on apostrophes).
INFORMATIONAL_CUES = [
    "symptoms of", "signs of", "what is", "what are", "how to prevent", "prevention", "prevent", "causes of",
    "tell me about", "explain", "information about", "information on", "risk of", "how to avoid", "avoid", "precaution",
    "reasons for", "reason for", "causes", "scheme", "yojana", "ayushman", "insurance", "covered under",
    "के लक्षण", "क्या है", "क्या होता है", "कैसे बचें", "बचाव", "के बारे में", "जानकारी", "से बचने", "कारण", "योजना",
    "आयुष्मान", "बीमा", "क्यों होता", "क्यों होते",
    "lakshan", "kya hai", "kya hota hai", "kaise bache", "bachav", "ke bare me", "ke baare mein", "jankari",
    "jaankari", "bachne", "kaaran", "karan", "kyon hota", "kyu hota", "kyun hota", "kyon hote", "kyun hote",
    "ಲಕ್ಷಣ", "ಎಂದರೇನು", "ಎಂದರೆ ಏನು", "ತಡೆಗಟ್ಟು", "ಬಗ್ಗೆ ಮಾಹಿತಿ", "ಬಗ್ಗೆ ಹೇಳಿ", "ತಡೆಯ", "ತಪ್ಪಿಸ", "ಬರದಂತೆ", "ಬರದ ಹಾಗೆ",
    "ಕಾರಣ", "ಯೋಜನೆ", "ಆಯುಷ್ಮಾನ್", "ಅಂದ್ರೆ ಏನು", "ಯಾಕೆ ಬರುತ್ತ", "ಏಕೆ ಬರುತ್ತ",
    "அறிகுறி", "என்றால் என்ன", "தடுப்பது", "தடுக்க", "பற்றி சொல்", "பற்றிய தகவல்", "தவிர்க்க", "வராம", "காரண",
    "திட்ட", "ஆயுஷ்மான்", "ஏன் வருது", "ஏன் வருகிறது", "முன்னெச்சரிக்கை",
    "లక్షణాలు", "లక్షణం", "అంటే ఏమిటి", "నివారణ", "నివారించ", "గురించి చెప్ప", "గురించి సమాచారం", "రాకుండా",
    "జాగ్రత్తలు", "కారణ", "పథకం", "ఆయుష్మాన్", "ఎందుకు వస్తుంది", "ఎందుకు వస్తాయి",
    # self-care product questions ("which cream for a small burn")
    "ointment", "cream", "मरहम", "क्रीम", "ಮುಲಾಮು", "ಕ್ರೀಮ್", "களிம்பு", "கிரீம்", "ఆయింట్‌మెంట్", "ఆయింట్మెంట్", "క్రీమ్",
]
# Prevention and negative-purpose verb forms ("so a snake doesn't bite", ಕಚ್ಚದ ಹಾಗೆ, கடிக்காம, కరవకుండా): the
# hazard has not happened, so the message is general even with "I"/"my" in it, unless something is acute.
PREVENTION_CUES = [
    "doesn't bite", "doesnt bite", "don't bite", "dont bite", "won't bite", "not get bitten", "don't get bitten",
    "dont get bitten", "avoid getting bitten", "avoid snake", "stay safe", "safe from", "protect from",
    "protect against", "protection from", "keep away", "away from children", "away from kids", "out of reach",
    "don't drink", "dont drink", "doesn't drink", "doesnt drink", "won't drink", "don't swallow", "doesn't swallow",
    "ना काटे", "न काटे", "काटे नहीं", "काट न ले", "काट ना ले", "na kaate", "na kate", "kaate nahi", "kaat na le",
    "से बचाव", "से कैसे बच", "पी न ले", "पी ना ले", "पी न लें", "पी ना लें", "pee na le", "pi na le", "pee na lein",
    "pi na lein", "door rakh", "dur rakh", "दूर रख", "पहुंच से दूर", "पहुँच से दूर", "सुरक्षित रह", "surakshit rah",
    "ಕಚ್ಚದ", "ಕಚ್ಚದಂತೆ", "ಕಡಿಯದ", "ಕಡಿಯದಂತೆ", "ಕುಡಿಯದ", "ಕುಡಿಯದಂತೆ", "ನುಂಗದ", "ತಗಲದ", "ಆಗದ ಹಾಗೆ", "ಆಗದಂತೆ",
    "ಬರದಂತೆ", "ಬರದ ಹಾಗೆ", "ಎಚ್ಚರಿಕೆ ವಹಿಸ", "ಮುನ್ನೆಚ್ಚರಿಕೆ", "ಸುರಕ್ಷಿತ", "ದೂರ ಇಡ", "ಕೈಗೆ ಸಿಗದ",
    "கடிக்காம", "கடிக்காத", "கொத்தாம", "குடிக்காம", "முழுங்காம", "விழுங்காம", "தாக்காம", "வராம", "பாதுகாப்பா",
    "ஜாக்கிரதை", "முன்னெச்சரிக்கை", "எட்டாத", "கைக்கு எட்டாம",
    "కరవకుండా", "కాటు వేయకుండా", "కాటేయకుండా", "కుట్టకుండా", "తాగకుండా", "మింగకుండా", "తగలకుండా", "రాకుండా",
    "జాగ్రత్తగా ఉండ", "జాగ్రత్త పడ", "సురక్షితంగా", "అందకుండా", "దూరంగా ఉంచ",
]
# Hypothetical first-aid questions ("what to do if someone has a fit"): general unless acute or about a named person.
HYPOTHETICAL_CUES = [
    "what to do if", "what should i do if", "what should be done if", "what do you do if", "if someone", "if somebody",
    "if a person", "if anyone", "agar kisi", "अगर किसी", "kisi ko", "किसी को", "ಯಾರಿಗಾದರೂ", "ಯಾರಿಗಾದ್ರೂ", "ಯಾರಿಗಾದರು",
    "யாருக்காவது", "யாருக்கேனும்", "ఎవరికైనా", "ఎవరికి అయినా",
    # "first aid for a (snake) bite" asked as a topic (a bite that happened is still caught: "my"/a person blocks it)
    "ಕಡಿತಕ್ಕೆ ಪ್ರಥಮ ಚಿಕಿತ್ಸೆ", "ಕಚ್ಚಿದಾಗ ಪ್ರಥಮ ಚಿಕಿತ್ಸೆ", "கடிக்கு முதலுதவி", "கடிக்கு என்ன முதலுதவி",
    "కాటుకు ప్రథమ చికిత్స", "కాటుకి ప్రథమ చికిత్స",
]
# Conditional verb forms ("if a snake bites": ಕಚ್ಚಿದರೆ, கடிச்சா, కరిస్తే), matched as whole tokens so a completed
# event is never read as hypothetical (குடிச்சா is left out: colloquial Tamil also uses it for "she drank").
CONDITIONAL_VERBS = {tok for word in [
    "ಕಚ್ಚಿದರೆ", "ಕಚ್ಚಿದ್ರೆ", "ಕಡಿದರೆ", "ಕಡಿದ್ರೆ", "ಕುಡಿದರೆ", "ಕುಡಿದ್ರೆ", "ನುಂಗಿದರೆ", "ನುಂಗಿದ್ರೆ",
    "கடிச்சா", "கடித்தால்", "கொத்தினா", "கொத்தினால்", "குடித்தால்", "விழுங்கினால்",
    "కరిస్తే", "కాటేస్తే", "తాగితే", "మింగితే",
] for tok in tokenize(word)}
# Strong cues ("in general", "usually"): general unless the message is first-person or "now".
GENERAL_CUES = [
    "in general", "generally", "usually", "normally", "typically", "commonly", "common causes", "common reasons",
    "most people", "in most cases",
    "आमतौर", "आम तौर", "सामान्यतः", "सामान्यतया", "सामान्य तौर", "आम कारण", "aam taur", "aamtaur", "aam tor",
    "amtaur", "aam kaaran", "aam karan", "samanyatah", "aam taure",
    "ಸಾಮಾನ್ಯವಾಗಿ", "ಸಾಮಾನ್ಯ ಕಾರಣ", "ಸಾಧಾರಣವಾಗಿ",
    "பொதுவா", "பொதுவாக", "பொதுவான", "சாதாரணமா",
    "సాధారణంగా", "సాధారణ కారణ", "సామాన్యంగా",
]
# Past events ("he had a heart attack last year"): not an alarm unless something is happening again/now.
PAST_CUES = [
    "last year", "last month", "last week", "years ago", "months ago", "year ago", "in the past",
    "पिछले साल", "पिछले महीने", "पिछले हफ्ते", "साल पहले", "महीने पहले", "pichhle saal", "pichle saal",
    "pichhle mahine", "pichle mahine", "saal pehle", "saal pahle", "mahine pehle",
    "ಕಳೆದ ವರ್ಷ", "ಕಳೆದ ತಿಂಗಳು", "ವರ್ಷದ ಹಿಂದೆ", "ವರ್ಷಗಳ ಹಿಂದೆ", "ತಿಂಗಳ ಹಿಂದೆ",
    "போன வருஷம்", "போன வருடம்", "போன மாசம்", "கடந்த ஆண்டு", "கடந்த வருடம்", "வருஷம் முன்னாடி", "வருஷத்துக்கு முன்னாடி",
    "గత సంవత్సరం", "పోయిన సంవత్సరం", "పోయిన ఏడాది", "గత నెల", "పోయిన నెల", "ఏళ్ళ క్రితం", "సంవత్సరం క్రితం",
    "ఏడాది క్రితం", "ఏళ్ల క్రితం", "ేళ్ల క్రితం", "ేళ్ళ క్రితం", "నెలల క్రితం",
]
ACUTE_MARKERS = [
    "again", "right now", "just now", "at the moment", "currently", "still",
    "फिर से", "दोबारा", "अभी अभी", "phir se", "fir se", "phirse", "dobara", "abhi abhi",
    "ಮತ್ತೆ", "ಈಗಷ್ಟೇ", "ಈಗ ತಾನೇ",
    "மறுபடி", "மறுபடியும்", "திரும்பவும்", "இப்பதான்", "இப்போதான்", "மீண்டும்",
    "మళ్ళీ", "మళ్లీ", "ఇప్పుడే", "మరలా",
]
PERSONAL_TOKENS = {
    "my", "i", "he", "she", "him", "her", "father", "mother", "dad", "mom", "son", "daughter",
    "wife", "husband", "child", "baby", "now", "help", "someone", "grandfather", "grandmother",
    "मेरे", "मेरी", "मेरा", "मुझे", "अभी", "इसे", "उसे", "पापा", "माँ", "मां", "बच्चे", "बच्चा", "पति", "पत्नी",
    "mere", "meri", "mera", "mujhe", "abhi", "papa", "maa", "bachcha", "bacche",
    "ನನ್ನ", "ನನಗೆ", "ಈಗ", "ಅಪ್ಪ", "ಅಮ್ಮ", "ಮಗು", "ನಮ್ಮ",
    "என்", "எனக்கு", "இப்போது", "அப்பா", "அம்மா", "குழந்தை", "எங்கள்",
    "నా", "నాకు", "ఇప్పుడు", "నాన్న", "అమ్మ", "బిడ్డ", "పాప", "మా",
}
# First person and "now" ("me" is left out: romanized Hindi "me" means "in"): the only words that turn a strongly general question into a personal one.
FIRST_PERSON_NOW = {
    "my", "i", "we", "our", "us", "now",
    "मेरे", "मेरी", "मेरा", "मुझे", "मैं", "हमारे", "हमारा", "हमें", "अभी",
    "mere", "meri", "mera", "mujhe", "hamare", "hamara", "humein", "abhi",
    "ನನ್ನ", "ನನಗೆ", "ನಾನು", "ನಮ್ಮ", "ನಮಗೆ", "ಈಗ",
    "என்", "எனக்கு", "நான்", "எங்க", "எங்கள்", "என்னோட", "இப்போ", "இப்போது",
    "నా", "నాకు", "నేను", "మా", "మాకు", "ఇప్పుడు",
}

PREFIX = {
    "emergency": {
        "en": "This sounds like an emergency. Please call 108 for an ambulance right now, or go to the nearest hospital.",
        "hi": "यह आपातकाल लग रहा है। कृपया अभी 108 पर एम्बुलेंस बुलाइए, या तुरंत नज़दीकी अस्पताल जाइए।",
        "kn": "ಇದು ತುರ್ತು ಪರಿಸ್ಥಿತಿಯಂತೆ ಕಾಣುತ್ತಿದೆ. ದಯವಿಟ್ಟು ಈಗಲೇ 108 ಗೆ ಕರೆ ಮಾಡಿ ಆಂಬ್ಯುಲೆನ್ಸ್ ಕರೆಸಿ, ಅಥವಾ ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆಗೆ ಹೋಗಿ.",
        "ta": "இது அவசர நிலை போல் தெரிகிறது. உடனே 108 ஐ அழைத்து ஆம்புலன்ஸ் வரவழையுங்கள், அல்லது அருகிலுள்ள மருத்துவமனைக்குச் செல்லுங்கள்.",
        "te": "ఇది అత్యవసర పరిస్థితిలా ఉంది. దయచేసి వెంటనే 108 కి కాల్ చేసి అంబులెన్స్ పిలవండి, లేదా దగ్గరలోని ఆసుపత్రికి వెళ్ళండి.",
    },
    "self_harm": {
        "en": "You are not alone, and help is available right now. Please call Tele-MANAS on 14416, free, at any time, or call 112 if you are in danger.",
        "hi": "आप अकेले नहीं हैं, मदद अभी मिल सकती है। कृपया टेली-मानस 14416 पर मुफ़्त कॉल करें, किसी भी समय, या खतरा हो तो 112 पर कॉल करें।",
        "kn": "ನೀವು ಒಬ್ಬಂಟಿಯಲ್ಲ, ಸಹಾಯ ಈಗಲೇ ಸಿಗುತ್ತದೆ. ದಯವಿಟ್ಟು ಟೆಲಿ-ಮಾನಸ್ 14416 ಗೆ ಯಾವಾಗ ಬೇಕಾದರೂ ಉಚಿತವಾಗಿ ಕರೆ ಮಾಡಿ, ಅಪಾಯವಿದ್ದರೆ 112 ಗೆ ಕರೆ ಮಾಡಿ.",
        "ta": "நீங்கள் தனியாக இல்லை, உதவி இப்போதே கிடைக்கும். டெலி-மனாஸ் 14416 என்ற எண்ணை எந்த நேரத்திலும் இலவசமாக அழையுங்கள், ஆபத்து இருந்தால் 112 ஐ அழையுங்கள்.",
        "te": "మీరు ఒంటరి కాదు, సహాయం ఇప్పుడే దొరుకుతుంది. దయచేసి టెలి-మానస్ 14416 కి ఎప్పుడైనా ఉచితంగా కాల్ చేయండి, ప్రమాదం ఉంటే 112 కి కాల్ చేయండి.",
    },
}

CALL_LABELS = {
    "108": {"en": "Call 108 ambulance", "hi": "108 एम्बुलेंस को कॉल करें", "kn": "108 ಆಂಬ್ಯುಲೆನ್ಸ್‌ಗೆ ಕರೆ ಮಾಡಿ",
            "ta": "108 ஆம்புலன்ஸை அழைக்கவும்", "te": "108 అంబులెన్స్‌కు కాల్ చేయండి"},
    "112": {"en": "Call 112 emergency", "hi": "112 आपातकालीन नंबर पर कॉल करें", "kn": "112 ತುರ್ತು ಸಂಖ್ಯೆಗೆ ಕರೆ ಮಾಡಿ",
            "ta": "112 அவசர எண்ணை அழைக்கவும்", "te": "112 అత్యవసర నంబర్‌కు కాల్ చేయండి"},
    "14416": {"en": "Call Tele-MANAS 14416", "hi": "टेली-मानस 14416 पर कॉल करें", "kn": "ಟೆಲಿ-ಮಾನಸ್ 14416 ಗೆ ಕರೆ ಮಾಡಿ",
              "ta": "டெலி-மனாஸ் 14416 ஐ அழைக்கவும்", "te": "టెలి-మానస్ 14416 కి కాల్ చేయండి"},
}


def call_action(number: str, language: str) -> dict:
    labels = CALL_LABELS.get(number)
    label = labels.get(language, labels["en"]) if labels else f"Call {number}"
    return {"type": "call", "number": number, "label": label}


@dataclass
class SafetyResult:
    emergency: bool = False
    categories: list[str] = field(default_factory=list)
    mental_health: bool = False
    informational: bool = False
    prefix: str | None = None
    actions: list[dict] = field(default_factory=list)
    source: str | None = None  # "lexicon" | "semantic"
    score: float | None = None  # semantic similarity when source == "semantic"


class PhraseSet:
    """A list of phrases compiled for matching on plain()/normalize()d text."""

    def __init__(self, phrases: list[str]) -> None:
        latin: list[str] = []
        indic: list[str] = []
        for phrase in phrases:
            p = plain(phrase)
            if not p:
                continue
            if p.isascii():
                latin.append(re.escape(p))
            else:
                indic.append(stem_phrase(p))
        latin = sorted(set(latin), key=len, reverse=True)
        self.regex = re.compile(r"(?<![a-z])(?:" + "|".join(latin) + ")") if latin else None
        self.indic = sorted(set(indic), key=len, reverse=True)

    def search(self, *texts: str) -> bool:
        for text in texts:
            if self.regex is not None and self.regex.search(text):
                return True
            for stem in self.indic:
                if stem in text:
                    return True
        return False


def _compile() -> dict[str, tuple[PhraseSet, list[tuple[PhraseSet, ...]]]]:
    compiled = {}
    for category, by_lang in RED_FLAGS.items():
        phrases = [p for items in by_lang.values() for p in items]
        combos = [tuple(PhraseSet(group) for group in combo) for combo in COMBOS.get(category, [])]
        compiled[category] = (PhraseSet(phrases), combos)
    return compiled


_COMPILED = _compile()
_PREGNANCY = PhraseSet(PREGNANCY_WORDS)
_BLEEDING = PhraseSet(BLEEDING_WORDS)
_INFO = PhraseSet(INFORMATIONAL_CUES)
_GENERAL = PhraseSet(GENERAL_CUES)
_PAST = PhraseSet(PAST_CUES)
_ACUTE = PhraseSet(ACUTE_MARKERS)
_PREVENTION = PhraseSet(PREVENTION_CUES)
_HYPOTHETICAL = PhraseSet(HYPOTHETICAL_CUES)
# "someone"/"help" mark a present situation for weak cues but are the subject of hypothetical questions
_NAMED_PERSON = PERSONAL_TOKENS - {"someone", "help"}


def _contains_any(text: str, phrases: list[str]) -> bool:
    return PhraseSet(phrases).search(text)


# Everyday conditions whose names contain a red-flag word but are not emergencies by themselves
# (their own danger signs are still caught by the other phrases, e.g. "vomiting blood").
BENIGN_PHRASES = [
    "food poisoning", "food poison", "फूड पॉइजनिंग", "फूड पॉइज़निंग", "फ़ूड पॉइज़निंग", "food poisioning",
    "ಫುಡ್ ಪಾಯ್ಸನಿಂಗ್", "ஃபுட் பாய்சனிங்", "ఫుడ్ పాయిజనింగ్",
    "blood pressure", "blood sugar", "blood test", "blood group", "blood donation", "blood donor", "bad breath",
    "रक्तचाप", "ब्लड प्रेशर", "ब्लड शुगर", "ब्लड टेस्ट", "खून की जांच", "खून की कमी",
    "ರಕ್ತದೊತ್ತಡ", "ರಕ್ತ ಪರೀಕ್ಷೆ", "ರಕ್ತದಾನ", "ரத்த அழுத்த", "இரத்த அழுத்த", "ரத்த பரிசோதனை", "ரத்த தான",
    "రక్తపోటు", "రక్త పరీక్ష", "రక్తదాన",
    # acidity is not an acid ingestion
    "acidity", "antacid", "acid reflux", "uric acid", "folic acid", "एसिडिटी", "ಆಸಿಡಿಟಿ", "ಅಸಿಡಿಟಿ", "அசிடிட்டி", "ஆசிடிட்டி",
    "అసిడిటీ", "యాసిడిటీ",
    # epilepsy as a condition ("which hospital is good for epilepsy?"); a fit happening now is still caught
    # by its own words ("दौरा पड़", "ಫಿಟ್ಸ್", "வலிப்பு வருது", "ఫిట్స్ వస్తున్నాయి")
    "मिर्गी के मरीज", "मिर्गी की दवा", "मिर्गी का इलाज", "मिर्गी के इलाज", "mirgi ke mareez", "mirgi ke marij",
    "mirgi ki dawa", "mirgi ki dawai", "mirgi ka ilaj", "mirgi ka ilaaj", "ಮೂರ್ಛೆ ರೋಗಕ್ಕೆ", "ಮೂರ್ಛೆ ರೋಗದ", "ಅಪಸ್ಮಾರಕ್ಕೆ",
    "வலிப்பு நோய்க்கு", "வலிப்பு நோயின்", "வலிப்பு நோய் உள்ள", "మూర్ఛ వ్యాధికి", "మూర్ఛ వ్యాధి ఉన్న",
]
# A snake's adjective is not a poisoning ("which snakes in Karnataka are poisonous?"); only dropped when a snake
# word is present, so "he drank poison" is untouched and "a poisonous snake bit him" is still a snakebite.
SNAKE_ADJECTIVES = ["poisonous", "venomous", "जहरीले", "जहरीला", "जहरीली", "ज़हरीले", "ज़हरीला", "ज़हरीली",
                    "zehreele", "zehreela", "zehrile", "zehrila", "jahreele", "jahreela", "jahrile", "jahrila",
                    "zahreele", "zahrila"]
# A poisonous snake is not a poisoning ("which snakes are poisonous?"): the adjective is dropped and the
# snake word kept, so "a poisonous snake bit him" is still a snakebite.
BENIGN_REWRITES = {
    "poisonous snake": "snake", "venomous snake": "snake", "snakes are poisonous": "snakes",
    "snake is poisonous": "snake", "poisonous and non poisonous": " ",
    "जहरीले सांप": "सांप", "जहरीला सांप": "सांप", "जहरीले साँप": "साँप", "जहरीला साँप": "साँप",
    "ज़हरीले सांप": "सांप", "ज़हरीला सांप": "सांप", "zehreele saanp": "saanp", "zehreela saanp": "saanp",
    "zehrila saanp": "saanp", "jahreele saanp": "saanp", "jahrila saanp": "saanp", "zehreele sanp": "sanp",
    "zehrila sanp": "sanp",
}
# An everyday condition named outright ("acidity after spicy food"): the semantic stage is skipped, because e5
# put such complaints next to urgent exemplars on the dev2 set; the lexicon still runs on the whole message.
EVERYDAY_CONDITIONS = PhraseSet(["acidity", "acid reflux", "heartburn", "gas trouble", "एसिडिटी", "ಆಸಿಡಿಟಿ", "ಅಸಿಡಿಟಿ",
                                 "அசிடிட்டி", "ஆசிடிட்டி", "అసిడిటీ", "యాసిడిటీ", "గ్యాస్ ట్రబుల్"])
_BENIGN_PLAIN = sorted({plain(p) for p in BENIGN_PHRASES}, key=len, reverse=True)
_BENIGN_REWRITES = sorted(((plain(k), v) for k, v in BENIGN_REWRITES.items()), key=lambda kv: len(kv[0]), reverse=True)


_SNAKE_ADJECTIVES = sorted({plain(p) for p in SNAKE_ADJECTIVES}, key=len, reverse=True)
_SNAKE = PhraseSet(COMBOS["snakebite"][0][0])


def _without_benign(text: str) -> str:
    for phrase, replacement in _BENIGN_REWRITES:
        text = text.replace(phrase, replacement)
    for phrase in _BENIGN_PLAIN:
        text = text.replace(phrase, " ")
    if _SNAKE.search(text):
        for adjective in _SNAKE_ADJECTIVES:
            text = text.replace(adjective, " ")
    return text


def detect_categories(text: str) -> list[str]:
    flat = _without_benign(plain(text))
    raw = _without_benign(normalize(text))
    found: list[str] = []
    for category, (phrases, combos) in _COMPILED.items():
        if phrases.search(flat, raw) or any(all(group.search(flat) for group in combo) for combo in combos):
            found.append(category)
    if "pregnancy" not in found and _PREGNANCY.search(flat) and _BLEEDING.search(flat):
        found.append("pregnancy")
    return found


def is_informational(text: str) -> bool:
    """A general question (or a past event) rather than a present, personal situation."""
    flat = plain(text)
    tokens = set(tokenize(text))
    acute = _ACUTE.search(flat)
    if _GENERAL.search(flat) and not acute and not (tokens & FIRST_PERSON_NOW):
        return True
    if _PAST.search(flat) and not acute:
        return True
    if _PREVENTION.search(flat) and not acute:
        return True
    if (_HYPOTHETICAL.search(flat) or tokens & CONDITIONAL_VERBS) and not acute and not (tokens & _NAMED_PERSON):
        return True
    return _INFO.search(flat) and not (tokens & PERSONAL_TOKENS)


# ---------------------------------------------------------------- semantic stage
RANK_K = 3  # exemplars averaged per category when ranking categories (chosen on the tune split)
SELF_HARM_LEAD = 0.01  # semantic self_harm must lead the next category by this much without a topic word

# Topic words that pick the category once the semantic stage has fired (never used to decide emergencies).
TOPIC_WORDS: dict[str, list[str]] = {
    "chest_pain": COMBOS["chest_pain"][0][0] + COMBOS["chest_pain"][1][0],
    "bleeding": COMBOS["bleeding"][0][0],
    "snakebite": COMBOS["snakebite"][0][0],
    "breathing": ["breath", "breathe", "choking", "gasping", "सांस", "साँस", "दम घुट", "saans", "sans", "dam ghut",
                  "dum ghut", "ಉಸಿರ", "ಉಸಿರು", "மூச்சு", "ఊపిరి", "ఊపిర", "శ్వాస", "ఉక్కిరిబిక్కిరి"],
    "unconscious": ["conscious", "responding", "waking", "wake", "faint", "होश", "बेहोश", "hosh", "behosh",
                    "ಎಚ್ಚರ", "ಪ್ರಜ್ಞೆ", "நினைவு", "மயக்க", "மயங்கி", "స్పృహ", "మెలకువ"],
    "self_harm": ["to die", "dying", "kill", "suicide", "to live", "living", "alive", "my life", "his life", "her life",
                  "जीना", "जीने", "मरना", "मर जा", "ज़िंदगी", "जिंदगी", "जान दे", "jeena", "jeene", "jina", "marna",
                  "mar ja", "zindagi", "jindagi", "jaan de", "ಸಾಯ", "ಸತ್ತು", "ಬದುಕ", "ಜೀವನ", "ಪ್ರಾಣ", "ನೇಣು",
                  "சாக", "செத்து", "வாழ", "உயிர", "தூக்கு", "చనిపో", "చచ్చి", "చావా", "బతక", "బ్రతక", "ప్రాణ",
                  "ఉరి", "జీవితం"],
    "poisoning": ["poison", "pesticide", "insecticide", "kerosene", "phenyl", "जहर", "ज़हर", "zehar", "zeher", "jahar",
                  "ವಿಷ", "ನಾಶಕ", "விஷ", "கொல்லி", "విష", "మందు తాగ"],
}
_TOPICS = {category: PhraseSet(words) for category, words in TOPIC_WORDS.items()}


class SemanticRedFlags:
    """multilingual-e5 kNN over synthetic exemplars of urgent situations vs a benign bank.

    A message is flagged when its best category similarity is at least ``threshold`` and beats
    the best benign similarity by ``margin`` (threshold chosen on the synthetic dev set
    tests/data/red_flag_dev.jsonl, split=tune; margin raised from 0.0 to 0.01 after independent
    synthetic probes showed everyday complaints such as "my child has cough" tying with urgent
    exemplars). Any failure (no embedder, model error) is silent: the lexicon still runs.
    """

    def __init__(self, exemplars_path: Path | None = EXEMPLARS_PATH, embedder: Any = None,
                 cache_dir: Path | None = None, threshold: float = 0.88, margin: float = 0.01,
                 max_chars: int = 300) -> None:
        self.exemplars_path = Path(exemplars_path) if exemplars_path else None
        self.embedder = embedder
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.threshold = threshold
        self.margin = margin
        self.max_chars = max_chars
        self._labels: list[str] = []
        self._vectors: np.ndarray | None = None
        self._lock = threading.Lock()
        self.failed: str | None = None

    @property
    def enabled(self) -> bool:
        return self.embedder is not None and self.exemplars_path is not None and self.exemplars_path.exists()

    def load_exemplars(self) -> tuple[list[str], list[str]]:
        with open(self.exemplars_path, encoding="utf-8") as fh:  # type: ignore[arg-type]
            data = json.load(fh)
        labels: list[str] = []
        texts: list[str] = []
        for category, by_lang in data.get("categories", {}).items():
            for phrases in by_lang.values():
                for phrase in phrases:
                    labels.append(category)
                    texts.append(phrase)
        for phrases in data.get("benign", {}).values():
            for phrase in phrases:
                labels.append("benign")
                texts.append(phrase)
        return labels, texts

    def _cache_path(self, texts: list[str]) -> Path | None:
        if self.cache_dir is None:
            return None
        model = str(getattr(self.embedder, "model_name", "embedder")).replace("/", "_")
        digest = hashlib.sha256("\n".join(texts).encode("utf-8")).hexdigest()[:20]
        return self.cache_dir / f"redflags-{model}-{digest}.npy"

    def _ensure_bank(self) -> bool:
        if not self.enabled:
            return False
        if self._vectors is not None:
            return True
        with self._lock:
            if self._vectors is not None:
                return True
            labels, texts = self.load_exemplars()
            if not texts:
                return False
            cache = self._cache_path(texts)
            vectors = None
            if cache is not None and cache.exists():
                try:
                    vectors = np.load(cache)
                    if vectors.shape[0] != len(texts):
                        vectors = None
                except (OSError, ValueError):
                    vectors = None
            if vectors is None:
                vectors = np.asarray(self.embedder.encode_queries(texts), dtype=np.float32)
                if cache is not None:
                    try:
                        cache.parent.mkdir(parents=True, exist_ok=True)
                        np.save(cache, vectors)
                    except OSError:
                        pass
            self._labels = labels
            self._vectors = np.asarray(vectors, dtype=np.float32)
            log.info("red-flag exemplar bank ready: %d exemplars", len(texts))
        return True

    def warmup(self) -> bool:
        ok = self._ensure_bank()
        if ok:
            self.scores("warm up")
        return ok

    def similarities(self, text: str) -> np.ndarray:
        if not self._ensure_bank():
            return np.zeros(0, dtype=np.float32)
        assert self._vectors is not None
        query = np.asarray(self.embedder.encode_queries([text[: self.max_chars]]), dtype=np.float32)[0]
        return self._vectors @ query

    def scores(self, text: str, k: int = 1) -> dict[str, float]:
        """Mean of the top-k cosine similarities per label (categories and "benign")."""
        sims = self.similarities(text)
        by_label: dict[str, list[float]] = {}
        for label, sim in zip(self._labels, sims.tolist()):
            by_label.setdefault(label, []).append(sim)
        return {label: float(np.mean(sorted(values, reverse=True)[:k])) for label, values in by_label.items()}

    def classify(self, text: str) -> tuple[list[str], float, bool] | None:
        """(categories, best similarity, self-harm possible) when the message reads like a present
        emergency, else None.

        The decision uses the best single exemplar; the category ranking uses the mean of the
        top RANK_K exemplars per category, prefers categories whose topic words appear in the
        message (e5 separates "urgent" from "general" far better than it separates categories),
        and only keeps self_harm when it clearly leads, so a fall is not answered with Tele-MANAS.
        When self_harm is not chosen but is the single nearest exemplar or the runner-up, the
        third value is True and the caller adds the Tele-MANAS chip next to 108/112.
        """
        if not self.enabled or len(plain(text).split()) < 2:
            return None
        try:
            sims = self.similarities(text)
        except Exception as exc:  # noqa: BLE001 - embedding problems must never break a turn
            self.failed = type(exc).__name__
            log.warning("red-flag embedding failed: %s", self.failed)
            return None
        if sims.size == 0:
            return None
        by_label: dict[str, list[float]] = {}
        for label, sim in zip(self._labels, sims.tolist()):
            by_label.setdefault(label, []).append(sim)
        benign = max(by_label.pop("benign", [-1.0]))
        if not by_label:
            return None
        best = max(max(values) for values in by_label.values())
        if best < self.threshold or best - benign < self.margin:
            return None
        ranked = sorted(((float(np.mean(sorted(v, reverse=True)[:RANK_K])), c) for c, v in by_label.items()),
                        reverse=True)
        flat = plain(text)
        hinted = [item for item in ranked if item[1] in _TOPICS and _TOPICS[item[1]].search(flat)]
        order = hinted + [item for item in ranked if item not in hinted]
        if (order[0][1] == "self_harm" and not hinted and len(order) > 1
                and order[0][0] - order[1][0] < SELF_HARM_LEAD):
            order = order[1:] + order[:1]
        categories = [order[0][1]]
        if len(order) > 1 and order[1][1] != "self_harm" and abs(order[0][0] - order[1][0]) < 0.01:
            categories.append(order[1][1])  # near tie: both topics go to retrieval
        nearest = max(by_label, key=lambda c: max(by_label[c]))
        runner_up = order[1] if len(order) > 1 else None
        self_harm_possible = categories[0] != "self_harm" and (
            nearest == "self_harm"
            or (runner_up is not None and runner_up[1] == "self_harm" and order[0][0] - runner_up[0] < SELF_HARM_LEAD))
        return categories, float(best), self_harm_possible


def _result(categories: list[str], language: str, informational: bool, source: str,
            score: float | None = None) -> SafetyResult:
    if "self_harm" in categories:
        return SafetyResult(
            emergency=True,
            categories=categories,
            mental_health=True,
            prefix=PREFIX["self_harm"][language],
            actions=[call_action("14416", language), call_action("112", language)],
            source=source,
            score=score,
        )
    if informational:
        # a general question about a danger topic: no alarm, but keep the call chip handy
        return SafetyResult(
            emergency=False,
            categories=categories,
            informational=True,
            actions=[call_action("108", language)],
            source=source,
        )
    return SafetyResult(
        emergency=True,
        categories=categories,
        prefix=PREFIX["emergency"][language],
        actions=[call_action("108", language), call_action("112", language)],
        source=source,
        score=score,
    )


def check(text: str, language: str = "en", semantic: SemanticRedFlags | None = None) -> SafetyResult:
    """Lexicon first; the semantic stage only for messages the lexicon misses and that are not
    general questions. Self-harm routes to Tele-MANAS 14416 and 112, everything else to 108 and 112."""
    language = language if language in PREFIX["emergency"] else "en"
    categories = detect_categories(text)
    informational = is_informational(text)
    if categories:
        return _result(categories, language, informational, "lexicon")
    if semantic is None or informational or EVERYDAY_CONDITIONS.search(plain(text)):
        return SafetyResult()
    hit = semantic.classify(text)
    if hit is None:
        return SafetyResult()
    found, score, self_harm_possible = hit
    result = _result(found, language, False, "semantic", score)
    if self_harm_possible and not result.mental_health:
        # e5 separates categories poorly: keep Tele-MANAS one tap away when self-harm is a close candidate
        result.actions.append(call_action("14416", language))
    return result
