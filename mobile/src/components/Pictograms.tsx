// Original pictograms drawn for SehatSaathi (simple shapes, high contrast,
// nothing copied from other artwork or official emblems). They let people who
// cannot read well recognise a topic or an advice at a glance.
import type { ReactNode } from 'react'

export const PICTO_IDS = [
  // Home tiles ("What is troubling you?")
  'fever',
  'cough',
  'stomach',
  'pain',
  'pregnancy',
  'child',
  'skin',
  'bite',
  'mind',
  'schemes',
  // Advice pictograms under answers
  'fluids',
  'rest',
  'doctor',
  'hospital',
  'ambulance',
  'vaccine',
  'medicine',
  'card',
  'mosquito',
  'wash',
  'food',
  'helpline',
] as const
export type PictoId = (typeof PICTO_IDS)[number]

const INK = '#2b2130'
const SKIN = '#c98a5e'
const SKIN_DARK = '#9c6440'
const HAIR = '#2b2130'
const RED = '#c62a22'
const WHITE = '#fffaf1'
const INDIGO = '#2b3a67'
const TERRA = '#a8432a'
const MAROON = '#7d1f2e'
const TURMERIC = '#e6b031'
const SAFFRON = '#e8892b'
const GREEN = '#2c6a45'
const PEACOCK = '#0e6b74'
const WATER = '#3a8fd6'

const s = { stroke: INK, strokeWidth: 2.6, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const }

/** Background tint behind each pictogram (soft, so the drawing stands out). */
export const PICTO_BG: Record<PictoId, string> = {
  fever: '#fde3d5',
  cough: '#e2eef8',
  stomach: '#fbe9c9',
  pain: '#fde0dd',
  pregnancy: '#f9e0e6',
  child: '#fdf0c8',
  skin: '#f6e4d6',
  bite: '#e3f1e5',
  mind: '#e5e6f5',
  schemes: '#fbe9c9',
  fluids: '#dfeefa',
  rest: '#e5e6f5',
  doctor: '#e4f1f1',
  hospital: '#e8eef8',
  ambulance: '#fde0dd',
  vaccine: '#e3f1e5',
  medicine: '#fdf0c8',
  card: '#fbe9c9',
  mosquito: '#eef2df',
  wash: '#dfeefa',
  food: '#fdf0c8',
  helpline: '#e4f1f1',
}

function Face({ cx, cy, r, mood = 'neutral' }: { cx: number; cy: number; r: number; mood?: 'neutral' | 'sad' | 'happy' | 'sick' }) {
  const ex = r * 0.38
  const ey = r * 0.12
  const mouthY = cy + r * 0.45
  return (
    <g>
      <circle cx={cx} cy={cy} r={r} fill={SKIN} {...s} />
      {mood === 'sick' ? (
        <>
          <path d={`M${cx - ex - 3} ${cy - ey}q3 2.4 6 0`} fill="none" {...s} strokeWidth={2.2} />
          <path d={`M${cx + ex - 3} ${cy - ey}q3 2.4 6 0`} fill="none" {...s} strokeWidth={2.2} />
        </>
      ) : (
        <>
          <circle cx={cx - ex} cy={cy - ey} r={1.9} fill={INK} />
          <circle cx={cx + ex} cy={cy - ey} r={1.9} fill={INK} />
        </>
      )}
      {mood === 'happy' && <path d={`M${cx - 5} ${mouthY - 2}q5 5 10 0`} fill="none" {...s} strokeWidth={2.2} />}
      {mood === 'sad' && <path d={`M${cx - 5} ${mouthY + 1}q5 -5 10 0`} fill="none" {...s} strokeWidth={2.2} />}
      {mood === 'neutral' && <path d={`M${cx - 4} ${mouthY}h8`} fill="none" {...s} strokeWidth={2.2} />}
    </g>
  )
}

