// Records one spoken utterance with getUserMedia + MediaRecorder and stops it
// automatically with the energy VAD. The microphone is released after every
// utterance, so nothing records while the reply is playing. Audio stays in
// memory only and is sent to the PC; it is never stored on the phone.
import { getAudioContext } from './audioContext'
import { meter } from './meter'
import { EnergyVad, type VadOptions } from './vad'

export type UtteranceResult =
  | { kind: 'speech'; blob: Blob; durationMs: number }
  | { kind: 'no_speech' }
  | { kind: 'cancelled' }
  | { kind: 'error'; key: 'errMicDenied' | 'errMicUnsupported' | 'errGeneric' }

export interface RecordOptions {
  onLevel?: (level: number) => void
  onSpeechStart?: () => void
  vad?: Partial<VadOptions>
}

const MIME_CANDIDATES = ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus', 'audio/mp4', 'audio/aac']
const FRAME_MS = 30
const MAX_BYTES = 9 * 1024 * 1024
/** A "done" tap this soon after the mic opened, with no speech heard, is treated as a double tap. */
export const MIN_TAP_SEND_MS = 600

export function pickMimeType(): string | undefined {
  if (typeof MediaRecorder === 'undefined' || typeof MediaRecorder.isTypeSupported !== 'function') return undefined
  return MIME_CANDIDATES.find((m) => {
    try {
      return MediaRecorder.isTypeSupported(m)
    } catch {
      return false
    }
  })
}

export function micSupported(): boolean {
  return typeof navigator !== 'undefined' && !!navigator.mediaDevices?.getUserMedia && typeof MediaRecorder !== 'undefined'
}

interface Session {
  finishNow: () => void
  cancel: () => void
}

/** Microphone constraints shared by every recording in the app. */
export const MIC_CONSTRAINTS: MediaStreamConstraints = {
  audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
  video: false,
}

export function micErrorKey(error: unknown): 'errMicDenied' | 'errMicUnsupported' | 'errGeneric' {
  const name = (error as { name?: string })?.name
  if (name === 'NotAllowedError' || name === 'SecurityError' || name === 'PermissionDeniedError') return 'errMicDenied'
  if (name === 'NotFoundError' || name === 'NotSupportedError' || name === 'OverconstrainedError') return 'errMicUnsupported'
  return 'errGeneric'
}

/** Analyser settings that suit the voice visual (the VAD reads raw samples). */
export function tuneAnalyser(analyser: AnalyserNode) {
  analyser.fftSize = 1024
  try {
    analyser.minDecibels = -92
    analyser.maxDecibels = -22
    analyser.smoothingTimeConstant = 0.55
  } catch {
    /* defaults are fine */
  }
}

export class UtteranceRecorder {
  private session: Session | null = null
  /** Runs before the microphone opens (the hands-free listener lets go of it). */
  onClaim: (() => void) | null = null
  /** The microphone permission is granted. */
  onGranted: (() => void) | null = null
  /** A recording ended and the microphone is free again. */
  onRelease: (() => void) | null = null

  get recording() {
    return this.session !== null
  }

  /** User tapped "done": send what was said, or cancel if nothing was said. */
  finish() {
    this.session?.finishNow()
  }

  cancel() {
    this.session?.cancel()
  }

