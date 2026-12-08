import {test,expect} from '@playwright/test'
for(const width of [1440,390])test(`chat publica arquivo, acompanha e restaura histórico ${width}`,async({page})=>{
 await page.setViewportSize({width,height:1000})
 let sent:any=null,created=false,phase='queued'
 const chat=()=>({id:'c1',title:'Publicação de GTA',messages:sent?[{id:'j1',text:sent.text,state:phase==='queued'?'queued':'succeeded',stage:phase==='queued'?'queued':'published',error:'',publish:true,created_at:'2026-12-08T12:00:00Z',result:phase==='queued'?{}:{rights_confirmed:true,editorial:{title:'Clipe de GTA #Shorts',description:'Descrição profissional com créditos #GTA #Shorts',engine:'alibaba'},preview_url:'/api/reshare48/jobs/render/preview',receipt:{url:'https://www.youtube.com/shorts/abcdefghijk',published_confirmed:true}}}]:[]})
 await page.route('**/api/**',async route=>{const path=new URL(route.request().url()).pathname;let body:any={}
 if(path.endsWith('/publish-chat/status'))body={youtube:{configured:true,channel_name:'Amigo dos amigos'},ai:{alibaba_available:true},can_publish:true,platforms:[{id:'youtube',name:'YouTube Shorts',available:true},{id:'instagram',name:'Instagram',available:false},{id:'facebook',name:'Facebook',available:false},{id:'tiktok',name:'TikTok',available:false}]}
 else if(path.endsWith('/publish-chat/conversations')){if(route.request().method()==='POST'){created=true;body=chat()}else body=created?[{id:'c1',title:'Publicação de GTA'}]:[]}
 else if(path.endsWith('/sources'))body={id:'s1'}
 else if(path.endsWith('/messages')){sent=route.request().postDataJSON();body=chat();setTimeout(()=>{phase='published'},100)}
 else if(path.endsWith('/conversations/c1'))body=chat()
 else if(path.endsWith('/preview'))return route.fulfill({status:404,body:''})
 await route.fulfill({json:body})})
 await page.route('**/publishing-harness',route=>route.fulfill({contentType:'text/html',body:`<div id="root"></div><script type="module">import RefreshRuntime from '/@react-refresh';RefreshRuntime.injectIntoGlobalHook(window);window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;</script><script type="module">import React from '/node_modules/.vite/deps/react.js';import ReactDOM from '/node_modules/.vite/deps/react-dom_client.js';import{PublishingChat}from'/src/PublishingChat.tsx';import'/src/styles.css';ReactDOM.createRoot(document.getElementById('root')).render(React.createElement(PublishingChat,{user:{id:'u1',name:'Admin',role:'admin'}}));</script>`}))
 await page.goto('/publishing-harness')
 await page.getByRole('textbox',{name:'Pedido de publicação'}).fill('Publique este clipe de GTA no YouTube Shorts')
 await page.getByLabel('Anexar vídeo ao chat').setInputFiles({name:'gta.mp4',mimeType:'video/mp4',buffer:Buffer.from('synthetic UI fixture')})
 await expect(page.getByRole('button',{name:'Enviar e publicar'})).toBeDisabled()
 await page.getByRole('checkbox').check()
 await page.getByRole('button',{name:'Enviar e publicar'}).click()
 await expect(page.getByRole('status')).toContainText('Pedido recebido')
 await expect(page.getByRole('link',{name:'Assistir ao Short'})).toHaveAttribute('href','https://www.youtube.com/shorts/abcdefghijk',{timeout:10000})
 expect(sent.targets).toEqual(['youtube']);expect(sent.rights_confirmed).toBe(true);expect(sent.source_id).toBe('s1')
 await page.reload()
 await expect(page.getByRole('link',{name:'Assistir ao Short'})).toBeVisible()
 await page.getByRole('textbox',{name:'Pedido de publicação'}).fill('Publique esse vídeo com os mesmos créditos')
 await expect(page.getByRole('button',{name:'Enviar e publicar'})).toBeEnabled()
 await expect(page.getByRole('checkbox')).toBeChecked()
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true)
 await page.screenshot({path:`/artifacts/publishing-chat-${width}.png`,fullPage:true})
})

test('não anuncia conexão de Instagram nem publica sem destino disponível',async({page})=>{
 await page.route('**/api/**',async route=>{const path=new URL(route.request().url()).pathname;await route.fulfill({json:path.endsWith('/status')?{youtube:{configured:false,channel_name:'Amigo dos amigos'},ai:{alibaba_available:true},can_publish:true,platforms:[{id:'youtube',name:'YouTube Shorts',available:false},{id:'instagram',name:'Instagram',available:false},{id:'facebook',name:'Facebook',available:false},{id:'tiktok',name:'TikTok',available:false}]}:[]})})
 await page.route('**/publishing-disabled',route=>route.fulfill({contentType:'text/html',body:`<div id="root"></div><script type="module">import RefreshRuntime from '/@react-refresh';RefreshRuntime.injectIntoGlobalHook(window);window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;</script><script type="module">import React from '/node_modules/.vite/deps/react.js';import ReactDOM from '/node_modules/.vite/deps/react-dom_client.js';import{PublishingChat}from'/src/PublishingChat.tsx';ReactDOM.createRoot(document.getElementById('root')).render(React.createElement(PublishingChat,{user:{id:'u1',name:'Admin',role:'admin'}}));</script>`}))
 await page.goto('/publishing-disabled')
 await expect(page.getByText('Conexão para publicação pendente',{exact:true})).toHaveCount(4)
 await page.getByRole('textbox',{name:'Pedido de publicação'}).fill('Prepare uma prévia deste vídeo')
 await page.getByRole('checkbox').check()
 await expect(page.getByRole('button',{name:'Enviar e publicar'})).toBeDisabled()
 await page.getByRole('combobox',{name:'Ação de publicação'}).selectOption('prepare')
 await expect(page.getByRole('button',{name:'Preparar prévia'})).toBeEnabled()
})
