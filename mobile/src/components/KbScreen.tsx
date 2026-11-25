import { useEffect, useState } from 'react'
import { TriangleAlert, ArrowLeft, ExternalLink, Info, MessageCircleQuestionMark, Phone, RotateCw, Volume2 } from 'lucide-react'
import { useApp } from '../appContext'
import { useI18n, type Lang } from '../i18n'
import { ApiError } from '../lib/api'
import { openExternal } from '../lib/native'
import { scriptLanguage } from '../lib/text'
import type { ErrorKey, KbEntry, KbKind, KbListItem, KbSection } from '../lib/types'
import { SpeakButton } from './ChatScreen'
import { Picto } from './Pictograms'
import { useHoldToSay, useSay } from './ReadAloud'
import { kbListenText, topicPicto } from '../lib/visual'

/** In-memory cache of public knowledge-base content (not personal data). */
export const kbCache = {
  lists: new Map<string, KbListItem[]>(),
  entries: new Map<string, KbEntry>(),
  kinds: new Map<string, KbKind>(),
  put(entry: KbEntry, lang: Lang) {
    this.entries.set(`${lang}:${entry.id}`, entry)
    this.kinds.set(entry.id, entry.kind)
  },
  kindOf(id: string): KbKind | undefined {
    return this.kinds.get(id)
  },
}

function errorKeyOf(error: unknown): ErrorKey {
  return error instanceof ApiError ? error.key : 'errGeneric'
}

function ErrorBox({ errorKey, onRetry }: { errorKey: ErrorKey; onRetry: () => void }) {
  const { t } = useI18n()
  return (
    <div className="error-box" role="alert">
      <p>{t(errorKey)}</p>
      <button type="button" className="btn" onClick={onRetry}>
        <RotateCw size={20} aria-hidden="true" />
        {t('retry')}
      </button>
    </div>
  )
}

function KbList({ kind }: { kind: KbKind }) {
  const { t, lang } = useI18n()
  const { api, setKbDetail } = useApp()
  const cacheKey = `${lang}:${kind}`
  const [items, setItems] = useState<KbListItem[] | null>(() => kbCache.lists.get(cacheKey) ?? null)
  const [error, setError] = useState<ErrorKey | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    setError(null)
    if (!kbCache.lists.has(cacheKey)) setItems(null)
    api
      .kbList(kind, lang, controller.signal)
      .then((list) => {
        kbCache.lists.set(cacheKey, list)
        list.forEach((i) => kbCache.kinds.set(i.id, i.kind || kind))
        setItems(list)
      })
      .catch((e) => {
        if (!controller.signal.aborted && !kbCache.lists.has(cacheKey)) setError(errorKeyOf(e))
      })
    return () => controller.abort()
  }, [api, kind, lang, cacheKey, attempt])

  return (
    <section className="kb">
      <h1 className="screen-title">{t(kind === 'scheme' ? 'schemesTitle' : 'healthTitle')}</h1>
      <p className="screen-intro">{t(kind === 'scheme' ? 'schemesIntro' : 'healthIntro')}</p>
      {items?.some((i) => i.translated) && <AiTranslationNote />}
      {error && !items && <ErrorBox errorKey={error} onRetry={() => setAttempt((a) => a + 1)} />}
      {!error && !items && <p className="loading">{t('loading')}</p>}
      {items && items.length === 0 && <p className="empty">{t('empty')}</p>}
      {items && items.length > 0 && (
        <ul className="cards">
          {items.map((item) => (
            <KbCard key={item.id} item={item} kind={kind} onOpen={() => setKbDetail(item.id)} />
          ))}
        </ul>
      )}
    </section>
  )
}

/** Small, honest label for the AI display translations of KB titles and summaries. */
function AiTranslationNote(_props: { note?: string }) {
  const { t } = useI18n()
  return (
    <p className="ai-translation-note">
      <Info size={16} aria-hidden="true" />
      <span>{t('kbAiTranslation')}</span>
    </p>
  )
}

