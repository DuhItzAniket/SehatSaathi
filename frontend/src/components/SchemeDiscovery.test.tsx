import { act,cleanup,render,screen,waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach,expect,it,vi } from 'vitest'
import { SchemeDiscovery } from './SchemeDiscovery'
import { text } from '../i18n'

afterEach(()=>{cleanup();vi.restoreAllMocks();vi.unstubAllGlobals()})
const evidence=[{source_id:'synthetic',title:'Synthetic source',publisher:'Test',url:'https://nhm.gov.in/synthetic',verified_at:'2026-10-15',section:'Synthetic section',relationship:'supports_answer'}]
function network({delayed=false,fail=false,unavailable=false}={}) {
 const discoveries:any[]=[],screens:any[]=[]
 let release=()=>{},sessions=0
 const fetch=vi.fn(async(path:string,options:RequestInit={})=>{
  if(path==='/api/sessions')return new Response(JSON.stringify({session_id:`synthetic-session-${++sessions}`,ownership_token:'synthetic-token',expires_in_seconds:1800}))
  if(options.method==='DELETE')return new Response(null,{status:204})
  const body=JSON.parse(options.body as string)
  if(path==='/api/schemes/childbirth/discover'){
   discoveries.push(body)
   if(delayed&&discoveries.length===1)await new Promise<void>(done=>{release=done})
   if(fail&&discoveries.length===1)return new Response('{}',{status:503})
   const status=body.location==='other'?'no_coverage':unavailable?'unavailable':'available'
   return new Response(JSON.stringify({request_id:body.request_id,response_language:body.response_language,location:body.location,status,
    items:status==='available'?[{scheme_id:'jsy-up-public-v1',location:'IN-UP',rule_version:'a'.repeat(64),evidence_items:evidence,limitations:['Synthetic limit.']}]:[]}))
  }
  screens.push(body)
  return new Response(JSON.stringify({request_id:body.request_id,response_language:body.response_language,scheme_id:'jsy-up-public-v1',rule_version:'a'.repeat(64),status:'needs_information',display_text:'Synthetic missing facts',missing_fields:[body.facts.pregnancy_delivery===undefined?'pregnancy_delivery':'delivery_facility'],evidence_items:evidence,limitations:['Synthetic limit.'],document_checklist:null,application_guidance:null}))
 })
 vi.stubGlobal('fetch',fetch)
 return {fetch,discoveries,screens,release:()=>release()}
}

it.each(['en','hi-en','kn','hi'] as const)('requires a place and explicit check selection in %s, then resets all facts for another person',async language=>{
 const calls=network();const user=userEvent.setup();const t=text(language)
 render(<SchemeDiscovery language={language} online onClose={()=>{}}/>)
 expect(screen.getByRole('heading',{name:t.schemeState})).toHaveFocus()
 expect(calls.fetch).not.toHaveBeenCalled()
 await user.click(screen.getByRole('button',{name:t.schemeUP}))
 await screen.findByRole('button',{name:t.schemeStart})
 expect(calls.screens).toHaveLength(0)
 expect(calls.discoveries[0].location).toBe('IN-UP')
 expect(calls.discoveries[0]).not.toHaveProperty('facts')
 await user.click(screen.getByRole('button',{name:t.schemeStart}))
 await user.click(await screen.findByRole('button',{name:t.schemeYes}))
 expect(calls.screens.map(body=>body.facts)).toEqual([{delivery_state:'IN-UP'},{delivery_state:'IN-UP',pregnancy_delivery:true}])
 expect(calls.screens[0].session_id).not.toBe(calls.discoveries[0].session_id)
 await user.click(screen.getByRole('button',{name:t.schemeRestart}))
 expect(screen.getByRole('heading',{name:t.schemeState})).toHaveFocus()
 await user.click(screen.getByRole('button',{name:t.schemeUP}))
 await user.click(await screen.findByRole('button',{name:t.schemeStart}))
 await screen.findByRole('button',{name:t.schemeYes})
 expect(calls.screens.at(-1).facts).toEqual({delivery_state:'IN-UP'})
 expect(calls.screens.at(-1).session_id).not.toBe(calls.screens[0].session_id)
})

