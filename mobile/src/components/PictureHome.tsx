// Picture-first home: big illustrated tiles. A tap asks the question by voice
// (the answer is spoken automatically); press-and-hold speaks the tile name.
// After a conversation has started, the "Pictures" button next to the mic
// opens the same tiles in a sheet.
import { Volume2 } from 'lucide-react'
import { useApp } from '../appContext'
import { useI18n, translate } from '../i18n'
import { useFitText } from '../lib/useFitText'
import { TILES, type Tile } from '../lib/visual'
import { Picto, type PictoId } from './Pictograms'
import { useHoldToSay, useSay } from './ReadAloud'
import { Sheet } from './Sheets'

function TileButton({ tile, onPicked }: { tile: Tile; onPicked?: () => void }) {
  const { t, lang } = useI18n()
  const { sendText } = useApp()
  const label = t(tile.label)
  const hold = useHoldToSay(label)
  // The picture carries the meaning; a long word may shrink a little to stay whole.
  const labelRef = useFitText<HTMLSpanElement>(label, 10.5)
  return (
    <button
      type="button"
      className={`tile tile-${tile.id}`}
      onClick={() => {
        onPicked?.()
        sendText(translate(lang, tile.question), { speak: true, picture: tile.id, ...(tile.topic ? { topic: tile.topic } : {}) })
      }}
      aria-label={label}
      {...hold}
    >
      <Picto id={tile.id} size={60} />
      <span className="tile-label" ref={labelRef}>
        {label}
      </span>
    </button>
  )
}

export function PictureTiles({ onPicked }: { onPicked?: () => void } = {}) {
  const { t } = useI18n()
  const say = useSay()
  return (
    <section className="tiles-wrap" aria-labelledby="tiles-title">
      <div className="tiles-head">
        <h2 id="tiles-title" className="tiles-title">{t('tilesTitle')}</h2>
        <button type="button" className="tiles-say" onClick={() => void say(t('tilesSay'), { cache: true })} aria-label={t('tilesSay')}>
          <Volume2 size={24} aria-hidden="true" />
        </button>
      </div>
      <div className="tiles">
        {TILES.map((tile) => (
          <TileButton key={tile.id} tile={tile} onPicked={onPicked} />
        ))}
      </div>
    </section>
  )
}

/** The picture tiles in a bottom sheet (opened from the "Pictures" button). */
export function TilesSheet({ onClose }: { onClose: () => void }) {
  const { t } = useI18n()
  return (
    <Sheet onDismiss={onClose} label={t('tilesTitle')}>
      <div className="tiles-sheet">
        <PictureTiles onPicked={onClose} />
      </div>
    </Sheet>
  )
}

const DOCK_PICTOS: PictoId[] = ['fever', 'cough', 'stomach', 'pregnancy']

/** "Pictures" button beside the mic: brings the picture tiles back during a conversation. */
export function TilesButton() {
  const { t } = useI18n()
  const { openTiles } = useApp()
  const label = t('tilesButton')
  const hold = useHoldToSay(label)
  const labelRef = useFitText<HTMLSpanElement>(label)
  return (
    <button type="button" className="dock-tiles" onClick={openTiles} aria-label={label} {...hold}>
      <span className="dock-tiles-grid" aria-hidden="true">
        {DOCK_PICTOS.map((id) => (
          <Picto key={id} id={id} size={24} />
        ))}
      </span>
      <span className="dock-tiles-label" ref={labelRef}>
        {label}
      </span>
    </button>
  )
}
