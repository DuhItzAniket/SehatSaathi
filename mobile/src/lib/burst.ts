// Hands-free listening for "SeSha". While the app is open and hands-free is on,
// the microphone stays open and the on-device energy detector waits for one
// burst of speech (>= 0.3 s, ends after ~1 s of silence, at most 15 s). That
// burst, with a short pre-roll so the first syllable is not cut, becomes a
// small 16 kHz WAV clip that is sent only to the person's own PC. Nothing is
// written to storage; samples outside a burst are dropped as they arrive.
import { getAudioContext } from './audioContext'
import { meter } from './meter'
import { MIC_CONSTRAINTS, micErrorKey, tuneAnalyser } from './recorder'
import { BurstDetector, type BurstOptions } from './vad'
import { concatChunks, encodeWav, resample } from './wav'

export type BurstResult =
  | { kind: 'burst'; blob: Blob; durationMs: number }
  | { kind: 'cancelled' }
  | { kind: 'error'; key: 'errMicDenied' | 'errMicUnsupported' | 'errGeneric' }

export interface BurstListenerLike {
  /** Resolves with the next burst of speech (or cancelled/error). */
  listen(): Promise<BurstResult>
  /** Releases the microphone now; a pending listen() resolves as cancelled. */
  stop(): void
}

export const TARGET_RATE = 16000
const PRE_ROLL_MS = 450
const TAIL_MS = 350
const CHUNK = 2048

// Collects microphone samples in blocks and hands them to the page.
const WORKLET_SOURCE = `
class SeshaTap extends AudioWorkletProcessor {
  constructor() { super(); this.buf = new Float32Array(${CHUNK}); this.n = 0 }
  process(inputs) {
    const ch = inputs[0] && inputs[0][0]
    if (ch) {
      for (let i = 0; i < ch.length; i++) {
        this.buf[this.n++] = ch[i]
        if (this.n === this.buf.length) { this.port.postMessage(this.buf.slice(0)); this.n = 0 }
      }
    }
    return true
  }
}
registerProcessor('sesha-tap', SeshaTap)
`

const worklets = new WeakMap<BaseAudioContext, Promise<boolean>>()

function loadWorklet(ctx: AudioContext): Promise<boolean> {
  if (!ctx.audioWorklet || typeof AudioWorkletNode === 'undefined') return Promise.resolve(false)
  let ready = worklets.get(ctx)
  if (!ready) {
    ready = (async () => {
      const url = URL.createObjectURL(new Blob([WORKLET_SOURCE], { type: 'application/javascript' }))
      try {
        await ctx.audioWorklet.addModule(url)
        return true
      } catch {
        return false
      } finally {
        URL.revokeObjectURL(url)
      }
    })()
    worklets.set(ctx, ready)
  }
  return ready
}

interface Graph {
  stream: MediaStream
  source: MediaStreamAudioSourceNode
  analyser: AnalyserNode
  tap: AudioNode
  sink: GainNode
  rate: number
}

function releaseGraph(graph: Partial<Graph>, owner: unknown) {
  meter.detachMic(owner)
  for (const node of [graph.source, graph.analyser, graph.tap, graph.sink]) {
    try {
      node?.disconnect()
    } catch {
      /* ignore */
    }
  }
  if (graph.tap && 'port' in graph.tap) (graph.tap as AudioWorkletNode).port.onmessage = null
  if (graph.tap && 'onaudioprocess' in graph.tap) (graph.tap as ScriptProcessorNode).onaudioprocess = null
  graph.stream?.getTracks().forEach((t) => t.stop())
}

export class BurstListener implements BurstListenerLike {
  /** The microphone permission is granted. */
  onGranted: (() => void) | null = null
  private graph: Graph | null = null
  private opening = -1
  private generation = 0
  private pending: ((r: BurstResult) => void) | null = null
  private detector = new BurstDetector()
  private clock = 0
  private preRoll: Float32Array[] = []
  private captured: Float32Array[] | null = null

  constructor(private readonly options: Partial<BurstOptions> = {}) {}

  /** True while the microphone is open. */
  get open() {
    return this.graph !== null
  }

  listen(): Promise<BurstResult> {
    this.settle({ kind: 'cancelled' })
    return new Promise<BurstResult>((resolve) => {
      this.pending = resolve
      this.captured = null
      void this.ensureOpen()
    })
  }

  stop() {
    this.generation++
    this.opening = -1
    if (this.graph) releaseGraph(this.graph, this)
    this.graph = null
    this.captured = null
    this.preRoll = []
    this.settle({ kind: 'cancelled' })
  }

