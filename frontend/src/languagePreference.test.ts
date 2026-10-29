import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import type { Language } from './i18n'
import { forgetLanguage, LANGUAGE_PREFERENCE_KEY as key, readLanguagePreference, rememberLanguage } from './languagePreference'

beforeEach(()=>localStorage.clear())
afterEach(()=>vi.restoreAllMocks())

it.each(['en','hi-en','kn','hi'] as const)('stores only the explicit enabled language %s', language=>{
  expect(readLanguagePreference()).toEqual({kind:'empty'})
  expect(rememberLanguage(language)).toEqual({kind:'saved',language})
  expect(Object.entries(localStorage)).toEqual([[key,language]])
  expect(readLanguagePreference()).toEqual({kind:'saved',language})
})
it.each(['', 'ta', 'bn', 'KN', 'kn-IN', ' kn ', '__proto__', '{"language":"kn","question":"synthetic"}', 'x'.repeat(2000)])('ignores unavailable or malformed preferences: %s', value=>{
  localStorage.setItem(key,value)
  const write=vi.spyOn(Storage.prototype,'setItem')
  const remove=vi.spyOn(Storage.prototype,'removeItem')
  expect(readLanguagePreference()).toEqual({kind:'invalid'})
  expect(rememberLanguage(value as Language)).toEqual({kind:'save_failed'})
  expect(write).not.toHaveBeenCalled();expect(remove).not.toHaveBeenCalled()
})
it('removes only its own preference, including an invalid value',()=>{
  localStorage.setItem('unrelated.setting','leave alone');localStorage.setItem(key,'retired-locale')
  expect(forgetLanguage()).toEqual({kind:'forgotten'})
  expect(Object.entries(localStorage)).toEqual([['unrelated.setting','leave alone']])
})
it('handles a denied storage getter without throwing or claiming success',()=>{
  vi.spyOn(window,'localStorage','get').mockImplementation(()=>{throw new DOMException('Blocked','SecurityError')})
  expect(readLanguagePreference()).toEqual({kind:'unavailable'})
  expect(rememberLanguage('kn')).toEqual({kind:'save_failed'})
  expect(forgetLanguage()).toEqual({kind:'forget_failed'})
})
it('reports read failure, including after a write or removal',()=>{
  vi.spyOn(Storage.prototype,'getItem').mockImplementation(()=>{throw new Error('Denied')})
  expect(readLanguagePreference()).toEqual({kind:'unavailable'})
  expect(rememberLanguage('en')).toEqual({kind:'save_failed'})
  expect(forgetLanguage()).toEqual({kind:'forget_failed'})
})
it('reports a quota error without replacing the previous choice',()=>{
  localStorage.setItem(key,'hi-en')
  vi.spyOn(Storage.prototype,'setItem').mockImplementation(()=>{throw new DOMException('Full','QuotaExceededError')})
  expect(rememberLanguage('kn')).toEqual({kind:'save_failed'})
  expect(readLanguagePreference()).toEqual({kind:'saved',language:'hi-en'})
})
it('reports failed deletion and allows retry',()=>{
  rememberLanguage('kn')
  const remove=vi.spyOn(Storage.prototype,'removeItem').mockImplementation(()=>{throw new Error('Blocked')})
  expect(forgetLanguage()).toEqual({kind:'forget_failed'})
  expect(readLanguagePreference()).toEqual({kind:'saved',language:'kn'})
  remove.mockRestore()
  expect(forgetLanguage()).toEqual({kind:'forgotten'})
})
it('does not report success if writes or removals silently have no effect',()=>{
  localStorage.setItem(key,'en')
  vi.spyOn(Storage.prototype,'setItem').mockImplementation(()=>{})
  vi.spyOn(Storage.prototype,'removeItem').mockImplementation(()=>{})
  expect(rememberLanguage('kn')).toEqual({kind:'save_failed'})
  expect(forgetLanguage()).toEqual({kind:'forget_failed'})
})
