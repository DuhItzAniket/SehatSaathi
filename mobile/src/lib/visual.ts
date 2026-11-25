// Picture-first helpers: the home tiles (picture -> spoken question) and the
// knowledge-base id -> advice pictogram table shown under answers.
import { translate, type Lang, type MessageKey } from '../i18n'
import type { PictoId } from '../components/Pictograms'
import type { Source } from './types'

export interface Tile {
  id: PictoId
  /** 1-2 word label under the picture (also spoken on long-press). */
  label: MessageKey
  /** Natural question sent when the tile is tapped. */
  question: MessageKey
  /**
   * Knowledge-base entry whose advice pictures are shown first under the
   * answer, so the pictures match the topic the person tapped even when the
   * search also used other entries. Only set where one entry clearly matches.
   */
  topic?: string
}

/** "What is troubling you?" tiles, in display order. */
export const TILES: Tile[] = [
  { id: 'fever', label: 'tileFever', question: 'qFever', topic: 'fever' },
  { id: 'cough', label: 'tileCough', question: 'qCough', topic: 'common-cold-cough-flu' },
  { id: 'stomach', label: 'tileStomach', question: 'qStomach', topic: 'diarrhoea-ors-zinc' },
  { id: 'pain', label: 'tilePain', question: 'qPain' },
  { id: 'pregnancy', label: 'tilePregnancy', question: 'qPregnancy', topic: 'pregnancy-care' },
  { id: 'child', label: 'tileChild', question: 'qChild' },
  { id: 'skin', label: 'tileSkin', question: 'qSkin' },
  { id: 'bite', label: 'tileBite', question: 'qBite' },
  { id: 'mind', label: 'tileMind', question: 'qMind', topic: 'mental-health-tele-manas' },
  { id: 'schemes', label: 'tileSchemes', question: 'qSchemes' },
]

export function tileQuestion(id: PictoId, lang: Lang): string | null {
  const tile = TILES.find((t) => t.id === id)
  return tile ? translate(lang, tile.question) : null
}

/** Advice pictograms that can appear under an answer. */
export type AdvicePicto = Extract<
  PictoId,
  'fluids' | 'rest' | 'doctor' | 'hospital' | 'ambulance' | 'vaccine' | 'medicine' | 'card' | 'mosquito' | 'wash' | 'food' | 'helpline'
>

export const ADVICE_LABEL: Record<AdvicePicto, MessageKey> = {
  fluids: 'pictoFluids',
  rest: 'pictoRest',
  doctor: 'pictoDoctor',
  hospital: 'pictoHospital',
  ambulance: 'pictoAmbulance',
  vaccine: 'pictoVaccine',
  medicine: 'pictoMedicine',
  card: 'pictoCard',
  mosquito: 'pictoMosquito',
  wash: 'pictoWash',
  food: 'pictoFood',
  helpline: 'pictoHelpline',
}

/**
 * Knowledge-base entry id -> 1-3 advice pictograms (data/kb/health and
 * data/kb/schemes). These only illustrate the general advice of the entry;
 * the answer text and the sources stay the reference.
 */