  private settle(result: BurstResult) {
    const resolve = this.pending
    this.pending = null
    resolve?.(result)
  }

  private async ensureOpen() {
    const gen = this.generation
    if (this.graph || this.opening === gen) return
    this.opening = gen
    const partial: Partial<Graph> = {}
    try {
      if (!navigator.mediaDevices?.getUserMedia) throw Object.assign(new Error('no mic'), { name: 'NotSupportedError' })
      const ctx = getAudioContext()
      if (!ctx) throw Object.assign(new Error('no audio'), { name: 'NotSupportedError' })
      partial.stream = await navigator.mediaDevices.getUserMedia(MIC_CONSTRAINTS)
      if (gen !== this.generation) return releaseGraph(partial, null)
      this.onGranted?.()
      partial.rate = ctx.sampleRate
      partial.source = ctx.createMediaStreamSource(partial.stream)
      partial.analyser = ctx.createAnalyser()
      tuneAnalyser(partial.analyser)
      partial.source.connect(partial.analyser)
      partial.sink = ctx.createGain()
      partial.sink.gain.value = 0 // silent: the tap only needs to be pulled by the graph
      partial.sink.connect(ctx.destination)
      const useWorklet = await loadWorklet(ctx)
      if (gen !== this.generation) return releaseGraph(partial, null)
      if (useWorklet) {
        const node = new AudioWorkletNode(ctx, 'sesha-tap', { numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [1] })
        node.port.onmessage = (e: MessageEvent<Float32Array>) => this.onFrame(e.data, gen)
        partial.tap = node
      } else {
        const node = ctx.createScriptProcessor(CHUNK, 1, 1)
        node.onaudioprocess = (e) => this.onFrame(new Float32Array(e.inputBuffer.getChannelData(0)), gen)
        partial.tap = node
      }
      partial.source.connect(partial.tap)
      partial.tap.connect(partial.sink)
      this.graph = partial as Graph
      meter.attachMic(partial.analyser, this)
      this.detector = new BurstDetector(this.options)
      this.clock = 0
      this.preRoll = []
    } catch (error) {
      releaseGraph(partial, null)
      if (gen === this.generation) this.settle({ kind: 'error', key: micErrorKey(error) })
    } finally {
      if (this.opening === gen) this.opening = -1
    }
  }

  private onFrame(chunk: Float32Array, gen: number) {
    const graph = this.graph
    if (gen !== this.generation || !graph || !chunk?.length) return
    const chunkMs = (chunk.length / graph.rate) * 1000
    this.clock += chunkMs
    if (!this.pending) {
      // Between bursts (the PC is checking one): keep only the pre-roll.
      this.pushPreRoll(chunk, graph.rate)
      return
    }
    let sum = 0
    for (let i = 0; i < chunk.length; i++) sum += chunk[i] * chunk[i]
    const event = this.detector.update(Math.sqrt(sum / chunk.length), this.clock)
    if (this.captured) this.captured.push(chunk)
    switch (event) {
      case 'onset':
        this.captured = [...this.preRoll, chunk]
        this.preRoll = []
        return
      case 'drop':
      case 'discard':
        this.captured = null
        return
      case 'burst':
        this.finish(graph.rate)
        return
    }
    if (!this.captured) this.pushPreRoll(chunk, graph.rate)
  }

  private pushPreRoll(chunk: Float32Array, rate: number) {
    this.preRoll.push(chunk)
    const keep = (PRE_ROLL_MS / 1000) * rate + CHUNK
    let total = 0
    for (const c of this.preRoll) total += c.length
    while (this.preRoll.length > 1 && total - this.preRoll[0].length >= keep) total -= this.preRoll.shift()!.length
  }

  private finish(rate: number) {
    const chunks = this.captured ?? []
    this.captured = null
    let pcm = concatChunks(chunks)
    // Trim the trailing silence to a short tail.
    const quietMs = Math.max(0, this.clock - this.detector.lastVoicedAt)
    const dropMs = Math.max(0, quietMs - TAIL_MS)
    const keep = Math.max(0, pcm.length - Math.floor((dropMs / 1000) * rate))
    pcm = pcm.subarray(0, keep)
    const durationMs = (pcm.length / rate) * 1000
    const wav = encodeWav(resample(pcm, rate, TARGET_RATE), TARGET_RATE)
    this.settle({ kind: 'burst', blob: new Blob([wav], { type: 'audio/wav' }), durationMs })
  }
}
