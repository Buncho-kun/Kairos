from playwright.sync_api import sync_playwright
import os
P=os.environ['KAIROS_PASS']  # パスフレーズは環境変数から（リポジトリに書かない）
URL=os.environ.get('KX_URL','http://localhost:8765/')
def start(p, w=390, h=844, ctx_kw=None):
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':w,'height':h}, **(ctx_kw or {})); pg=ctx.new_page()
    pg.errs=[]; pg.on('pageerror',lambda e:pg.errs.append(str(e)))
    pg.goto(URL); pg.fill('#kx-gate input',P); pg.keyboard.press('Enter'); pg.wait_for_timeout(3000)
    try: pg.click('#kx-agree button',timeout=2500)
    except: pass
    return b,ctx,pg
def tool(pg,t):
    pg.click('[data-nav=tools]'); pg.wait_for_timeout(500)
    if pg.locator('[data-tgo='+t+']').count():
        pg.evaluate("t=>document.querySelector('[data-tgo='+t+']').click()", t)
    else:
        v = 'cv' if t in ('cp','bz') else t
        pg.select_option('#tsel', v)
    pg.wait_for_timeout(700)
