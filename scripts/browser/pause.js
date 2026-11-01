// Use an isolated browser configured with generated speech plus trailing silence.
// Open the voice consent panel first. Never run this against a real microphone.
async page => {
  if (!['127.0.0.1','localhost'].includes(new URL(page.url()).hostname)) throw new Error('Loopback required')
  let uploads=0, turns=0, uploadAt=0
  const listener=request=>{
    if(request.method()==='POST' && new URL(request.url()).pathname==='/api/transcriptions') {uploads++;uploadAt=Date.now()}
    if(request.method()==='POST' && new URL(request.url()).pathname==='/api/turns') turns++
  }
  page.on('request',listener)
  const started=Date.now()
  try {
    await page.getByRole('button',{name:'I agree — start recording',exact:true}).click()
    const review=page.getByRole('textbox',{name:'Check your words',exact:true})
    await review.waitFor({timeout:25000})
    if(uploads!==1 || turns!==0) throw new Error('Auto-stop must upload once and never send the question')
    if(!(await review.inputValue()).toLowerCase().includes('how does this app work')) throw new Error('Unexpected synthetic transcript')
    const autoStopMs=uploadAt-started
    if(autoStopMs<5000 || autoStopMs>20000) throw new Error('Unexpected stop time for the generated clip')
    await page.getByRole('button',{name:'Send and get answer',exact:true}).click()
    await page.getByRole('article').waitFor()
    if(turns!==1) throw new Error('Manual confirmation did not send exactly once')
    return {synthetic:true,autoStopMs,uploads,turnsAfterConfirmation:turns,manualStopClicked:false}
  } finally {page.off('request',listener)}
}