it.each(['en','hi-en','kn','hi'] as const)('reports missing coverage in %s without screening or asking personal facts',async language=>{
 const calls=network();const user=userEvent.setup();const t=text(language)
 render(<SchemeDiscovery language={language} online onClose={()=>{}}/>)
 await user.click(screen.getByRole('button',{name:t.schemeElsewhere}))
 expect(await screen.findByText(t.schemeNoCoverage)).toBeInTheDocument()
 expect(screen.queryByRole('button',{name:t.schemeStart})).toBeNull()
 expect(screen.queryByRole('button',{name:t.schemeYes})).toBeNull()
 expect(calls.screens).toHaveLength(0)
})

it('not sure sends nothing and allows another place',async()=>{
 const {fetch}=network();const user=userEvent.setup();const t=text('en')
 render(<SchemeDiscovery language="en" online onClose={()=>{}}/>)
 await user.click(screen.getByRole('button',{name:t.schemeUnsure}))
 expect(screen.getByText(t.schemeUnknownBody)).toBeInTheDocument();expect(fetch).not.toHaveBeenCalled()
 await user.click(screen.getByRole('button',{name:t.schemeChangePlace}))
 expect(screen.getByRole('heading',{name:t.schemeState})).toHaveFocus()
})

it('withdraws a check when its current admission is unavailable',async()=>{
 network({unavailable:true});const user=userEvent.setup();const t=text('en')
 render(<SchemeDiscovery language="en" online onClose={()=>{}}/>)
 await user.click(screen.getByRole('button',{name:t.schemeUP}))
 expect(await screen.findByText(t.schemeDiscoveryUnavailable)).toBeInTheDocument()
 expect(screen.queryByRole('button',{name:t.schemeStart})).toBeNull()
 expect(screen.queryByText('Synthetic source')).toBeNull()
})

it('keeps only the selected place for a failed request retry',async()=>{
 const {discoveries}=network({fail:true});const user=userEvent.setup();const t=text('en')
 render(<SchemeDiscovery language="en" online onClose={()=>{}}/>)
 await user.click(screen.getByRole('button',{name:t.schemeUP}));await screen.findByRole('alert')
 await user.click(screen.getByRole('button',{name:t.schemeRetry}));await screen.findByRole('button',{name:t.schemeStart})
 expect(discoveries.map(body=>body.location)).toEqual(['IN-UP','IN-UP'])
})

it.each(['change','unmount','language','offline'])('ignores a late result after %s',async action=>{
 const calls=network({delayed:true});const user=userEvent.setup();const t=text('en')
 const view=render(<SchemeDiscovery key="en" language="en" online onClose={()=>{}}/>)
 await user.click(screen.getByRole('button',{name:t.schemeUP}));await waitFor(()=>expect(calls.discoveries).toHaveLength(1))
 if(action==='change')await user.click(screen.getByRole('button',{name:t.schemeChangePlace}))
 if(action==='unmount')view.unmount()
 if(action==='language')view.rerender(<SchemeDiscovery key="kn" language="kn" online onClose={()=>{}}/>)
 if(action==='offline')view.rerender(<SchemeDiscovery key="en" language="en" online={false} onClose={()=>{}}/>)
 await act(async()=>calls.release())
 expect(screen.queryByRole('button',{name:t.schemeStart})).toBeNull()
 expect(screen.queryByText('Synthetic limit.')).toBeNull()
 expect(calls.screens).toHaveLength(0)
})

it('lets an offline choice retry only after connection returns',async()=>{
 const calls=network();const user=userEvent.setup();const t=text('en')
 const view=render(<SchemeDiscovery language="en" online={false} onClose={()=>{}}/>)
 await user.click(screen.getByRole('button',{name:t.schemeUP}))
 expect(screen.getByRole('button',{name:t.schemeRetry})).toBeDisabled();expect(calls.fetch).not.toHaveBeenCalled()
 view.rerender(<SchemeDiscovery language="en" online onClose={()=>{}}/>)
 await user.click(screen.getByRole('button',{name:t.schemeRetry}));await screen.findByRole('button',{name:t.schemeStart})
 expect(calls.discoveries).toHaveLength(1)
})
