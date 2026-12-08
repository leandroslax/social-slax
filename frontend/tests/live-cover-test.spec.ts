import{test,expect}from'@playwright/test'
test('capa real com política publicada',async({page,request})=>{
 const response=await request.get('https://social.slax.com.br/');expect(response.status()).toBe(200)
 const csp=response.headers()['content-security-policy'];expect(csp).toContain('https://i.ytimg.com')
 await page.route('**/production-csp-check',r=>r.fulfill({headers:{'Content-Security-Policy':csp},contentType:'text/html',body:'<html lang="pt-BR"><body><h1>Validação da capa real YouTube</h1><img id="cover" alt="Capa real retornada pelo YouTube" src="https://i.ytimg.com/vi/mHUYCGl8h-g/hqdefault.jpg"></body></html>'}))
 await page.goto('/production-csp-check')
 await expect.poll(()=>page.locator('#cover').evaluate((img:HTMLImageElement)=>img.naturalWidth),{timeout:20000}).toBeGreaterThan(100)
 await page.screenshot({path:'/artifacts/live-cover.png',fullPage:true})
})
