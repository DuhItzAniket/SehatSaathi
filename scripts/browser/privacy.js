// Isolated Playwright CLI rehearsal. All inputs are synthetic; tokens never leave memory.
async page => {
  const origin = new URL(page.url())
  if (origin.protocol !== 'http:' || !['127.0.0.1','localhost'].includes(origin.hostname)) throw new Error('Loopback demo required')
  const check=(ok,message)=>{if(!ok)throw new Error(message)}
  await page.context().setOffline(false)
  // Install before app timers are created; mixing real and virtual timers is invalid.
  await page.clock.install()
  await page.goto(origin.origin)
  await page.getByRole('combobox').selectOption('en')
  await page.getByRole('button',{name:'Remember this language',exact:true}).click()
  const input=page.getByRole('textbox',{name:'Or type your question'})
  async function hospital() {
    await input.fill('Hospitals near me')
    await page.getByRole('button',{name:'Send',exact:true}).click()
    await page.getByRole('link',{name:'Open hospital search',exact:true}).waitFor()
  }
  const sessionReady=page.waitForResponse(r=>r.url()===origin.origin+'/api/sessions' && r.request().method()==='POST')
  await hospital()
  const session=await (await sessionReady).json()
  await page.getByRole('textbox',{name:'Town or village (optional)'}).fill('Synthetic private place')
  await input.fill('Synthetic private draft')
  const deleted=page.waitForResponse(r=>r.request().method()==='DELETE' && r.url().startsWith(origin.origin+'/api/sessions/'))
  await page.getByRole('button',{name:'Clear and start again'}).last().click()
  check((await deleted).status()===204,'Server did not acknowledge Clear')
  check(await page.getByRole('article').count()===0 && await input.inputValue()==='', 'Clear retained conversation')
  check(await page.getByRole('textbox',{name:'Town or village (optional)'}).count()===0,'Clear retained place')
  const stale=await page.request.post(origin.origin+'/api/turns',{headers:{Authorization:'Bearer '+session.ownership_token},data:{
    request_id:crypto.randomUUID(),turn_id:crypto.randomUUID(),session_id:session.session_id,response_language:'en',text:'Synthetic stale request'}})
  check([401,403,404,410].includes(stale.status()),'Cleared session remained usable')
  const storage=await page.evaluate(()=>({local:Object.values(localStorage),session:Object.keys(sessionStorage)}))
  check(storage.local.length===1 && storage.local[0]==='en' && storage.session.length===0,'Unexpected browser persistence')
  await hospital()
  await page.reload()
  check(await page.getByRole('article').count()===0 && await input.inputValue()==='','Reload restored old conversation')
  await hospital()
  await page.goto('about:blank')
  await page.goBack()
  await input.waitFor()
  check(await page.getByRole('article').count()===0 && await input.inputValue()==='','Back restored old conversation')
  await hospital()
  await input.fill('Synthetic idle draft')
  await page.clock.fastForward(30*60*1000+1000)
  check(await page.getByRole('article').count()===0 && await input.inputValue()==='','Idle expiry retained conversation')
  check(await page.getByRole('combobox').inputValue()==='en','Idle expiry changed language')
  return {synthetic:true,clearAcknowledged:true,clearedSessionRejected:true,onlyLocaleStored:true,reloadClean:true,backClean:true,idleClockAdvancedMs:1801000,idleCleared:true}
}