function KbCard({ item, kind, onOpen }: { item: KbListItem; kind: KbKind; onOpen: () => void }) {
  const { t, lang } = useI18n()
  const say = useSay()
  // A translated card may still carry the English summary (no translation yet):
  // Listen then reads only the translated title, in the app language, never
  // English text with an Indic voice.
  const translated = Boolean(item.translated) && lang !== 'en'
  const summaryLocal = !translated || (item.summary ? scriptLanguage(item.summary, lang) === lang : false)
  const short = item.summary && summaryLocal ? `${item.title}. ${item.summary}` : item.title
  const language = translated ? lang : scriptLanguage(short, lang)
  const hold = useHoldToSay(item.title, translated ? lang : scriptLanguage(item.title, lang))
  return (
    <li className="card-row">
      <button type="button" className="card" onClick={onOpen} {...hold}>
        <span className={`card-icon picto-icon ${kind}`} aria-hidden="true">
          <Picto id={topicPicto(item.id, kind)} size={52} />
        </span>
        <span className="card-body">
          <span className="card-title">{item.title}</span>
          {item.translated && item.original_title && (
            <span className="card-original" lang="en">{item.original_title}</span>
          )}
          {item.summary && (
            <span className="card-summary" lang={summaryLocal ? undefined : 'en'}>{item.summary}</span>
          )}
          {item.jurisdiction && <span className="pill">{item.jurisdiction}</span>}
        </span>
      </button>
      <button type="button" className="card-say" onClick={() => void say(short, { cache: true, language })} aria-label={`${t('listen')}: ${item.title}`}>
        <Volume2 size={24} aria-hidden="true" />
      </button>
    </li>
  )
}

/** Joins consecutive sections that share a heading. */
export function mergeSections(sections: KbSection[] = []): { heading: string; texts: string[] }[] {
  const out: { heading: string; texts: string[] }[] = []
  for (const s of sections) {
    if (!s || typeof s.text !== 'string') continue
    const prev = out[out.length - 1]
    if (prev && prev.heading === s.heading) prev.texts.push(s.text)
    else out.push({ heading: s.heading || '', texts: [s.text] })
  }
  return out
}

