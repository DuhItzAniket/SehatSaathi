export const normalizeVoice=(text:string)=>text.normalize('NFC').toLocaleLowerCase().trim().replace(/[.,!?।。]+$/u,'').replace(/\s+/g,' ')
const intents={
 stop:['stop','stop listening','end conversation','cancel','bas','band karo','बंद करो','रुको','बस','ನಿಲ್ಲಿಸು','ನಿಲ್ಲಿಸಿ'],
 repeat:['repeat','repeat that','say again','dobara','दोबारा','फिर से','ಮತ್ತೆ ಹೇಳಿ'],
 yes:['yes','yes please','haan','ha','हाँ','हां','ಹೌದು'],
 no:['no','no thanks','nahi','nahin','नहीं','नही','ಇಲ್ಲ'],
 hospital:['hospital','hospitals','find a hospital','find hospital','hospital search','hospital dhoondo','aspatal','अस्पताल','अस्पताल खोजो','अस्पताल खोजें','ಆಸ್ಪತ್ರೆ','ಆಸ್ಪತ್ರೆ ಹುಡುಕಿ'],
 fever:['fever information','fever','adult fever information','bukhar ki jaankari','bukhar','बुखार की जानकारी'],
 cough:['cough information','cough','adult cough information','khansi ki jaankari','khansi','खांसी की जानकारी'],
 near:['near me','nearby','mere paas','मेरे पास','आसपास','ನನ್ನ ಹತ್ತಿರ','ಹತ್ತಿರ'],
 scheme:['childbirth support','government schemes','scheme check','jsy','सरकारी योजना','सरकारी योजनाएं','ಹೆರಿಗೆ ನೆರವು'],
} as const
export function voiceIntent(text:string):keyof typeof intents|undefined {
 const normalized=normalizeVoice(text)
 return (Object.keys(intents) as (keyof typeof intents)[]).find(key=>intents[key].some(value=>normalizeVoice(value)===normalized))
}
// This only proposes a place. A separate explicit yes is mandatory before Maps.
export function possiblePlace(text:string):string|null {
 const value=text.trim().replace(/[.,!?।。]+$/u,'')
 if(!value||value.length>80||value.split(/\s+/).length>6||/[\d@:/\\]/u.test(value))return null
 if(/\b(i|my|have|fever|pain|doctor|hospital|hospitals|find|search|medicine|diagnose|name|address|phone|no|yes|not)\b/iu.test(value)||/बुखार|दर्द|दवा|मेरा नाम|ಜ್ವರ|ನೋವು|ಔಷಧ|ನನ್ನ ಹೆಸರು/u.test(value))return null
 return /^[\p{L}\p{M}\s.'’()-]+$/u.test(value)?value:null
}
export type VoiceOption={label:string;aliases?:readonly string[];select:()=>void}
export type VoiceStep={key:string;prompt:string;options:VoiceOption[]}
const numbers=[['1','one','first','एक','ಒಂದು'],['2','two','second','दो','ಎರಡು'],['3','three','third','तीन','ಮೂರು'],['4','four','चार','ನಾಲ್ಕು'],['5','five','पांच','ಐದು'],['6','six','छह','ಆರು'],['7','seven','सात','ಏಳು'],['8','eight','आठ','ಎಂಟು'],['9','nine','नौ','ಒಂಬತ್ತು'],['10','ten','दस','ಹತ್ತು']]
export function matchVoiceOption(text:string,options:VoiceOption[]):VoiceOption|undefined {
 const value=normalizeVoice(text).replace(/^(option|number) /,'')
 const matches=options.filter((option,index)=>[option.label,...option.aliases??[],...numbers[index]??[]].some(alias=>normalizeVoice(alias)===value))
 return matches.length===1?matches[0]:undefined
}
