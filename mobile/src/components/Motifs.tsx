// Original decorative motifs drawn for SehatSaathi (not copied from any brand
// or artwork): a lotus mark in a dotted kolam ring, a clay diya, and a
// mandala of petals and dots that sits behind the voice orb.
import { useId } from 'react'

/** Brand mark: a lotus rising from water inside a dotted (kolam) ring. */
export function Logo({ size = 40 }: { size?: number }) {
  return (
    <svg className="logo" width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <circle cx="24" cy="24" r="23.5" fill="#2b3a67" />
      <circle cx="24" cy="24" r="19.8" fill="none" stroke="#e9b949" strokeWidth="1.5" strokeDasharray="0.01 3.11" strokeLinecap="round" />
      <path d="M24 12.6c3.9 4.2 4.7 10 0 16.9c-4.7-6.9-3.9-12.7 0-16.9z" fill="#f7b84a" />
      <path d="M23.3 29.8c-1.2-6.3-5.8-10.1-10.9-10.2c.4 5.9 4.7 9.9 10.9 10.2z" fill="#ec8b38" />
      <path d="M24.7 29.8c1.2-6.3 5.8-10.1 10.9-10.2c-.4 5.9-4.7 9.9-10.9 10.2z" fill="#ec8b38" />
      <path d="M22.9 30.9c-4.1-3.1-9.3-3.7-13-2.2c3.1 3.8 8.3 4.8 13 2.2z" fill="#d4612f" />
      <path d="M25.1 30.9c4.1-3.1 9.3-3.7 13-2.2c-3.1 3.8-8.3 4.8-13 2.2z" fill="#d4612f" />
      <path d="M15.5 34.8h17" stroke="#e9b949" strokeWidth="1.7" strokeLinecap="round" />
      <path d="M19 37.9h10" stroke="#e9b949" strokeWidth="1.4" strokeLinecap="round" opacity="0.7" />
    </svg>
  )
}

/** A lit clay lamp (diya) for the Namaste greeting. */
export function Diya({ size = 64 }: { size?: number }) {
  const id = useId().replace(/[^a-zA-Z0-9_-]/g, '')
  return (
    <svg className="diya" width={size} height={(size * 54) / 64} viewBox="0 0 64 54" aria-hidden="true">
      <defs>
        <radialGradient id={`${id}-glow`}>
          <stop offset="0" stopColor="#ffc95a" stopOpacity="0.55" />
          <stop offset="1" stopColor="#ffc95a" stopOpacity="0" />
        </radialGradient>
        <linearGradient id={`${id}-flame`} x1="0" y1="1" x2="0" y2="0">
          <stop offset="0" stopColor="#e2582a" />
          <stop offset="0.5" stopColor="#f5a531" />
          <stop offset="1" stopColor="#ffe7a1" />
        </linearGradient>
        <linearGradient id={`${id}-bowl`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#c4562f" />
          <stop offset="1" stopColor="#8a321d" />
        </linearGradient>
      </defs>
      <circle className="diya-halo" cx="32" cy="16" r="16" fill={`url(#${id}-glow)`} />
      <g className="diya-flame">
        <path d="M32 2.5c4.8 6.2 5.8 11 0 18.6c-5.8-7.6-4.8-12.4 0-18.6z" fill={`url(#${id}-flame)`} />
        <path d="M32 10.5c1.9 2.7 2.1 5 0 8c-2.1-3-1.9-5.3 0-8z" fill="#fff7dc" />
      </g>
      <rect x="30.8" y="20.6" width="2.4" height="3.4" rx="1" fill="#5b2817" />
      <path d="M5.5 24h53c-1.9 10.8-12.3 18.6-26.5 18.6S7.4 34.8 5.5 24z" fill={`url(#${id}-bowl)`} />
      <path d="M5.5 24h53" stroke="#7d1f2e" strokeWidth="2.6" strokeLinecap="round" />
      <path d="M12.5 29.5c10.5 6.8 28.5 6.8 39 0" fill="none" stroke="#f3c65c" strokeWidth="2" strokeDasharray="0.01 4.6" strokeLinecap="round" />
      <path d="M23 46.5h18" stroke="#8a321d" strokeWidth="3.4" strokeLinecap="round" />
    </svg>
  )
}

const OUTER_PETALS = Array.from({ length: 24 }, (_, i) => i * 15)
const INNER_PETALS = Array.from({ length: 16 }, (_, i) => i * 22.5 + 11.25)
const SEEDS = Array.from({ length: 16 }, (_, i) => i * 22.5)

/** Mandala of petals and dots, drawn behind the voice orb. */
export function Mandala({ className = '' }: { className?: string }) {
  return (
    <svg className={`mandala ${className}`} viewBox="-100 -100 200 200" aria-hidden="true" focusable="false">
      <g className="mandala-spin" fill="none" stroke="currentColor">
        <circle r="97" strokeWidth="2.6" strokeDasharray="0.01 6.09" strokeLinecap="round" />
        <circle r="90" strokeWidth="0.8" />
        {OUTER_PETALS.map((deg) => (
          <path key={deg} transform={`rotate(${deg})`} d="M0 -66C8 -72 8 -82 0 -90C-8 -82 -8 -72 0 -66z" strokeWidth="1" />
        ))}
        {OUTER_PETALS.map((deg) => (
          <circle key={`d${deg}`} transform={`rotate(${deg + 7.5})`} cx="0" cy="-82" r="1.7" fill="currentColor" stroke="none" />
        ))}
        <circle r="64" strokeWidth="0.8" />
        {INNER_PETALS.map((deg) => (
          <path key={`i${deg}`} transform={`rotate(${deg})`} d="M0 -51C5.5 -54.5 5.5 -59 0 -63C-5.5 -59 -5.5 -54.5 0 -51z" strokeWidth="1" />
        ))}
        {SEEDS.map((deg) => (
          <circle key={`s${deg}`} transform={`rotate(${deg})`} cx="0" cy="-57" r="1.5" fill="currentColor" stroke="none" />
        ))}
      </g>
    </svg>
  )
}
