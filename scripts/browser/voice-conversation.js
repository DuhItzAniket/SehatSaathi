// Synthetic microphone only. Open the English consent panel before running.
async page => {
  if(new URL(page.url()).hostname!=='127.0.0.1')throw new Error('Loopback required')
  let uploads=0,turns=0
  const requests=request=>{const path=new URL(request.url()).pathname;if(request.method()==='POST'&&path==='/api/transcriptions')uploads++;if(request.method()==='POST'&&path==='/api/turns')turns++}
  page.on('request',requests)
  await page.evaluate(()=>{window.__voiceStarts=0;window.__voiceOverlap=false;const original=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);navigator.mediaDevices.getUserMedia=constraints=>{window.__voiceStarts++;if(document.querySelector('.state-speaking'))window.__voiceOverlap=true;return original(constraints)}})
  try {
    await page.getByRole('button',{name:'I agree — start recording',exact:true}).click()
    await page.getByRole('article').waitFor({timeout:35000})
    await page.waitForFunction(()=>window.__voiceStarts===2,{},{timeout:120000})
    await page.getByRole('button',{name:'End voice conversation',exact:true}).click()
    const state=await page.evaluate(()=>({microphoneStarts:window.__voiceStarts,overlap:window.__voiceOverlap}))
    if(uploads!==1||turns!==1||state.overlap)throw new Error(JSON.stringify({uploads,turns,...state}))
    return {synthetic:true,uploads,turns,...state,ended:true}
  } finally {page.off('request',requests);await page.getByRole('button',{name:'End voice conversation',exact:true}).click({timeout:1000}).catch(()=>{})}
}