const DRAW: Record<PictoId, () => ReactNode> = {
  fever: () => (
    <g>
      <path d="M14 13q3-3 0-6M22 11q3-3 0-6M30 13q3-3 0-6" fill="none" stroke={RED} strokeWidth={2.6} strokeLinecap="round" />
      <Face cx={24} cy={36} r={16} mood="sick" />
      <path d="M17 28q7-4 14 0" fill="none" stroke={RED} strokeWidth={2.2} strokeLinecap="round" opacity={0.7} />
      <path d="M33 45l21-15" stroke={INK} strokeWidth={8.4} strokeLinecap="round" />
      <path d="M33 45l21-15" stroke={WHITE} strokeWidth={4.4} strokeLinecap="round" />
      <path d="M34 44.3l9-6.4" stroke={RED} strokeWidth={4.4} strokeLinecap="round" />
      <circle cx={33} cy={45} r={4.4} fill={RED} stroke={INK} strokeWidth={2} />
    </g>
  ),
  cough: () => (
    <g>
      <Face cx={24} cy={34} r={17} mood="sick" />
      <ellipse cx={30} cy={42} rx={4.2} ry={3.6} fill={MAROON} stroke={INK} strokeWidth={2} />
      <circle cx={44} cy={38} r={4} fill="#b9d6ee" stroke={INK} strokeWidth={2} />
      <circle cx={52} cy={31} r={5} fill="#b9d6ee" stroke={INK} strokeWidth={2} />
      <circle cx={52} cy={45} r={3.2} fill="#b9d6ee" stroke={INK} strokeWidth={2} />
      <circle cx={58} cy={38} r={2.4} fill="#b9d6ee" stroke={INK} strokeWidth={1.8} />
      <path d="M16 21q8-8 17 0" fill="none" stroke={HAIR} strokeWidth={5} strokeLinecap="round" />
    </g>
  ),
  stomach: () => (
    <g>
      <circle cx={32} cy={12} r={7.5} fill={SKIN} {...s} />
      <path d="M17 58c-1-14 1-28 7-34h16c6 6 8 20 7 34z" fill={SAFFRON} {...s} />
      <circle cx={32} cy={42} r={10} fill={WHITE} stroke={INK} strokeWidth={2.2} />
      <path d="M32 42m-1.5 0a1.5 1.5 0 1 1 3 0a4 4 0 1 1-8 0a6.5 6.5 0 1 1 13 0" fill="none" stroke={RED} strokeWidth={2.4} strokeLinecap="round" />
      <path d="M17 33c4 6 9 9 13 9M47 33c-4 6-9 9-13 9" fill="none" stroke={SKIN_DARK} strokeWidth={4.2} strokeLinecap="round" />
    </g>
  ),
  pain: () => (
    <g>
      <path d="M9 50L44 15" stroke={INK} strokeWidth={17} strokeLinecap="round" />
      <path d="M9 50L44 15" stroke={SKIN} strokeWidth={12} strokeLinecap="round" />
      <path d="M20.5 30.5l13 13" stroke={INK} strokeWidth={11} strokeLinecap="butt" />
      <path d="M21.5 31.5l11 11" stroke={WHITE} strokeWidth={8} strokeLinecap="butt" />
      <path d="M24 36l4 4M28 34l2 2M24 40l2 2" stroke={TERRA} strokeWidth={1.8} strokeLinecap="round" />
      <path d="M50 30l3 6 6-2-3 6 6 3-7 2 1 7-6-4-4 5-1-7-6 0 4-5-4-5 7 1z" fill={RED} stroke={INK} strokeWidth={1.8} strokeLinejoin="round" />
    </g>
  ),
  pregnancy: () => (
    <g>
      <circle cx={30} cy={12} r={7.5} fill={SKIN} {...s} />
      <path d="M26 7q4-6 10 0" fill="none" stroke={HAIR} strokeWidth={4} strokeLinecap="round" />
      <circle cx={37} cy={8} r={3.2} fill={HAIR} />
      <path d="M24 22h12c3 4 4 7 3 10c9 3 12 10 10 16c-2 6-8 7-14 6l1 6H22c1-12-1-20 0-28c0-4 1-7 2-10z" fill={MAROON} {...s} />
      <path d="M24 22c6 8 14 10 15 10" fill="none" stroke={TURMERIC} strokeWidth={3} strokeLinecap="round" />
      <path d="M41 37c5 3 6 9 3 13" fill="none" stroke={TURMERIC} strokeWidth={2} strokeDasharray="0.01 4" strokeLinecap="round" />
      <path d="M47 18c-2.5-3-7-1-5 2.5l5 4.5 5-4.5c2-3.5-2.5-5.5-5-2.5z" fill={RED} stroke={INK} strokeWidth={1.6} />
    </g>
  ),
  child: () => (
    <g>
      <path d="M17 60c0-10 6-16 15-16s15 6 15 16z" fill={PEACOCK} {...s} />
      <Face cx={32} cy={28} r={16} mood="happy" />
      <path d="M28 12q4-6 8 0q-1 3-4 2" fill="none" stroke={HAIR} strokeWidth={3} strokeLinecap="round" />
      <circle cx={23.5} cy={33} r={2.6} fill="#e8836a" opacity={0.7} />
      <circle cx={40.5} cy={33} r={2.6} fill="#e8836a" opacity={0.7} />
      <circle cx={32} cy={20} r={1.6} fill={RED} />
    </g>
  ),
  skin: () => (
    <g>
      <path d="M6 44c10-4 20-6 30-6h12c5 0 9 3 9 7s-4 7-9 7H34c-10 0-18 2-28-1z" fill={SKIN} {...s} />
      <path d="M44 38c0-6 2-12 6-14M50 38c1-5 3-9 7-10" fill="none" stroke={SKIN_DARK} strokeWidth={3.2} strokeLinecap="round" />
      {[[16, 44], [22, 47], [27, 43], [33, 46], [21, 41], [38, 44], [29, 48]].map(([x, y], i) => (
        <circle key={i} cx={x} cy={y} r={2.2} fill={RED} stroke={MAROON} strokeWidth={0.8} />
      ))}
      <path d="M14 22l6 8M22 18l5 9M30 18l3 9" fill="none" stroke={RED} strokeWidth={2.6} strokeLinecap="round" />
    </g>
  ),
  bite: () => (
    <g>
      <path d="M8 50c8 6 18 4 18-4s-14-8-14-16 12-12 22-8 8 12 18 10" fill="none" stroke={INK} strokeWidth={9.5} strokeLinecap="round" />
      <path d="M8 50c8 6 18 4 18-4s-14-8-14-16 12-12 22-8 8 12 18 10" fill="none" stroke={GREEN} strokeWidth={5.5} strokeLinecap="round" />
      <path d="M8 50c8 6 18 4 18-4s-14-8-14-16 12-12 22-8 8 12 18 10" fill="none" stroke={TURMERIC} strokeWidth={1.6} strokeDasharray="0.01 5" strokeLinecap="round" />
      <ellipse cx={53} cy={34} rx={6.5} ry={5} fill={GREEN} stroke={INK} strokeWidth={2.2} />
      <circle cx={55} cy={32.5} r={1.4} fill={WHITE} />
      <path d="M59 36l3 2m-3-2l3-1" stroke={RED} strokeWidth={1.6} strokeLinecap="round" />
      <g transform="translate(43 49)">
        <ellipse cx={0} cy={4} rx={5} ry={4} fill={TERRA} stroke={INK} strokeWidth={1.6} />
        <circle cx={-5.5} cy={-2} r={2.2} fill={TERRA} stroke={INK} strokeWidth={1.4} />
        <circle cx={-1.8} cy={-5} r={2.2} fill={TERRA} stroke={INK} strokeWidth={1.4} />
        <circle cx={2.2} cy={-5} r={2.2} fill={TERRA} stroke={INK} strokeWidth={1.4} />
        <circle cx={5.8} cy={-2} r={2.2} fill={TERRA} stroke={INK} strokeWidth={1.4} />
      </g>
    </g>
  ),
  mind: () => (
    <g>
      <path d="M18 18a9 9 0 0 1 16-5a8 8 0 0 1 14 4a7 7 0 0 1-2 14H20a7 7 0 0 1-2-13z" fill="#aeb4cf" {...s} strokeWidth={2.2} />
      <path d="M24 35l-2 5M33 35l-2 5M42 35l-2 5" stroke={WATER} strokeWidth={2.6} strokeLinecap="round" />
      <path d="M14 62c0-8 6-12 12-12h12c6 0 12 4 12 12" fill={INDIGO} {...s} strokeWidth={2.2} />
      <Face cx={32} cy={48} r={10} mood="sad" />
    </g>
  ),
  schemes: () => <Card />,
  card: () => <Card />,
  fluids: () => (
    <g>
      <path d="M10 18h22l-3 38H13z" fill="#cfe5f7" {...s} />
      <path d="M11.6 32h19l-1.9 24H13.5z" fill={WATER} opacity={0.85} />
      <path d="M10 18h22l-3 38H13z" fill="none" {...s} />
      <rect x={36} y={14} width={20} height={34} rx={3} fill={WHITE} {...s} />
      <path d="M36 22h20" stroke={INK} strokeWidth={2.2} />
      <path d="M46 28c3 4 5 7 5 10a5 5 0 0 1-10 0c0-3 2-6 5-10z" fill={WATER} stroke={INK} strokeWidth={1.8} />
      <path d="M40 18h2m4 0h2m4 0h0" stroke={TERRA} strokeWidth={2} strokeLinecap="round" />
    </g>
  ),
  rest: () => (
    <g>
      <path d="M6 48V26M58 48V36" stroke={TERRA} strokeWidth={4} strokeLinecap="round" />
      <rect x={6} y={38} width={52} height={7} rx={2} fill={TURMERIC} {...s} />
      <path d="M22 38c0-5 3-7 8-7h20c4 0 6 3 6 7z" fill={INDIGO} {...s} />
      <circle cx={15} cy={33} r={6} fill={SKIN} {...s} />
      <path d="M12 32.5q1.5 1.5 3 0" fill="none" stroke={INK} strokeWidth={1.6} strokeLinecap="round" />
      <path d="M30 10h8l-8 9h8M42 4h5l-5 6h5" fill="none" stroke={INDIGO} strokeWidth={2.4} strokeLinecap="round" strokeLinejoin="round" />
    </g>
  ),
  doctor: () => (
    <g>
      <path d="M12 62c0-12 8-18 20-18s20 6 20 18z" fill={WHITE} {...s} />
      <path d="M27 44l5 9 5-9" fill="none" stroke={PEACOCK} strokeWidth={3} strokeLinecap="round" strokeLinejoin="round" />
      <Face cx={32} cy={25} r={13} mood="happy" />
      <path d="M20 21q12-12 24 0" fill="none" stroke={HAIR} strokeWidth={5} strokeLinecap="round" />
      <path d="M22 46c-2 6 0 10 4 10s5-4 4-8" fill="none" stroke={INK} strokeWidth={2.4} strokeLinecap="round" />
      <circle cx={30} cy={48} r={2.6} fill={PEACOCK} stroke={INK} strokeWidth={1.4} />
      <rect x={40} y={50} width={8} height={8} rx={1.2} fill={RED} />
      <path d="M44 51.5v5M41.5 54h5" stroke={WHITE} strokeWidth={2} strokeLinecap="round" />
    </g>
  ),
  hospital: () => (
    <g>
      <path d="M8 58V24l24-12 24 12v34z" fill={WHITE} {...s} />
      <rect x={24} y={20} width={16} height={16} rx={2.5} fill={RED} stroke={INK} strokeWidth={2} />
      <path d="M32 23v10M27 28h10" stroke={WHITE} strokeWidth={3.4} strokeLinecap="round" />
      <path d="M14 42h8v6h-8zM42 42h8v6h-8z" fill="#b9d6ee" stroke={INK} strokeWidth={1.8} />
      <path d="M27 58V46h10v12" fill={INDIGO} stroke={INK} strokeWidth={2} />
      <path d="M4 58h56" stroke={INK} strokeWidth={2.6} strokeLinecap="round" />
    </g>
  ),
  ambulance: () => (
    <g>
      <path d="M4 46V22a3 3 0 0 1 3-3h30v27z" fill={WHITE} {...s} />
      <path d="M37 26h11l10 11v9H37z" fill={WHITE} {...s} />
      <path d="M41 29h6l6 7H41z" fill="#b9d6ee" stroke={INK} strokeWidth={1.8} />
      <path d="M4 38h54" stroke={RED} strokeWidth={3.4} />
      <path d="M20 24v10M15 29h10" stroke={RED} strokeWidth={4} strokeLinecap="round" />
      <rect x={14} y={11} width={10} height={6} rx={2} fill={RED} stroke={INK} strokeWidth={1.8} />
      <path d="M10 9l-3-3M28 9l3-3M19 7V3" stroke={RED} strokeWidth={2} strokeLinecap="round" />
      <circle cx={16} cy={47} r={6} fill={INK} />
      <circle cx={16} cy={47} r={2.4} fill={WHITE} />
      <circle cx={47} cy={47} r={6} fill={INK} />
      <circle cx={47} cy={47} r={2.4} fill={WHITE} />
    </g>
  ),
  vaccine: () => (
    <g>
      <path d="M44 8l12 12M50 14l-6 6" stroke={INK} strokeWidth={3} strokeLinecap="round" />
      <path d="M44 20L22 42l-6-6 22-22z" fill="#d6ecd9" {...s} />
      <path d="M38 26L27 37l-3-3 11-11z" fill={GREEN} />
      <path d="M29 22l13 13" stroke={INK} strokeWidth={2.6} strokeLinecap="round" />
      <path d="M19 39l-11 11" stroke={INK} strokeWidth={2.4} strokeLinecap="round" />
      <path d="M30 30l2 2M33 27l2 2" stroke={WHITE} strokeWidth={1.6} strokeLinecap="round" />
      <path d="M44 46c-2.5-3-7-1-5 2.5l5 4.5 5-4.5c2-3.5-2.5-5.5-5-2.5z" fill={GREEN} stroke={INK} strokeWidth={1.4} />
    </g>
  ),
  medicine: () => (
    <g>
      <g transform="rotate(-35 24 30)">
        <rect x={8} y={23} width={32} height={14} rx={7} fill={WHITE} {...s} />
        <path d="M24 23h9a7 7 0 0 1 0 14h-9z" fill={SAFFRON} stroke={INK} strokeWidth={2.6} />
      </g>
      <circle cx={18} cy={50} r={6} fill={WHITE} {...s} />
      <path d="M13.5 50h9" stroke={INK} strokeWidth={1.8} />
      <circle cx={46} cy={44} r={13} fill={TURMERIC} {...s} />
      <path d="M46 36v10" stroke={INK} strokeWidth={4} strokeLinecap="round" />
      <circle cx={46} cy={52} r={2.4} fill={INK} />
    </g>
  ),
  mosquito: () => (
    <g>
      <ellipse cx={22} cy={20} rx={8} ry={4.5} fill="#e6eef6" stroke={INK} strokeWidth={1.8} transform="rotate(-30 22 20)" />
      <ellipse cx={38} cy={18} rx={8} ry={4.5} fill="#e6eef6" stroke={INK} strokeWidth={1.8} transform="rotate(25 38 18)" />
      <path d="M24 30l-8 6-4 8M28 32l-4 10-2 8M34 32l4 9 6 6M36 30l9 4 5 7" fill="none" stroke={INK} strokeWidth={1.8} strokeLinecap="round" />
      <ellipse cx={30} cy={30} rx={9} ry={4.5} fill="#6b5f6c" stroke={INK} strokeWidth={2} transform="rotate(-15 30 30)" />
      <circle cx={21} cy={33} r={3.6} fill="#6b5f6c" stroke={INK} strokeWidth={1.8} />
      <path d="M18.5 35l-7 6" stroke={INK} strokeWidth={1.6} strokeLinecap="round" />
      <circle cx={32} cy={32} r={26} fill="none" stroke={RED} strokeWidth={4} />
      <path d="M13.6 13.6l36.8 36.8" stroke={RED} strokeWidth={4} strokeLinecap="round" />
    </g>
  ),
  wash: () => (
    <g>
      <path d="M8 12h20v8h8a6 6 0 0 1 6 6v4h-8v-2h-6v2H8z" fill="#b8c0cc" {...s} />
      <path d="M16 12V6h4v6M12 6h12" stroke={INK} strokeWidth={2.6} strokeLinecap="round" />
      <path d="M38 34c2 3 3 5 3 6.5a3 3 0 0 1-6 0c0-1.5 1-3.5 3-6.5z" fill={WATER} stroke={INK} strokeWidth={1.4} />
      <path d="M22 50c4-6 10-8 16-8s12 2 16 8c-2 5-10 8-16 8s-14-3-16-8z" fill={SKIN} {...s} />
      <path d="M30 47c3-2 6-2 9-1M36 52c3-2 7-2 10 0" fill="none" stroke={SKIN_DARK} strokeWidth={2} strokeLinecap="round" />
      <circle cx={24} cy={42} r={2} fill={WATER} />
      <circle cx={52} cy={41} r={2.4} fill={WATER} />
      <circle cx={46} cy={36} r={1.6} fill={WATER} />
    </g>
  ),
  food: () => (
    <g>
      <ellipse cx={32} cy={36} rx={27} ry={20} fill="#d9dde3" {...s} />
      <ellipse cx={32} cy={36} rx={21} ry={15} fill="#eceff3" stroke={INK} strokeWidth={1.4} />
      <circle cx={22} cy={30} r={6} fill={TURMERIC} stroke={INK} strokeWidth={2} />
      <circle cx={34} cy={27} r={6} fill={GREEN} stroke={INK} strokeWidth={2} />
      <circle cx={45} cy={32} r={6} fill={TERRA} stroke={INK} strokeWidth={2} />
      <ellipse cx={30} cy={43} rx={9} ry={5} fill="#f3e6c4" stroke={INK} strokeWidth={1.8} />
      <circle cx={27} cy={42} r={0.9} fill={SKIN_DARK} />
      <circle cx={32} cy={44} r={0.9} fill={SKIN_DARK} />
      <path d="M42 44l6-2 2 4z" fill={GREEN} stroke={INK} strokeWidth={1.2} />
    </g>
  ),
  helpline: () => (
    <g>
      <path d="M14 10l8-2 6 12-6 4c2 6 6 11 12 14l5-6 12 6-2 8c-1 3-4 4-7 4C25 48 10 32 10 16c0-3 1-5 4-6z" fill={PEACOCK} {...s} />
      <path d="M47 13c-3-3.5-8.5-1.2-6.2 3l6.2 5.5 6.2-5.5c2.3-4.2-3.2-6.5-6.2-3z" fill={RED} stroke={INK} strokeWidth={1.6} />
      <path d="M38 6q9 1 12 10" fill="none" stroke={PEACOCK} strokeWidth={2.2} strokeLinecap="round" opacity={0.6} />
    </g>
  ),
}

