import sys, json
from playwright.sync_api import sync_playwright
# usage: shoot.py <url> <prefix>
url, prefix = sys.argv[1], sys.argv[2]
errs = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/home/hatch/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome",
        args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox", "--disable-dev-shm-usage"])
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True,
                    user_agent="Mozilla/5.0 (Linux; Android 14; SM-A165F) AppleWebKit/537.36 Chrome/126 Mobile Safari/537.36")
    pg.on("console", lambda m: errs.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
    pg.on("response", lambda r: errs.append(f"http{r.status}: {r.url}") if r.status >= 400 else None)
    pg.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    pg.goto(url, wait_until="commit", timeout=120000)
    pg.wait_for_function("document.getElementById('go') && !document.getElementById('go').disabled", timeout=120000)
    print("GO enabled:", pg.evaluate("document.getElementById('go').textContent"))
    pg.wait_for_timeout(1200)
    pg.screenshot(path=f"{prefix}-menu.png", timeout=120000)
    pg.evaluate("G.god(); G.start(); document.getElementById('tut').style.display='none'")
    pg.wait_for_timeout(1500)
    # stage a representative fight: several enemy kinds near the player
    pg.evaluate("""() => { G.god();
      ['e1','e2','kam','snp','shd','tur','met','swm'].forEach(t=>G.spawn(t));
      G.step(46,.05); G.move(0.35,-0.5); G.step(10,.05); G.move(0,0); document.getElementById('tut').style.display='none'; }""")
    pg.wait_for_timeout(1800)
    pg.screenshot(path=f"{prefix}-play.png", timeout=120000)
    print("INFO:", pg.evaluate("G.info()"))
    # boss close-up staging
    pg.evaluate("""() => { G.killAll(); G.step(5,.05); G.spawn('boss'); G.hitE('boss',1,2); G.spawn('e2'); G.hitE('e2',1,-7); G.step(16,.05); document.getElementById('tut').style.display='none'; }""")
    pg.wait_for_timeout(1500)
    pg.screenshot(path=f"{prefix}-boss.png", timeout=120000)
    print("INFO2:", pg.evaluate("G.info()"))
    b.close()
print("ERRORS:", json.dumps(errs, ensure_ascii=False))
