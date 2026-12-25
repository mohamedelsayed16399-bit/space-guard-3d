import sys, asyncio
from playwright.async_api import async_playwright
# usage: shot.py <url> <prefix> [wait_s]
async def main():
    url, prefix = sys.argv[1], sys.argv[2]
    wait = float(sys.argv[3]) if len(sys.argv)>3 else 6
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/home/hatch/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome', args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        pg = await b.new_page(viewport={'width':390,'height':844}, device_scale_factor=1, is_mobile=True, has_touch=True)
        errs=[]
        pg.on('console', lambda m: errs.append(m.type+': '+m.text) if m.type in ('error','warning') else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: '+str(e)))
        await pg.goto(url, wait_until='domcontentloaded', timeout=150000)
        await pg.wait_for_timeout(int(wait*1000))
        go = await pg.evaluate("()=>{const g=document.getElementById('go');return g?g.textContent+'|disabled='+g.disabled:'no-go'}")
        print('GO:', go)
        await pg.screenshot(path=prefix+'-menu.png',timeout=90000)
        # start game if possible
        started = await pg.evaluate("()=>{const g=document.getElementById('go');if(g&&!g.disabled){g.click();return true}return false}")
        print('started:', started)
        if started:
            await pg.wait_for_timeout(3500)
            # move a bit via G.move if available
            await pg.evaluate("()=>{if(window.G&&G.move)G.move(0.6,-0.8)}")
            await pg.wait_for_timeout(2500)
            await pg.screenshot(path=prefix+'-play.png',timeout=90000)
            info = await pg.evaluate("()=>window.G?G.info():'no G'")
            print('INFO:', info)
        print('ERRORS:', errs[:20])
        await b.close()
asyncio.run(main())
