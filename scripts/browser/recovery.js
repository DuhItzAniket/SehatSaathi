// Run in an isolated Playwright CLI browser on the loopback demo with --filename.
// Only synthetic questions; this file never prints sessions or request payloads.
async page => {
  const origin = new URL(page.url())
  if (origin.protocol !== 'http:' || !['127.0.0.1','localhost'].includes(origin.hostname)) throw new Error('Loopback demo required')
  const check = (ok, message) => { if (!ok) throw new Error(message) }
  await page.context().setOffline(false)
  await page.goto(origin.origin)
  await page.getByRole('combobox').selectOption('en')
  const input = page.getByRole('textbox', {name:'Or type your question'})
  const send = page.getByRole('button', {name:'Send',exact:true})
  const clear = page.getByRole('button', {name:'Clear and start again'}).last()
  await page.context().setOffline(true)
  await input.fill('Synthetic offline question')
  check(await send.isDisabled(), 'Offline Send must be disabled')
  await page.getByText('You’re offline. You can keep typing and send when connected.').waitFor()
  check(await input.inputValue()==='Synthetic offline question', 'Offline draft lost')
  await page.context().setOffline(false)
  let firstId
  await page.route('**/api/turns', async route => {
    firstId = route.request().postDataJSON().turn_id
    await route.abort('connectionreset')
  }, {times:1})
  await input.fill('Hospitals near me')
  await send.click()
  await page.getByRole('alert').waitFor()
  check(await input.inputValue()==='Hospitals near me', 'Interrupted draft lost')
  let retryId
  await page.route('**/api/turns', async route => {
    retryId = route.request().postDataJSON().turn_id
    await new Promise(resolve=>setTimeout(resolve,1200))
    await route.continue()
  }, {times:1})
  await send.click()
  await page.getByRole('link',{name:'Open hospital search',exact:true}).waitFor()
  check(retryId===firstId, 'Retry identity changed')
  check(await page.getByRole('article').count()===1, 'Retry duplicated a reply')
  check(await input.inputValue()==='', 'Successful typed turn did not clear draft')
  let release, received
  const delayed = new Promise(resolve=>{release=resolve})
  const started = new Promise(resolve=>{received=resolve})
  await page.route('**/api/turns', async route => {
    const response = await route.fetch()
    received()
    await delayed
    try { await route.fulfill({response}) } catch { /* Clear aborts this browser request. */ }
  }, {times:1})
  await input.fill('General information about cough in adults')
  await send.click()
  await started
  await clear.click()
  release()
  await page.waitForTimeout(300)
  check(await page.getByRole('article').count()===0 && await input.inputValue()==='', 'Late reply survived Clear')
  return {synthetic:true, offlineDraft:true, resetDraft:true, delayedRetryMs:1200, retrySameTurn:true, repliesAfterRetry:1, clearedLateReply:true}
}
