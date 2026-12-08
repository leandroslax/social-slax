import {test,expect} from '@playwright/test'
for(const width of [1440,390])test(`curadoria e descrição sem publicação ${width}`,async({page})=>{
 await page.setViewportSize({width,height:1000})
 const keyErrors:string[]=[];page.on('console',m=>{if(m.type()==='error'&&/same key|unique.*key/.test(m.text()))keyErrors.push(m.text())})
 const requests:{path:string;method:string;data:any}[]=[]
 let candidates:any[]=[],source={id:'s1',title:'Vídeo autorizado para teste',author:'@autor_original',url:'https://www.instagram.com/reel/Teste123/',caption:'Moradores cuidam de um jardim comunitário.',evidence:'Documento sintético apenas para teste.',license:'autorização escrita',rights_class:'authorized',rights_status:'pending',duration:5,width:1080,height:1920,sha256:'a'.repeat(64),bytes:500,mode:'real',created_at:'2026-12-07T12:00:00Z'}
 await page.route('**/api/**',async route=>{
  const path=new URL(route.request().url()).pathname.replace('/api',''),method=route.request().method();const data=['POST','PATCH'].includes(method)?route.request().postDataJSON():null;requests.push({path,method,data});let body:any=[]
  if(path==='/pro/status')body={available:false,youtube_read_authorized:false}
  else if(path==='/viral47/candidates'&&method==='POST'){const row={id:'v1',platform:'tiktok',...data,mode:'manual',hashtags:[],audio:{name:'',creator:''},origin:'third_party',analysis:{score:0,band:'insufficient_data',confidence:0,insufficient:true,components:{}}};candidates=[row];body=row}
  else if(path==='/viral47/candidates')body={candidates}
  else if(path==='/viral47/candidates/v1')body={rights:[],recommendations:[]}
  else if(path==='/reshare48/sources')body={sources:[source]}
  else if(path==='/reshare48/jobs')body={jobs:[]}
  else if(path==='/reshare48/sources/s1/rights'){source={...source,...data};body=source}
  else if(path==='/editor-chat/status')body={alibaba_available:true}
  else if(path==='/editor-chat/conversations')body={id:'c1',version:1,turns:[]}
  else if(path==='/editor-chat/conversations/c1/messages')body={id:'c1',version:2,turns:[{proposal:{body:'Um jardim reúne a comunidade. #comunidade <img src=x onerror="window.injected=true">'}}]}
  await route.fulfill({json:body})
 })
 await page.route('**/curation-harness',r=>r.fulfill({contentType:'text/html',body:`<div id="root"></div><script type="module">import RefreshRuntime from '/@react-refresh';RefreshRuntime.injectIntoGlobalHook(window);window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;</script><script type="module">import React from '/node_modules/.vite/deps/react.js';import ReactDOM from '/node_modules/.vite/deps/react-dom_client.js';import{ViralRadar}from'/src/ViralRadar.tsx';import{ResharePanel}from'/src/ResharePanel.tsx';import '/src/styles.css';ReactDOM.createRoot(document.getElementById('root')).render(React.createElement(React.Fragment,null,React.createElement(ViralRadar,{admin:true}),React.createElement(ResharePanel,{admin:true})));</script>`}))
 await page.goto('/curation-harness')
 await page.getByLabel('Link original do vídeo',{exact:true}).fill('https://www.tiktok.com/@autor/video/123456789')
 await page.getByLabel('Autor ou perfil original',{exact:true}).fill('@autor')
 await page.getByLabel('Descrição e contexto que você verificou',{exact:true}).fill('Jardim comunitário mantido por moradores.')
 await page.getByRole('button',{name:'Registrar candidato',exact:true}).click()
 await expect(page.getByRole('link',{name:'Abrir vídeo original',exact:true})).toHaveAttribute('href','https://www.tiktok.com/@autor/video/123456789')
 await expect(page.getByText('A busca automática nas três redes ainda não está conectada')).toBeVisible()
 await expect(page.getByLabel('Tipo de processamento')).toHaveValue('watermark_only')
 await page.getByRole('button',{name:'Sugerir descrição com Alibaba',exact:true}).click()
 await expect(page.getByLabel('Descrição para revisão',{exact:true})).toHaveValue(/Créditos: @autor_original — https:\/\/www.instagram.com\/reel\/Teste123\//)
 expect(await page.evaluate(()=>Boolean((window as any).injected))).toBe(false)
 await page.getByLabel('Estado dos direitos',{exact:true}).selectOption('confirmed')
 await page.getByRole('button',{name:'Salvar revisão de direitos',exact:true}).click()
 await expect(page.getByText('Revisão dos direitos registrada. Esta ação não publica o vídeo.')).toBeVisible()
 expect(requests.find(r=>r.path.endsWith('/messages'))?.data.engine).toBe('alibaba')
 expect(requests.some(r=>/\/(approve|export|publish|queue)$/.test(r.path))).toBe(false)
 expect(requests.some(r=>r.path.includes('/seed'))).toBe(false)
 await expect(page.getByRole('heading',{name:'Revisar direitos do arquivo enviado',exact:true})).toHaveCount(1)
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true)
 await expect(page.getByText('Agente de descoberta — links e métricas oficiais',{exact:true})).toBeVisible()
 expect(keyErrors).toEqual([])
 await page.screenshot({path:`/artifacts/curation-${width}.png`,fullPage:true})
})
