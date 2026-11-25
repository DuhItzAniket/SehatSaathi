// Generates the Android launcher icons and splash images from the brand
// favicon (public/favicon.svg). Run after `cap add android`:
//   npm run icons
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import sharp from 'sharp'

const root = join(dirname(fileURLToPath(import.meta.url)), '..')
const res = join(root, 'android', 'app', 'src', 'main', 'res')
if (!existsSync(res)) {
  console.error('android/ is missing. Run `npx cap add android` first.')
  process.exit(1)
}

const INDIGO = '#2b3a67'
const IVORY = '#fbf4e6'
// The brand mark (same as src/components/Motifs.tsx Logo): a lotus over water
// inside a dotted kolam ring, drawn on a 48-unit grid centred at (24, 24).
const LOTUS = `<path d="M24 12.6c3.9 4.2 4.7 10 0 16.9c-4.7-6.9-3.9-12.7 0-16.9z" fill="#f7b84a"/>
<path d="M23.3 29.8c-1.2-6.3-5.8-10.1-10.9-10.2c.4 5.9 4.7 9.9 10.9 10.2z" fill="#ec8b38"/>
<path d="M24.7 29.8c1.2-6.3 5.8-10.1 10.9-10.2c-.4 5.9-4.7 9.9-10.9 10.2z" fill="#ec8b38"/>
<path d="M22.9 30.9c-4.1-3.1-9.3-3.7-13-2.2c3.1 3.8 8.3 4.8 13 2.2z" fill="#d4612f"/>
<path d="M25.1 30.9c4.1-3.1 9.3-3.7 13-2.2c-3.1 3.8-8.3 4.8-13 2.2z" fill="#d4612f"/>
<path d="M15.5 34.8h17" stroke="#e9b949" stroke-width="1.7" stroke-linecap="round"/>
<path d="M19 37.9h10" stroke="#e9b949" stroke-width="1.4" stroke-linecap="round" opacity="0.7"/>`
const RING = `<circle cx="24" cy="24" r="19.8" fill="none" stroke="#e9b949" stroke-width="1.5" stroke-dasharray="0.01 3.11" stroke-linecap="round"/>`
const MARK = RING + LOTUS

/** Full legacy icon: indigo tile (round or rounded square) with the mark. */
const legacySvg = (round) =>
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">${
    round ? `<circle cx="24" cy="24" r="24" fill="${INDIGO}"/>` : `<rect width="48" height="48" rx="11" fill="${INDIGO}"/>`
  }<g transform="translate(24 24) scale(${round ? 0.98 : 1.02}) translate(-24 -24)">${MARK}</g></svg>`

/** Adaptive-icon foreground: 108dp canvas, mark inside the 66dp safe zone. */
const foregroundSvg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 108 108"><g transform="translate(54 54) scale(1.55) translate(-24 -24)">${MARK}</g></svg>`

const DENSITIES = { mdpi: 1, hdpi: 1.5, xhdpi: 2, xxhdpi: 3, xxxhdpi: 4 }

async function png(svg, size, file) {
  mkdirSync(dirname(file), { recursive: true })
  await sharp(Buffer.from(svg), { density: 600 }).resize(size, size).png().toFile(file)
}

for (const [name, scale] of Object.entries(DENSITIES)) {
  const dir = join(res, `mipmap-${name}`)
  await png(legacySvg(false), Math.round(48 * scale), join(dir, 'ic_launcher.png'))
  await png(legacySvg(true), Math.round(48 * scale), join(dir, 'ic_launcher_round.png'))
  await png(foregroundSvg, Math.round(108 * scale), join(dir, 'ic_launcher_foreground.png'))
}

// Adaptive icon background colour.
writeFileSync(
  join(res, 'values', 'ic_launcher_background.xml'),
  `<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="ic_launcher_background">${INDIGO}</color>\n</resources>\n`,
)

// Splash images: ivory background with the icon tile in the middle, same
// pixel sizes as the ones the Capacitor template created.
const tile = Buffer.from(legacySvg(false))
for (const dir of readdirSync(res).filter((d) => d.startsWith('drawable'))) {
  const file = join(res, dir, 'splash.png')
  if (!existsSync(file)) continue
  const { width = 480, height = 800 } = await sharp(readFileSync(file)).metadata()
  const side = Math.round(Math.min(width, height) * 0.28)
  const logo = await sharp(tile, { density: 600 }).resize(side, side).png().toBuffer()
  const splash = await sharp({ create: { width, height, channels: 4, background: IVORY } })
    .composite([{ input: logo, gravity: 'center' }])
    .png()
    .toBuffer()
  writeFileSync(file, splash)
}

console.log('Android icons and splash images written to', res)