function KbDetail({ id }: { id: string }) {
  const { t, lang } = useI18n()
  const { api, setKbDetail, sendText, actions } = useApp()
  const cacheKey = `${lang}:${id}`
  const [entry, setEntry] = useState<KbEntry | null>(() => kbCache.entries.get(cacheKey) ?? null)
  const [error, setError] = useState<ErrorKey | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (kbCache.entries.has(cacheKey)) {
      setEntry(kbCache.entries.get(cacheKey)!)
      return
    }
    const controller = new AbortController()
    setError(null)
    setEntry(null)
    api
      .kbItem(id, lang, controller.signal)
      .then((e) => {
        kbCache.put(e, lang)
        setEntry(e)
      })
      .catch((e) => {
        if (!controller.signal.aborted) setError(errorKeyOf(e))
      })
    return () => controller.abort()
  }, [api, id, lang, cacheKey, attempt])

  const back = (
    <button type="button" className="back-btn" onClick={() => setKbDetail(null)}>
      <ArrowLeft size={24} aria-hidden="true" />
      {t('back')}
    </button>
  )

  if (error) return <section className="kb-detail">{back}<ErrorBox errorKey={error} onRetry={() => setAttempt((a) => a + 1)} /></section>
  if (!entry) return <section className="kb-detail">{back}<p className="loading">{t('loading')}</p></section>

  const sections = mergeSections(entry.sections)
  const sourcesById = new Map((entry.sources ?? []).map((s) => [s.id, s]))
  // A translated entry has its title and summary in the app language but its
  // sections in English: Listen reads only the translated part in the app
  // language (never English text with an Indic voice); "Ask SeSha to explain"
  // gives the rest in the person's language.
  const translated = Boolean(entry.translated) && lang !== 'en'
  const localSummary = entry.summary && scriptLanguage(entry.summary, lang) === lang ? entry.summary : undefined
  const speakText = translated ? kbListenText({ title: entry.title, summary: localSummary }) : kbListenText(entry)
  const speakLang = translated ? lang : scriptLanguage(speakText, lang)
  return (
    <article className="kb-detail">
      {back}
      <div className="detail-head">
        <Picto id={topicPicto(entry.id, entry.kind === 'scheme' ? 'scheme' : 'health')} size={64} />
        <h1 className="detail-title">
          {entry.title}
          {translated && entry.original_title && (
            <span className="detail-original" lang="en">{entry.original_title}</span>
          )}
        </h1>
      </div>
      {translated && <AiTranslationNote note={entry.translation_note} />}
      {entry.audience && (
        <p className="audience">
          <strong>{t('whoFor')}: </strong>
          <span lang={translated ? 'en' : undefined}>{entry.audience}</span>
        </p>
      )}
      {entry.summary && (
        <p className="lead" lang={translated && !localSummary ? 'en' : undefined}>{entry.summary}</p>
      )}
      <div className="detail-actions">
        <SpeakButton text={speakText} language={speakLang} big />
        <button
          type="button"
          className="btn big primary"
          onClick={() =>
            sendText(t('askTemplate', { title: entry.title }), {
              speak: true,
              picture: topicPicto(entry.id, entry.kind === 'scheme' ? 'scheme' : 'health'),
              topic: entry.id,
            })
          }
        >
          <MessageCircleQuestionMark size={26} aria-hidden="true" />
          {t(translated ? 'askSeshaExplain' : 'askAboutThis')}
        </button>
      </div>
      {translated && <p className="kb-english-note">{t('kbDetailsEnglish')}</p>}

      {entry.red_flags && entry.red_flags.length > 0 && (
        <div className="danger-box">
          <h2>
            <TriangleAlert size={22} aria-hidden="true" />
            {t('dangerSigns')}
          </h2>
          <ul>
            {entry.red_flags.map((f, i) => (
              <li key={i} lang="en">{f}</li>
            ))}
          </ul>
        </div>
      )}

      {sections.map((s, i) => (
        <section key={i} className="detail-section">
          {s.heading && <h2>{s.heading}</h2>}
          {s.texts.map((text, j) => (
            <p key={j} lang={translated ? 'en' : undefined}>{text}</p>
          ))}
        </section>
      ))}

      {entry.helplines && entry.helplines.length > 0 && (
        <section className="detail-section">
          <h2>{t('helplines')}</h2>
          <div className="helplines">
            {entry.helplines.map((h, i) => (
              <button key={i} type="button" className="helpline" onClick={() => actions.requestCall(h.number)}>
                <Phone size={22} aria-hidden="true" />
                <span className="helpline-number">{h.number}</span>
                <span className="helpline-name">{h.name}</span>
              </button>
            ))}
          </div>
        </section>
      )}

      {sourcesById.size > 0 && (
        <section className="detail-section sources-list">
          <h2>{t('sources')}</h2>
          <ol>
            {[...sourcesById.values()].map((s) => (
              <li key={s.id}>
                {s.url ? (
                  <a
                    href={s.url}
                    onClick={(e) => {
                      e.preventDefault()
                      void openExternal(s.url!)
                    }}
                  >
                    {s.title}
                    <ExternalLink size={14} aria-hidden="true" />
                  </a>
                ) : (
                  s.title
                )}
                {s.publisher && <span className="publisher"> — {s.publisher}</span>}
              </li>
            ))}
          </ol>
        </section>
      )}

      {(entry.review || entry.unverified?.length || entry.last_reviewed) && (
        <details className="about-info">
          <summary>
            <Info size={18} aria-hidden="true" />
            {t('aboutInfo')}
          </summary>
          {entry.review && <p>{entry.review}</p>}
          {entry.last_reviewed && <p className="muted">{entry.last_reviewed}</p>}
          {entry.unverified && entry.unverified.length > 0 && (
            <ul>
              {entry.unverified.map((u, i) => (
                <li key={i}>{u}</li>
              ))}
            </ul>
          )}
        </details>
      )}
      <p className="disclaimer">{t('disclaimer')}</p>
    </article>
  )
}

export function KbScreen({ kind }: { kind: KbKind }) {
  const { kbDetail } = useApp()
  return kbDetail ? <KbDetail id={kbDetail} /> : <KbList kind={kind} />
}
