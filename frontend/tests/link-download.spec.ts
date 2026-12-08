import {test,expect} from '@playwright/test'
for (const width of [1440,390]) test(`download por link e bloqueio honesto ${width}`,async({page})=>{
 await page.setViewportSize({width,height:900})
 let calls=0
 await page.route('**/api/**',async route=>{const path=new URL(route.request().url()).pathname;let body:any={};
 if(path.endsWith('/sources/url')){calls++;body={id:'job1',state:'queued',result:{}}}
 if(path.endsWith('/link-downloads'))body={enabled:true,downloads:[{id:'job1',state:'failed',error:'platform_access_restricted',result:{}}]}
 await route.fulfill({json:body})})
 await page.route('**/link-harness',route=>route.fulfill({contentType:'text/html',body:`<div id="root"></div><script type="module">import RefreshRuntime from '/@react-refresh';RefreshRuntime.injectIntoGlobalHook(window);window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;</script><script type="module">import React from '/node_modules/.vite/deps/react.js';import ReactDOM from '/node_modules/.vite/deps/react-dom_client.js';import {LinkDownload} from '/src/LinkDownload.tsx';import '/src/styles.css';ReactDOM.createRoot(document.getElementById('root')).render(React.createElement(LinkDownload));</script>`}))
 await page.goto('/link-harness')
 await page.getByRole('textbox',{name:'Link público do vídeo'}).fill('https://youtu.be/abcdefghijk')
 await page.getByRole('button',{name:'Baixar para revisão'}).click()
 await expect(page.getByRole('status')).toContainText('Na fila')
 await expect(page.getByRole('status')).toContainText('A plataforma bloqueou',{timeout:10000})
 expect(calls).toBe(1)
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true)
})
