import {test,expect} from '@playwright/test'
for(const width of [1440,390])test(`cadastro público aguarda confirmação ${width}`,async({page})=>{
 await page.setViewportSize({width,height:1000});let registrations=0
 await page.route('**/api/**',async route=>{const path=new URL(route.request().url()).pathname;let json:any={};let status=200
 if(path.endsWith('/auth/me')){status=401;json={detail:'Entre para continuar.'}}
 else if(path.endsWith('/auth/bootstrap'))json={required:false}
 else if(path.endsWith('/auth/registration'))json={enabled:true,email_confirmation_required:true}
 else if(path.endsWith('/auth/register')){registrations++;expect(route.request().postDataJSON().email).toBe('new@example.com');json={message:'Confira seu e-mail',email_confirmation_required:true}}
 else if(path.endsWith('/auth/resend-confirmation'))json={message:'Confira seu e-mail'}
 await route.fulfill({status,json})})
 await page.goto('/')
 await page.getByRole('button',{name:'Criar conta',exact:true}).click()
 await page.getByLabel('Seu nome',{exact:true}).fill('Pessoa de teste')
 await page.getByRole('textbox',{name:'E-mail',exact:true}).fill('new@example.com')
 await page.locator('input[autocomplete="new-password"]').nth(0).fill('synthetic-password-123')
 await page.locator('input[autocomplete="new-password"]').nth(1).fill('synthetic-password-123')
 await page.getByRole('button',{name:'Criar perfil e receber confirmação'}).click()
 await expect(page.getByRole('heading',{name:'Confira seu e-mail.'})).toBeVisible()
 expect(registrations).toBe(1)
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true)
 await page.screenshot({path:`/artifacts/registration-${width}.png`,fullPage:true})
})

test('link não ativa por GET e confirmação aguarda perfil pronto',async({page})=>{
 const token='t'.repeat(64);let confirmed=0
 await page.route('**/api/**',async route=>{const path=new URL(route.request().url()).pathname
 if(path.endsWith('/confirm-email')){confirmed++;expect(route.request().postDataJSON().token).toBe(token);return route.fulfill({json:{status:'provisioning'}})}
 if(path.endsWith('/confirmation-status'))return route.fulfill({json:{status:'active'}})
 return route.fulfill({json:{}})})
 await page.goto('/#confirmar-cadastro='+token)
 await expect(page.getByRole('button',{name:'Confirmar cadastro',exact:true})).toBeVisible()
 expect(confirmed).toBe(0);expect(page.url()).not.toContain(token)
 await page.getByRole('button',{name:'Confirmar cadastro',exact:true}).click()
 await expect(page.getByRole('heading',{name:'Preparando seu perfil.'})).toBeVisible()
 await expect(page.getByRole('heading',{name:'Cadastro confirmado.'})).toBeVisible({timeout:10000})
 expect(confirmed).toBe(1)
})

test('compartilhamento começa desligado e depende do proprietário',async({page})=>{
 let shared=false,invite:any=null
 await page.route('**/api/**',async route=>{const path=new URL(route.request().url()).pathname;let json:any={}
 if(path.endsWith('/workspaces'))json={enabled:true,active_id:'w1',items:[{id:'w1',name:'Meu perfil',kind:shared?'shared':'private',role:'owner'}],invitations:[]}
 else if(path.endsWith('/members'))json={kind:shared?'shared':'private',can_manage:shared,can_share:true,items:[{id:'u1',name:'Owner',email:'owner@example.com',role:'owner'}]}
 else if(path.endsWith('/sharing')){expect(route.request().postDataJSON()).toEqual({enabled:true});shared=true;json={kind:'shared'}}
 else if(path.endsWith('/invitations')){if(route.request().method()==='POST'){invite=route.request().postDataJSON();json={id:'i1'}}else json=[]}
 await route.fulfill({json})})
 await page.route('**/sharing-harness',route=>route.fulfill({contentType:'text/html',body:`<div id="root"></div><script type="module">import RefreshRuntime from '/@react-refresh';RefreshRuntime.injectIntoGlobalHook(window);window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;</script><script type="module">import React from '/node_modules/.vite/deps/react.js';import ReactDOM from '/node_modules/.vite/deps/react-dom_client.js';import {WorkspaceAccess} from '/src/Workspaces.tsx';import '/src/styles.css';ReactDOM.createRoot(document.getElementById('root')).render(React.createElement(WorkspaceAccess));</script>`}))
 await page.goto('/sharing-harness')
 await expect(page.getByRole('button',{name:'Compartilhar este perfil'})).toBeVisible()
 await expect(page.getByRole('textbox',{name:'E-mail da pessoa'})).toHaveCount(0)
 await page.getByRole('button',{name:'Compartilhar este perfil'}).click()
 await expect(page.getByRole('textbox',{name:'E-mail da pessoa'})).toBeVisible()
 await page.getByRole('textbox',{name:'E-mail da pessoa'}).fill('person@example.com')
 await page.getByRole('button',{name:'Criar convite para este perfil'}).click()
 await expect.poll(()=>invite?.email).toBe('person@example.com')
 expect(invite.role).toBe('admin')
})
