declare module 'espeak-ng' {
  export default function create(options: Record<string, unknown>): Promise<{FS:{readFile:(path:string)=>Uint8Array}}>
}
