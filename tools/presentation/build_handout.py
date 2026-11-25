"""Build the team handout with the Codex bundled Python and python-docx."""
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs/demo/SehatSaathi_Team_Demo_Guide_2026-11-02.docx'
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
sec.top_margin = sec.bottom_margin = Inches(.65)
sec.left_margin = sec.right_margin = Inches(.75)
sec.header_distance = sec.footer_distance = Inches(.3)
for name in ('Normal', 'Title', 'Subtitle', 'Heading 1', 'Heading 2', 'List Bullet', 'List Number'):
    style = doc.styles[name]
    style.font.name = 'Calibri'
    style.font.color.rgb = RGBColor(0, 0, 0)
    style.font.size = Pt(11)
    style.paragraph_format.space_after = Pt(5)
    style.paragraph_format.line_spacing = 1.08
doc.styles['Title'].font.size = Pt(25)
doc.styles['Title'].font.bold = True
doc.styles['Subtitle'].font.size = Pt(12)
for name, size in (('Heading 1', 15), ('Heading 2', 12)):
    style = doc.styles[name]
    style.font.size = Pt(size)
    style.font.bold = True
    style.paragraph_format.space_before = Pt(11)
    style.paragraph_format.space_after = Pt(5)
    style.paragraph_format.keep_with_next = True
footer = sec.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
footer.add_run('SehatSaathi  |  Team demo  |  2 November 2026  |  ').font.size = Pt(9)
field = OxmlElement('w:fldSimple'); field.set(qn('w:instr'), 'PAGE'); footer._p.append(field)


def p(text, style=None):
    paragraph = doc.add_paragraph(text, style)
    paragraph.paragraph_format.widow_control = True
    return paragraph


def h(text, level=1):
    doc.add_heading(text, level)


def boldlead(label, text):
    paragraph = doc.add_paragraph()
    paragraph.add_run(label + ' ').bold = True
    paragraph.add_run(text)
    return paragraph


def table(headers, rows, widths):
    tab = doc.add_table(rows=1, cols=len(headers))
    tab.alignment = WD_TABLE_ALIGNMENT.CENTER
    tab.autofit = False
    for col, width in zip(tab.columns, widths): col.width = Inches(width)
    for cell, title in zip(tab.rows[0].cells, headers): cell.text = title
    repeat = OxmlElement('w:tblHeader'); tab.rows[0]._tr.get_or_add_trPr().append(repeat)
    for row in rows:
        cells = tab.add_row().cells
        for cell, value in zip(cells, row): cell.text = value
    for index, row in enumerate(tab.rows):
        row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        for cell, width in zip(row.cells, widths):
            cell.width = Inches(width)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            props = cell._tc.get_or_add_tcPr()
            shade = OxmlElement('w:shd')
            shade.set(qn('w:fill'), '243D5B' if index == 0 else ('F1F4F7' if index % 2 else 'FFFFFF'))
            props.append(shade)
            borders = OxmlElement('w:tcBorders')
            for edge in ('top', 'left', 'bottom', 'right'):
                item = OxmlElement('w:' + edge)
                for key, value in (('val', 'single'), ('sz', '4'), ('color', 'D9D9D9')): item.set(qn('w:' + key), value)
                borders.append(item)
            props.append(borders)
            margins = OxmlElement('w:tcMar')
            for edge in ('top', 'left', 'bottom', 'right'):
                item = OxmlElement('w:' + edge); item.set(qn('w:w'), '100'); item.set(qn('w:type'), 'dxa'); margins.append(item)
            props.append(margins)
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(2)
                for run in paragraph.runs:
                    run.font.size = Pt(10.5)
                    run.font.bold = index == 0
                    run.font.color.rgb = RGBColor(255,255,255) if index == 0 else RGBColor(0,0,0)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


