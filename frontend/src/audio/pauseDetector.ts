// Audio activity detection, not recognition of speech or sentence meaning.
export class PauseDetector {
  private activeSince: number | null = null
  private lastActivity: number | null = null
  private armed = false
  constructor(private quietMs = 3500, private threshold = 0.018, private minimumActivityMs = 250) {}
  get heardActivity(){return this.armed}

  update(rms: number, now: number): boolean {
    if (!Number.isFinite(rms) || !Number.isFinite(now)) return false
    if (rms >= this.threshold) {
      this.activeSince ??= now
      this.lastActivity = now
      if (now - this.activeSince >= this.minimumActivityMs) this.armed = true
    } else {
      this.activeSince = null
    }
    return this.armed && this.lastActivity !== null && now - this.lastActivity >= this.quietMs
  }
}
