import{test,expect}from'@playwright/test'
for(const width of [1440,390])test(`capas oficiais e importação ${width}`,async({page})=>{
 await page.setViewportSize({width,height:1000})
 let imported=0
 await page.route('https://i.ytimg.com/**',r=>r.abort())
 await page.route('**/api/**',async r=>{const p=new URL(r.request().url()).pathname;let body:any=[];
 if(p.endsWith('/pro/status'))body={available:true,youtube_read_authorized:true}
 else if(p.endsWith('/pro/topics'))body=[{id:'t1',name:'Ciência',enabled:true}]
 else if(p.endsWith('/discoveries'))body=[{id:'d1',provider:'youtube',metadata:{title:'Descoberta científica <script>',url:'https://www.youtube.com/watch?v=abcdefghijk',thumbnail_url:'https://i.ytimg.com/vi/abcdefghijk/hqdefault.jpg',author:'Canal de ciência',published_at:null,metrics:{views:1234,likes:null,comments:10}}}]
 else if(p.endsWith('/import')){imported++;body={id:'v1'}}
 await r.fulfill({json:body})})
 await page.route('**/discovery-harness',r=>r.fulfill({contentType:'text/html',body:`<div id="root"></div><script type="module">import RefreshRuntime from '/@react-refresh';RefreshRuntime.injectIntoGlobalHook(window);window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;</script><script type="module">import React from '/node_modules/.vite/deps/react.js';import ReactDOM from '/node_modules/.vite/deps/react-dom_client.js';import{DiscoveryAgent}from'/src/DiscoveryAgent.tsx';import'/src/styles.css';ReactDOM.createRoot(document.getElementById('root')).render(React.createElement(DiscoveryAgent));</script>`}))
 await page.goto('/discovery-harness')
 await expect(page.getByRole('combobox',{name:'Assunto para descobrir vídeos'})).toHaveValue('t1')
 await expect(page.locator('.viral-video-card')).toHaveCount(1)
 await expect(page.getByText('Capa indisponível',{exact:true})).toBeVisible()
 await expect(page.getByRole('link',{name:'Descoberta científica <script>'})).toHaveAttribute('href','https://www.youtube.com/watch?v=abcdefghijk')
 await page.getByRole('button',{name:'Adicionar à curadoria'}).click()
 await expect(page.getByRole('status')).toContainText('autorização de uso continua pendente')
 expect(imported).toBe(1)
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true)
 await page.screenshot({path:`/artifacts/discovery-${width}.png`,fullPage:true})
})


test('política real permite a capa do YouTube e bloqueia outros domínios',async({page})=>{
 const{readFileSync}=await import('node:fs')
 const config=readFileSync('nginx.conf','utf8')
 const csp=config.match(/add_header Content-Security-Policy "([^"]+)"/)![1]
 expect(csp).toContain("img-src 'self' data: https://i.ytimg.com;")
 let allowed=0,unexpected=0
 await page.route('https://i.ytimg.com/**',async r=>{allowed++;await r.fulfill({contentType:'image/png',body:Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aM1sAAAAASUVORK5CYII=','base64')})})
 await page.route('https://unapproved.example/**',r=>{unexpected++;return r.abort()})
 await page.route('**/cover-policy-check',r=>r.fulfill({headers:{'Content-Security-Policy':csp},contentType:'text/html',body:'<img id="cover" src="https://i.ytimg.com/vi/abcdefghijk/hqdefault.jpg"><img src="https://unapproved.example/cover.png">'}))
 await page.goto('/cover-policy-check')
 await expect.poll(()=>page.locator('#cover').evaluate((img:HTMLImageElement)=>img.naturalWidth)).toBe(1)
 expect(allowed).toBe(1);expect(unexpected).toBe(0)
})
