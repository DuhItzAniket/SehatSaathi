import type { Language } from './i18n'
import hindi from '../../data/locales/resources/hi.json'

export const careCopy = {
  hi: hindi.care_ui,
  en: {
    send: 'Send and get answer', hospitals: 'Open hospital search', place: 'Town or village (optional)',
    mapNote: 'Opens Google Maps in a new tab. Only this search place is included, never your question or recording. Check the area and call the facility before travelling.',
    fever: 'Fever: general adult information', cough: 'Cough: general adult information',
    directory: 'Browse health information (NHS, English)',
    preview: 'Ask for hospitals near you or explore general adult fever and cough information in English or Hinglish. This demo cannot diagnose, prescribe or assess urgency.',
    hospitalQuestion: 'Hospitals near me', feverQuestion: 'General information about fever in adults', coughQuestion: 'General information about cough in adults',
  },
  'hi-en': {
    send: 'Bhejein aur jawab paayein', hospitals: 'Hospital search kholein', place: 'Shehar ya gaon (chahein to)',
    mapNote: 'Google Maps naye tab mein khulega. Sirf yahan likhi jagah search mein jaayegi, aapka sawaal ya recording nahi. Jagah check karein aur jaane se pehle hospital ko phone karein.',
    fever: 'Bukhar: badon ki aam jaankari', cough: 'Khansi: badon ki aam jaankari',
    directory: 'Sehat ki jaankari padhein (NHS, English)',
    preview: 'Paas ke hospital dhoondhein, ya English aur Hinglish mein badon ke bukhar aur khansi ki aam jaankari padhein. Yeh demo bimari, dawa ya urgency tay nahi kar sakta.',
    hospitalQuestion: 'Mere paas hospital', feverQuestion: 'Badon ke bukhar ki aam jaankari', coughQuestion: 'Badon ki khansi ki aam jaankari',
  },
  kn: {
    send: 'ಕಳುಹಿಸಿ ಉತ್ತರ ಪಡೆಯಿರಿ', hospitals: 'ಆಸ್ಪತ್ರೆ ಹುಡುಕಾಟ ತೆರೆಯಿರಿ', place: 'ಊರಿನ ಹೆಸರು (ಐಚ್ಛಿಕ)',
    mapNote: 'Google Maps ಹೊಸ ಟ್ಯಾಬ್‌ನಲ್ಲಿ ತೆರೆಯುತ್ತದೆ. ಇಲ್ಲಿ ಬರೆದ ಸ್ಥಳ ಮಾತ್ರ ಹುಡುಕಾಟಕ್ಕೆ ಹೋಗುತ್ತದೆ; ನಿಮ್ಮ ಪ್ರಶ್ನೆ ಅಥವಾ ಧ್ವನಿ ಅಲ್ಲ. ಸ್ಥಳವನ್ನು ಪರಿಶೀಲಿಸಿ ಮತ್ತು ಹೋಗುವ ಮೊದಲು ಆಸ್ಪತ್ರೆಗೆ ಕರೆ ಮಾಡಿ.',
    fever: 'ವಯಸ್ಕರ ಜ್ವರದ ಸಾಮಾನ್ಯ ಮಾಹಿತಿ', cough: 'ವಯಸ್ಕರ ಕೆಮ್ಮಿನ ಸಾಮಾನ್ಯ ಮಾಹಿತಿ',
    directory: 'ಆರೋಗ್ಯ ಮಾಹಿತಿ ಓದಿ (NHS, English)',
    preview: 'ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆ ಹುಡುಕಬಹುದು. ವಯಸ್ಕರ ಜ್ವರ ಮತ್ತು ಕೆಮ್ಮಿನ ಸಾಮಾನ್ಯ ಮಾಹಿತಿ English ಮತ್ತು Hinglish ನಲ್ಲಿ ಇದೆ. ಈ ಆ್ಯಪ್ ರೋಗ, ಔಷಧಿ ಅಥವಾ ತುರ್ತನ್ನು ನಿರ್ಧರಿಸುವುದಿಲ್ಲ.',
    hospitalQuestion: 'ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆ', feverQuestion: 'General information about fever in adults', coughQuestion: 'General information about cough in adults',
  },
} satisfies Record<Language, Record<string, string>>

export function hospitalSearchUrl(place: string): string {
  const town = place.trim().slice(0, 120)
  const params = new URLSearchParams({ api: '1', query: town ? `hospitals in ${town}` : 'hospitals near me' })
  return `https://www.google.com/maps/search/?${params}`
}
