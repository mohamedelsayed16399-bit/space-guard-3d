import json, math
from playwright.sync_api import sync_playwright
URL = "http://localhost:8953/index.html"
errs, ext = [], []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/home/hatch/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome",
        args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox", "--disable-dev-shm-usage"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    def route(r):
        if "localhost:8953" in r.request.url:
            r.continue_()
        else:
            ext.append(r.request.url); r.abort()
    pg.route("**/*", route)
    pg.on("console", lambda m: errs.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    pg.goto(URL, wait_until="commit", timeout=120000)
    pg.wait_for_function("document.getElementById('go') && !document.getElementById('go').disabled", timeout=120000)
    print("boot offline OK, go =", pg.evaluate("document.getElementById('go').textContent"))

    # ship / skin / difficulty selection (save paths)
    pg.evaluate("G.ship(2); G.skin(3); G.df(2)")
    print("saved ship/skin/df:", pg.evaluate("[localStorage.sg_ship, localStorage.sg_skin, localStorage.sg_df].join('/')"))
    pg.evaluate("G.ship(0); G.skin(0); G.df(1)")

    # human-ish play: steer in a changing pattern, dash via keyboard space if bound
    pg.evaluate("G.start()")
    states = []
    for i in range(28):
        a = i * 0.9
        pg.evaluate(f"G.move({math.cos(a):.2f},{math.sin(a):.2f}); G.step(14,.05)")
        info = json.loads(pg.evaluate("G.info()"))
        if info["st"] == "up":
            pg.evaluate("G.pick(0)"); states.append("upgrade-picked")
        if i % 7 == 0:
            states.append(info)
    pg.evaluate("G.move(0,0)")
    print("play states:", states)
    print("after play:", pg.evaluate("G.info()"))

    # every enemy kind spawns + animates without error
    pg.evaluate("""() => { G.god(); ['e1','e2','met','big','shd','kam','snp','hlr','swm','tur','boss','boss2','mom']
        .forEach(t=>G.spawn(t)); G.step(60,.05); }""")
    print("all-kinds alive:", pg.evaluate("G.enN()"), "hpSum:", pg.evaluate("G.hpSum()"))
    pg.evaluate("G.killAll(); G.step(30,.05)")
    print("after killAll:", pg.evaluate("G.info()"))

    # wave jump to boss wave, then win path
    pg.evaluate("G.jump(5); G.step(40,.05)")
    print("wave5:", pg.evaluate("G.info()"), "bossSn:", pg.evaluate("G.bossSn()"))
    pg.evaluate("G.win(); G.step(10,.05)")
    print("win staged:", pg.evaluate("G.info()"))

    # pause / resume
    pg.evaluate("G.pause(true)")
    print("pause screen:", pg.evaluate("document.getElementById('pz').style.display"))
    pg.evaluate("G.pause(false)")

    # death -> game over -> restart
    pg.evaluate("G.die(); G.step(10,.05)")
    print("after die:", pg.evaluate("G.info()"),
          "over shown:", pg.evaluate("document.getElementById('over').style.display"))
    pg.evaluate("document.getElementById('again').click(); G.step(20,.05)")
    print("restarted:", pg.evaluate("G.info()"))

    # persistence: high score / stats written
    print("ls keys:", pg.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('sg_')).sort().join(',')"))

    # fps sample (swiftshader, not A16)
    fps = pg.evaluate("""() => new Promise(res => { let n=0; const t0=performance.now();
        const f=()=>{ n++; if(performance.now()-t0<3000) requestAnimationFrame(f);
          else res(Math.round(n/((performance.now()-t0)/1000))) };
        requestAnimationFrame(f); })""")
    print("fps(swiftshader):", fps, "quality level:", pg.evaluate("window._ql()"))

    # reload: still boots offline, save survives
    pg.reload(wait_until="commit", timeout=120000)
    pg.wait_for_function("document.getElementById('go') && !document.getElementById('go').disabled", timeout=120000)
    print("reload offline OK; hs:", pg.evaluate("localStorage.sg_hs"))
    b.close()
print("EXTERNAL REQUESTS:", ext)
print("ERRORS:", json.dumps(errs, ensure_ascii=False))
assert not ext and not errs, "simulation defects found"
print("SIM PASS")
