// Small in-memory cache of spoken UI clips (button names, screen guides,
// public knowledge-base text). Never used for the conversation. Lives only
// while the app is open.
export class ClipCache {
  private map = new Map<string, Blob>()

  constructor(private readonly max = 48) {}

  static key(voice: string, language: string, text: string): string {
    return `${voice}|${language}|${text}`
  }

  get(key: string): Blob | undefined {
    const blob = this.map.get(key)
    if (blob) {
      // Most recently used last.
      this.map.delete(key)
      this.map.set(key, blob)
    }
    return blob
  }

  set(key: string, blob: Blob) {
    this.map.delete(key)
    this.map.set(key, blob)
    while (this.map.size > this.max) {
      const oldest = this.map.keys().next().value
      if (oldest === undefined) break
      this.map.delete(oldest)
    }
  }

  get size() {
    return this.map.size
  }

  clear() {
    this.map.clear()
  }
}

export const clipCache = new ClipCache()
