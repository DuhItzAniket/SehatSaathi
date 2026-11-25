// Synthetic transcripts and accelerated local playback; real application/backend rules.
async page => {
  if(new URL(page.url()).hostname!=='127.0.0.1')throw new Error('Loopback required')
  const words=['I have fever','find a hospital','Bengaluru','no','near me','yes','government schemes','one','one','yes','two']
  let transcripts=0,chatTurns=0,mapUrl='',facts=[]
  await page.addInitScript(()=>{
    window.SpeechSynthesisUtterance=class {constructor(text){this.text=text}}
    const voice={name:'Synthetic voice',lang:'en-IN',localService:true,default:true,voiceURI:'synthetic'}
    Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{getVoices:()=>[voice],addEventListener:()=>{},removeEventListener:()=>{},cancel:()=>{},speak:utterance=>setTimeout(()=>utterance.onend?.(),5)}})
  })
  await page.route('**/api/transcriptions',async route=>{
    const headers=route.request().headers(),text=words.shift();if(!text){await route.abort();throw new Error('Unexpected recording')}
    transcripts++
    await route.fulfill({json:{request_id:headers['x-attempt-id'],session_id:headers['x-session-id'],text,language:'en',confidence:null,requires_confirmation:true}})
  })
  await page.route('https://www.google.com/maps/**',async route=>{mapUrl=route.request().url();await route.fulfill({contentType:'text/html',body:'<p>Synthetic Maps destination</p>'})})
  const requests=request=>{if(request.url().endsWith('/api/turns')&&request.method()==='POST')chatTurns++;if(request.url().endsWith('/screen')&&request.method()==='POST')facts.push(request.postDataJSON().facts)}
  page.on('request',requests)
  const begin=async()=>{await page.getByRole('button',{name:'Tap to speak',exact:true}).click();await page.getByRole('button',{name:'I agree — start recording',exact:true}).click()}
  const speak=async()=>{
    await page.locator('.state-recording').waitFor({timeout:15000})
    await page.waitForTimeout(350) // One recorder chunk for the deliberately synthetic upload.
    await page.getByRole('button',{name:'Stop recording',exact:true}).first().click()
    await page.locator('.state-recording').waitFor({state:'hidden',timeout:5000})
  }
  try{
    await page.reload();await begin()
    for(let i=0;i<6;i++)await speak()
    await page.waitForURL('https://www.google.com/maps/**')
    if(!mapUrl.includes('hospitals+near+me')||chatTurns!==2)throw new Error('Place/confirmation leaked into chat or wrong map')
    await page.goto('http://127.0.0.1:8787/');await begin()
    for(let i=0;i<5;i++)await speak()
    await page.getByRole('heading',{name:'Your check',exact:true}).waitFor({timeout:15000})
    await page.getByRole('button',{name:'End voice conversation',exact:true}).click()
    const finalFacts=facts.at(-1)
    if(finalFacts?.delivery_state!=='IN-UP'||finalFacts?.pregnancy_delivery!==true||finalFacts?.delivery_facility!=='government_phc'||chatTurns!==2)throw new Error(JSON.stringify({facts,chatTurns}))
    return {syntheticTranscripts:true,acceleratedPlayback:true,transcripts,chatTurns,mapUrl,finalFacts}
  }finally{await page.getByRole('button',{name:'End voice conversation',exact:true}).click({timeout:1000}).catch(()=>{});page.off('request',requests);await page.unroute('**/api/transcriptions');await page.unroute('https://www.google.com/maps/**')}
}