function Card() {
  return (
    <g>
      <rect x={5} y={14} width={46} height={32} rx={4} fill={WHITE} {...s} />
      <path d="M5 22h46" stroke={SAFFRON} strokeWidth={5} />
      <path d="M5 40h46" stroke={GREEN} strokeWidth={4} />
      <rect x={10} y={26} width={11} height={11} rx={2} fill={SKIN} stroke={INK} strokeWidth={1.6} />
      <circle cx={15.5} cy={30} r={2.4} fill={INK} />
      <path d="M26 29h18M26 34h12" stroke={INK} strokeWidth={2.2} strokeLinecap="round" />
      <circle cx={47} cy={46} r={12} fill={TURMERIC} {...s} />
      <path d="M42 40h10M42 44h10M45 40c5 0 5 8 0 8h-3l8 7" fill="none" stroke={INK} strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" />
    </g>
  )
}

/**
 * One pictogram. Decorative by default (the visible label carries the text);
 * pass `label` to expose it to screen readers.
 */
export function Picto({ id, size = 56, label, bg = true }: { id: PictoId; size?: number; label?: string; bg?: boolean }) {
  return (
    <svg
      className={`picto picto-${id}`}
      width={size}
      height={size}
      viewBox="0 0 64 64"
      role={label ? 'img' : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
      focusable="false"
    >
      {bg && <circle cx={32} cy={32} r={32} fill={PICTO_BG[id]} />}
      {DRAW[id]()}
    </svg>
  )
}