export const KB_PICTOS: Record<string, AdvicePicto[]> = {
  // Health
  'anaemia-women-children': ['food', 'medicine', 'doctor'],
  'burns-first-aid': ['wash', 'hospital'],
  'cataract-eye-care': ['doctor', 'hospital'],
  chikungunya: ['mosquito', 'fluids', 'rest'],
  'child-immunisation-uip': ['vaccine', 'doctor'],
  'child-malnutrition': ['food', 'doctor'],
  'child-pneumonia-danger-signs': ['hospital', 'doctor'],
  'common-cold-cough-flu': ['rest', 'fluids', 'wash'],
  'cuts-and-heavy-bleeding': ['wash', 'hospital', 'ambulance'],
  dehydration: ['fluids', 'rest', 'doctor'],
  dengue: ['fluids', 'mosquito', 'doctor'],
  diabetes: ['food', 'medicine', 'doctor'],
  'diarrhoea-ors-zinc': ['fluids', 'wash', 'doctor'],
  'dog-bite-rabies': ['wash', 'vaccine', 'hospital'],
  'emergency-numbers-india': ['ambulance', 'helpline'],
  'family-planning': ['doctor'],
  fever: ['fluids', 'rest', 'doctor'],
  'fractures-sprains-first-aid': ['rest', 'hospital'],
  'heart-attack-stroke-signs': ['ambulance', 'hospital'],
  'heat-stroke': ['fluids', 'rest', 'hospital'],
  'high-blood-pressure': ['food', 'medicine', 'doctor'],
  'jaundice-hepatitis-a-e': ['wash', 'rest', 'doctor'],
  malaria: ['mosquito', 'doctor', 'medicine'],
  'menstrual-hygiene': ['wash', 'doctor'],
  'mental-health-tele-manas': ['helpline', 'doctor'],
  'newborn-care-breastfeeding': ['food', 'vaccine', 'doctor'],
  'pesticide-poison-swallowing': ['ambulance', 'hospital'],
  'pregnancy-care': ['doctor', 'food', 'hospital'],
  'scorpion-sting': ['hospital', 'ambulance'],
  'snakebite-first-aid': ['ambulance', 'hospital'],
  tuberculosis: ['doctor', 'medicine', 'food'],
  typhoid: ['wash', 'doctor', 'medicine'],
  'worm-infections-deworming': ['medicine', 'wash'],
  // Schemes
  'abha-health-id': ['card'],
  'andhra-pradesh-ntr-vaidya-seva': ['card', 'hospital'],
  'ayushman-bharat-pm-jay': ['card', 'hospital'],
  'bihar-mukhyamantri-chikitsa-sahayata-kosh': ['card', 'hospital'],
  'delhi-state-health-schemes': ['card', 'hospital'],
  'esanjeevani-telemedicine': ['doctor', 'helpline'],
  'jan-aushadhi-kendra': ['medicine', 'card'],
  'janani-shishu-suraksha-karyakram': ['card', 'hospital'],
  'janani-suraksha-yojana': ['card', 'hospital'],
  'karnataka-ab-arogya-karnataka': ['card', 'hospital'],
  'madhya-pradesh-ayushman-niramayam': ['card', 'hospital'],
  'mission-indradhanush-u-win': ['vaccine', 'card'],
  'nikshay-poshan-yojana': ['card', 'food'],
  'pm-matru-vandana-yojana': ['card', 'food'],
  'pm-national-dialysis-programme': ['card', 'hospital'],
  'pm-surakshit-matritva-abhiyan': ['card', 'doctor'],
  'rajasthan-maa-yojana': ['card', 'hospital'],
  'rashtriya-bal-swasthya-karyakram': ['card', 'doctor'],
  'tamil-nadu-cmchis': ['card', 'hospital'],
  'tamil-nadu-innuyir-kaappom-nammai-kaakkum-48': ['card', 'hospital', 'ambulance'],
  'tamil-nadu-makkalai-thedi-maruthuvam': ['card', 'doctor'],
  'tamil-nadu-muthulakshmi-reddy-maternity-benefit': ['card', 'hospital'],
  'telangana-aarogyasri': ['card', 'hospital'],
  'tele-manas': ['helpline'],
  'uttar-pradesh-jan-arogya-abhiyan': ['card', 'hospital'],
}

export const MAX_PICTOS = 4

export interface AdviceChip {
  id: AdvicePicto
  label: MessageKey
  /** Shown in red (urgent). */
  urgent: boolean
}

/**
 * Advice pictograms for an answer: merged from its sources (in order), with
 * the emergency ones first and urgent when the answer was flagged as an
 * emergency. The ambulance is left out of emergencies because the red banner
 * already shows it with a Call 108 button. Unknown ids add nothing.
 * `topic` (the knowledge-base entry of the tapped picture or page) comes first.
 */
export function pictosFor(sources: Pick<Source, 'id'>[], emergency: boolean, topic?: string): AdviceChip[] {
  const seen = new Set<AdvicePicto>()
  const order: AdvicePicto[] = []
  for (const s of topic ? [{ id: topic }, ...sources] : sources) {
    for (const p of KB_PICTOS[s?.id] ?? []) {
      if (!seen.has(p)) {
        seen.add(p)
        order.push(p)
      }
    }
  }
  if (emergency) {
    const rest = order.filter((p) => p !== 'ambulance' && p !== 'hospital')
    return [{ id: 'hospital' as const, label: 'pictoHospitalNow' as MessageKey, urgent: true }, ...rest.map((id) => chip(id, false))].slice(0, MAX_PICTOS)
  }
  return order.slice(0, MAX_PICTOS).map((id) => chip(id, id === 'ambulance'))
}