  record(options: RecordOptions = {}): Promise<UtteranceResult> {
    this.session?.cancel()
    return new Promise<UtteranceResult>((resolve) => {
      let settled = false
      let stream: MediaStream | null = null
      let recorder: MediaRecorder | null = null
      let source: MediaStreamAudioSourceNode | null = null
      let analyser: AnalyserNode | null = null
      let timer: ReturnType<typeof setInterval> | null = null
      let mode: 'send' | 'discard' | 'cancel' = 'send'
      const chunks: Blob[] = []
      let bytes = 0
      const vad = new EnergyVad(options.vad)
      const startedAt = performance.now()
      let recordingStartedAt = startedAt

      const cleanup = () => {
        if (timer) clearInterval(timer)
        timer = null
        try {
          source?.disconnect()
        } catch {
          /* ignore */
        }
        source = null
        analyser = null
        meter.detachMic(session)
        stream?.getTracks().forEach((t) => t.stop())
        stream = null
        if (this.session === session) this.session = null
      }

      const settle = (result: UtteranceResult) => {
        if (settled) return
        settled = true
        cleanup()
        options.onLevel?.(0)
        resolve(result)
        this.onRelease?.()
      }

      const stopRecorder = (how: 'send' | 'discard' | 'cancel') => {
        mode = how
        if (recorder && recorder.state !== 'inactive') {
          try {
            recorder.stop() // onstop settles
            return
          } catch {
            /* fall through */
          }
        }
        if (how === 'cancel') settle({ kind: 'cancelled' })
        else if (how === 'discard') settle({ kind: 'no_speech' })
        else settle({ kind: 'error', key: 'errGeneric' })
      }

      const session: Session = {
        // A tap means "I'm done talking". Ignore an accidental double tap that
        // lands before the mic is open (or in its first moments with no
        // speech); otherwise send what was recorded and let the PC's ASR decide.
        // The level meter can be silent (suspended AudioContext, quiet voice),
        // so the VAD not hearing speech must not throw the recording away.
        finishNow: () => {
          if (!recorder || recorder.state === 'inactive') return
          if (!vad.heardSpeech && performance.now() - recordingStartedAt < MIN_TAP_SEND_MS) return
          stopRecorder('send')
        },
        cancel: () => {
          if (recorder && recorder.state !== 'inactive') stopRecorder('cancel')
          else settle({ kind: 'cancelled' })
        },
      }
      this.session = session

      if (!micSupported()) {
        settle({ kind: 'error', key: 'errMicUnsupported' })
        return
      }

      this.onClaim?.()
      navigator.mediaDevices
        .getUserMedia(MIC_CONSTRAINTS)
        .then((media) => {
          this.onGranted?.()
          if (settled) {
            media.getTracks().forEach((t) => t.stop())
            return
          }
          stream = media
          const mimeType = pickMimeType()
          try {
            recorder = new MediaRecorder(media, mimeType ? { mimeType } : undefined)
          } catch {
            settle({ kind: 'error', key: 'errMicUnsupported' })
            return
          }
          const rec = recorder
          rec.ondataavailable = (e) => {
            if (!e.data || !e.data.size) return
            bytes += e.data.size
            if (bytes > MAX_BYTES) {
              stopRecorder('send')
              return
            }
            chunks.push(e.data)
          }
          rec.onerror = () => settle({ kind: 'error', key: 'errGeneric' })
          rec.onstop = () => {
            if (mode === 'cancel') return settle({ kind: 'cancelled' })
            if (mode === 'discard') return settle({ kind: 'no_speech' })
            const blob = new Blob(chunks, { type: rec.mimeType || mimeType || chunks[0]?.type || 'audio/webm' })
            if (!blob.size) return settle({ kind: 'no_speech' })
            settle({ kind: 'speech', blob, durationMs: performance.now() - startedAt })
          }
          rec.start(250)
          recordingStartedAt = performance.now()

          const ctx = getAudioContext()
          if (ctx) {
            try {
              source = ctx.createMediaStreamSource(media)
              analyser = ctx.createAnalyser()
              tuneAnalyser(analyser)
              source.connect(analyser)
              meter.attachMic(analyser, session)
            } catch {
              analyser = null
            }
          }
          const samples = new Float32Array(analyser?.fftSize ?? 1024)
          timer = setInterval(() => {
            if (settled) return
            const now = performance.now()
            if (!analyser || ctx?.state !== 'running') {
              // No level meter available: rely on the tap or the hard caps.
              const elapsed = now - startedAt
              if (elapsed >= vad.options.maxMs) stopRecorder('send')
              return
            }
            analyser.getFloatTimeDomainData(samples)
            let sum = 0
            for (let i = 0; i < samples.length; i++) sum += samples[i] * samples[i]
            const rms = Math.sqrt(sum / samples.length)
            options.onLevel?.(vad.level(rms))
            const event = vad.update(rms, now)
            if (event === 'speech_start') {
              options.onSpeechStart?.()
            } else if (event === 'speech_end' || event === 'max_length') {
              stopRecorder('send')
            } else if (event === 'no_speech') {
              stopRecorder('discard')
            }
          }, FRAME_MS)
        })
        .catch((error: unknown) => settle({ kind: 'error', key: micErrorKey(error) }))
    })
  }
}
