import { useEffect, useRef } from 'react'

/** Clear shared-device content on departure or 30 minutes without interaction. */
export function usePrivacyExpiry(clear:()=>void, ttlMs=30*60*1000) {
  const latest=useRef(clear)
  latest.current=clear
  useEffect(()=>{
    let deadline=Date.now()+ttlMs
    let timer:ReturnType<typeof setTimeout>
    const expire=()=>{latest.current();arm()}
    const check=()=>{if(Date.now()>=deadline)expire()}
    const arm=()=>{clearTimeout(timer);deadline=Date.now()+ttlMs;timer=setTimeout(expire,ttlMs)}
    const activity=()=>{check();arm()}
    const leave=()=>latest.current()
    arm()
    window.addEventListener('pointerdown',activity)
    window.addEventListener('keydown',activity)
    window.addEventListener('pagehide',leave)
    document.addEventListener('visibilitychange',check)
    return()=>{clearTimeout(timer);window.removeEventListener('pointerdown',activity);window.removeEventListener('keydown',activity);window.removeEventListener('pagehide',leave);document.removeEventListener('visibilitychange',check)}
  },[ttlMs])
}