function chip(id: AdvicePicto, urgent: boolean): AdviceChip {
  return { id, label: ADVICE_LABEL[id], urgent }
}

/** Text read by the big Listen button on a knowledge-base page. */
export function kbListenText(
  entry: { title: string; summary?: string; red_flags?: string[]; sections?: { heading?: string; text: string }[] },
  limit = 1500,
): string {
  const parts: string[] = [entry.title]
  if (entry.summary) parts.push(entry.summary)
  if (entry.red_flags?.length) parts.push(entry.red_flags.join('. '))
  let lastHeading = ''
  for (const s of entry.sections ?? []) {
    if (!s || typeof s.text !== 'string') continue
    if (s.heading && s.heading !== lastHeading) {
      parts.push(s.heading)
      lastHeading = s.heading
    }
    parts.push(s.text)
  }
  let out = ''
  for (const p of parts) {
    const piece = p.trim().replace(/[.।!?]*$/u, (m) => m || '.')
    if (!piece) continue
    const next = out ? `${out} ${piece}` : piece
    if (next.length > limit) break
    out = next
  }
  return out || entry.title.slice(0, limit)
}

/** Topic picture for a knowledge-base card (health guides and schemes lists). */
const KB_TOPIC: Record<string, PictoId> = {
  'anaemia-women-children': 'food',
  'burns-first-aid': 'pain',
  'cataract-eye-care': 'doctor',
  chikungunya: 'mosquito',
  'child-immunisation-uip': 'vaccine',
  'child-malnutrition': 'child',
  'child-pneumonia-danger-signs': 'child',
  'common-cold-cough-flu': 'cough',
  'cuts-and-heavy-bleeding': 'pain',
  dehydration: 'fluids',
  dengue: 'mosquito',
  diabetes: 'food',
  'diarrhoea-ors-zinc': 'stomach',
  'dog-bite-rabies': 'bite',
  'emergency-numbers-india': 'ambulance',
  'family-planning': 'doctor',
  fever: 'fever',
  'fractures-sprains-first-aid': 'pain',
  'heart-attack-stroke-signs': 'ambulance',
  'heat-stroke': 'fever',
  'high-blood-pressure': 'doctor',
  'jaundice-hepatitis-a-e': 'wash',
  malaria: 'mosquito',
  'menstrual-hygiene': 'wash',
  'mental-health-tele-manas': 'mind',
  'newborn-care-breastfeeding': 'child',
  'pesticide-poison-swallowing': 'ambulance',
  'pregnancy-care': 'pregnancy',
  'scorpion-sting': 'bite',
  'snakebite-first-aid': 'bite',
  tuberculosis: 'cough',
  typhoid: 'fever',
  'worm-infections-deworming': 'medicine',
  'esanjeevani-telemedicine': 'helpline',
  'jan-aushadhi-kendra': 'medicine',
  'janani-shishu-suraksha-karyakram': 'pregnancy',
  'janani-suraksha-yojana': 'pregnancy',
  'mission-indradhanush-u-win': 'vaccine',
  'pm-matru-vandana-yojana': 'pregnancy',
  'pm-national-dialysis-programme': 'hospital',
  'pm-surakshit-matritva-abhiyan': 'pregnancy',
  'rashtriya-bal-swasthya-karyakram': 'child',
  'tamil-nadu-innuyir-kaappom-nammai-kaakkum-48': 'ambulance',
  'tamil-nadu-makkalai-thedi-maruthuvam': 'doctor',
  'tamil-nadu-muthulakshmi-reddy-maternity-benefit': 'pregnancy',
  'tele-manas': 'mind',
}

export function topicPicto(id: string, kind: 'scheme' | 'health'): PictoId {
  return KB_TOPIC[id] ?? (kind === 'scheme' ? 'card' : 'doctor')
}