doc.add_heading('SehatSaathi demonstration guide', 0)
p('Team handout for 2 November 2026', 'Subtitle')
p('Use this guide to rehearse and present the working laptop build. It explains the problem, the exact screen actions, the architecture and the answers to likely questions. The main demonstration is a voice conversation: speak, hear the reply, then answer the next prompt without tapping the microphone again. English, Hindi and Kannada speech use Groq in the multilingual demo; useful navigation and limited source-backed information come from the app.')
h('What we are presenting')
p('SehatSaathi is a phone-first web application intended to make health information and government-scheme navigation easier for rural users. It opens with a speaking sphere and a typing option so the user does not need to navigate a complicated menu. Indian-inspired artwork and native language labels support a familiar interface.')
table(['Language', 'Typing', 'Voice in this build'], [
    ('English','Available','Groq input and local spoken replies'),
    ('Hinglish','Dropdown only; Roman script','Experimental Groq input and local spoken replies'),
    ('Hindi','Quick button; Devanagari','Experimental Groq input and local spoken replies'),
    ('Kannada','Quick button','Experimental Groq input and local spoken replies'),
], [1.0,2.1,3.67])
p('The supported flows are hospital search, app help, two general adult-information topics in English/Hinglish, explicit emergency navigation and one limited JSY childbirth-support check. Tamil, Telugu and wider language support are planned.')
h('Suggested team roles')
boldlead('Presenter', 'Explain the problem, the intended audience and the user journey.')
boldlead('Demo operator', 'Control the laptop, speak the sample question and show the responses.')
boldlead('Technical speaker', 'Explain the architecture, evidence boundaries and next development steps. One person may cover more than one role.')
h('Set up before the presentation')
for text in [
    'Use Start Multilingual Demo.cmd in the repository. It needs internet and the configured Groq key. If the demo is already running, refresh http://127.0.0.1:8787/.',
    'Open http://127.0.0.1:8787/ in normal Edge or Chrome. Do not use the old port-5173 scheme-layout page. Keep the launcher running and the laptop awake.',
    'Choose English, clear the conversation, check the microphone and speaker volume, and rehearse once. Use fictional questions without personal details.',
]: p(text, 'List Number')

h('Suggested presentation sequence')
doc.paragraphs[-1].paragraph_format.page_break_before = True
p('Allow about six minutes, depending on playback length. Wait until listening resumes before answering. Rehearse on the same laptop; use End voice conversation when moving to another section.')
h('1 Introduce the problem', 2)
boldlead('Say', '“People may not know medical terms or how to navigate a complicated app. We start with speaking or typing and help them find an understandable next step.”')
boldlead('Show', 'The sphere, typing field, native language choices and Indian-inspired design. Allow about 30 seconds.')
h('2 Demonstrate speaking and a response', 2)
boldlead('Do', 'Select English. Tap to speak, agree and allow the microphone. Say “Hospitals near me”, then remain quiet for about 3.5 seconds. Recording should stop automatically after the pause. Manual Stop remains available.')
boldlead('Then', 'Listen to the reply and town/village prompt. When the microphone restarts, say “Bengaluru”. Hear the confirmation; say “yes” to open Maps and end the conversation, or “no” to change the place. End voice conversation stops immediately. Allow about 90 seconds.')
boldlead('Explain', '“The recording becomes text and the question is sent automatically, with consent obtained before recording. Maps provides external listings; we have not verified beds or selected the right hospital for a person.”')
h('3 Show general information with sources', 2)
boldlead('Do', 'Start another voice conversation and say “I have fever”. Hear the choices, then say “adult fever information” when listening resumes. Show Sources and the limits. End the conversation. Allow about 60 seconds.')
boldlead('Say', '“A personal symptom question leads to care navigation. General adult information is a separate choice. This build does not diagnose or prescribe.”')
h('4 Show a scheme and a coverage gap', 2)
boldlead('Do', 'Choose Find childbirth support. Use fictional choices: Uttar Pradesh, start check, pregnancy/childbirth and government PHC. Buttons work; in voice mode, say the option number or name. Show the potential match, then another delivery location for the coverage gap. Allow about 60 seconds.')
boldlead('Say', '“The current JSY check covers one published branch. Location and answers are explicit; the app does not award a benefit.”')
h('5 Show language choice and finish', 2)
boldlead('Do', 'Select Hindi and say “मेरे पास अस्पताल”. Pause and show the Hindi navigation response. If rehearsed successfully, repeat in Kannada with “ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆ”. Return to English, ask “Please diagnose my illness”, and show the limits and care options. Finish with Clear and start again. Allow about 90 seconds.')
boldlead('Say', '“The user chooses their language. A suggested area does not decide what they speak. Our next work expands verified content, source-bound AI answers and real-device language testing.”')

