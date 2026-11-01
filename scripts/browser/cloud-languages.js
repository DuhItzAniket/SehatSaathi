async page => {
  const results=[]
  for (const [language,question] of [['hi','मेरे पास अस्पताल'],['kn','ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆ']]) {
    await page.goto('http://127.0.0.1:8787/')
    await page.setViewportSize({width:360,height:800})
    await page.getByRole('combobox').selectOption(language)
    await page.locator('.voice-orb').click()
    const dialog=page.getByRole('dialog')
    await dialog.locator('.disclosure').filter({hasText:'Groq'}).waitFor()
    if(!(await dialog.innerText()).includes('3.5')) throw new Error('Missing automatic-pause notice')
    await page.screenshot({path:'output/playwright/cloud-'+language+'.png'})
    await page.keyboard.press('Escape')
    await page.locator('#question').fill(question)
    await page.locator('.composer button[type=submit]').click()
    await page.getByRole('article').waitFor()
    const map=page.locator('a[href*="google.com/maps"]')
    await map.waitFor()
    const width=await page.evaluate(()=>({viewport:innerWidth,document:document.documentElement.scrollWidth}))
    if(width.document>width.viewport) throw new Error('Horizontal overflow')
    results.push({language,localizedCloudNotice:true,hospitalAction:true,width})
  }
  return {syntheticTypedNavigation:true,audioUploaded:false,results}
}