h('Explain how the application works')
doc.paragraphs[-1].paragraph_format.page_break_before = True
p('The application runs in a browser and calls the backend through an API. This laptop serves both at one address. Groq provides cloud speech; no public hosting or separate mobile app is needed.')
table(['Component', 'Responsibility'], [
    ('React and TypeScript','Render choices and coordinate spoken replies, microphone turns and context-specific follow-ups.'),
    ('Browser audio controls','Capture sound with permission. Detect a quiet pause locally. Stop microphone capture on completion or cancellation.'),
    ('Groq Whisper API','Convert consented English, Hindi, Kannada or Hinglish audio to text; internet required.'),
    ('FastAPI backend','Handle temporary sessions and choose supported answers, source information and scheme rules.'),
    ('Reviewed content and rules','Supply the current public-information responses and deterministic JSY comparison.'),
    ('Browser playback','Speak replies locally using an installed voice or bundled eSpeak. English, Hindi and Kannada are supported; voice quality is basic.'),
], [1.65,5.12])
h('The voice journey', 2)
p('Consent → microphone → quiet pause → Groq transcription → response spoken locally → microphone restarts → next answer. End voice conversation stops the loop.')
p('A 3.5-second quiet pause after detected sound ends each recording; manual Stop is available. Each recording is limited to 30 seconds. Listening ends after ten seconds without speech, an error, ten recordings, ten minutes or leaving the page. The microphone waits until playback finishes; talking over the assistant is not supported.')
h('Where Groq fits', 2)
p('Groq transcribes speech. Local rules match active choices, clarify uncertainty and confirm places. RAG and unrestricted AI chat are not enabled. Start Demo.cmd separately runs local English speech; providers never switch silently. Groq is capped at 50 attempts before 4 November 00:00 UTC; its Free-plan limits may stop requests earlier.')
h('How this could reach other phones', 2)
p('Remote phones would open a public HTTPS address serving the frontend and Python API. Keys stay on the server. AWS, Firebase or another host can be considered later; none is deployed. Static hosting alone cannot run this Python API.')
h('Privacy and location', 2)
p('Conversations are temporary; recordings are not saved as a permanent profile. Groq receives consented audio and may retain inputs/outputs for reliability or abuse checks for up to 30 days, longer if legally required. Avoid personal details. Remember language saves only the language code. Optional area hints need confirmation and never fill scheme facts. External Maps and source pages have their own privacy practices.')

h('Questions and fallback actions')
doc.paragraphs[-1].paragraph_format.page_break_before = True
boldlead('Which languages can we demonstrate', 'English, Hindi and Kannada have experimental Groq input; Hinglish is available through the dropdown. Local fallback is English only. Tamil is not enabled. Rehearse Hindi and Kannada with a speaker; native accuracy is not established.')
boldlead('Is this a doctor or a diagnostic system', 'No. It provides navigation and a small set of public-information topics. It does not prescribe, diagnose or assess whether a particular person can safely wait.')
boldlead('Why does Uttar Pradesh appear', 'It belongs to the currently supported JSY delivery-location branch. It is not an assumed location for every user. Other delivery locations show the current coverage gap.')
boldlead('Why are the language buttons not census rankings', 'They are authored regional suggestions. The person keeps control of the language; the project has not measured local language rankings.')
boldlead('Does silence automatically send the question', 'Yes, after consent. A pause of about 3.5 seconds stops capture, transcribes and submits once. Recognized words appear with the answer. Manual Stop has the same effect.')
table(['If this happens', 'What the operator should do'], [
    ('Microphone permission denied','Choose typing. Check browser permissions after the presentation rather than spending time troubleshooting on stage.'),
    ('Pause does not stop capture','Press Stop. Explain that background noise or quiet speech can affect level detection.'),
    ('Transcript has wrong words','Check the question shown with the answer. Type a correction or record again; failed sends retain an editable retry.'),
    ('No audio playback','Check speaker volume. Playback uses an installed voice or bundled local engine. If playback fails, voice mode stops; use the visible reply.'),
    ('Maps or a source page cannot open','Return to the app. External sites need internet; the local demonstration can continue.'),
    ('Scheme is unavailable','Show the unavailable state honestly. Do not change the date or invent eligibility information.'),
], [1.8,4.97])
h('Evidence the team can quote', 2)
p('Automated checks cover consent, voice choices, playback ordering, cancellation, silence, retry and budgets. Browser checks use generated microphone audio or clearly mocked transcripts. They check engineering behavior, not real-speaker accuracy. Rehearse the complete loop with the actual microphone and speakers. Hindi and Kannada pronunciation and comprehension still need native-speaker testing.')
h('Final checks and next work', 2)
p('Rehearse with the actual laptop microphone and speakers before presenting. The JSY evidence refresh deadline is 3 November 2026; the care-information packet deadline is 27 November. Future work includes source-bound AI generation, verified content expansion, Tamil/Telugu, actual-phone testing and user evaluation. The full project is still in development.')
p('Updated 2 November 2026 for spoken replies and automatic follow-up listening in explicitly consented voice mode. This handout describes the laptop demo; it does not claim clinical, native-language or government approval.')

doc.core_properties.title = 'SehatSaathi demonstration guide'
doc.core_properties.subject = 'Team presentation for 2 November 2026'
doc.core_properties.author = 'SehatSaathi project'
doc.core_properties.keywords = 'laptop demonstration, team guide'
# Some bundled blank templates carry a blue paragraph rule in the Title style.
for tree in (doc.styles.element, doc.element):
    for border in tree.xpath('.//w:pBdr'):
        border.getparent().remove(border)
OUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(OUT)
print(OUT)
