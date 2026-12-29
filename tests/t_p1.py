import sys; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kxt import *
ok=0; ng=[]
def chk(c,msg):
    global ok
    if c: ok+=1
    else: ng.append(msg)
with sync_playwright() as p:
    b,ctx,pg=start(p, 1400, 900)
    chk(pg.evaluate("document.documentElement.dataset.layout")=='wide','wide auto')
    # open first feed item
    it=pg.locator('[data-open]').first if pg.locator('[data-open]').count() else pg.locator('#main button').first
    pg.locator('#main .card, #main [data-id]').first.click(); pg.wait_for_timeout(800)
    pg.screenshot(path='/tmp/wide.png')
    print('sheet visible', pg.is_visible('#sheet'))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(300); chk(not pg.is_visible('#sheet'),'esc closes sheet')
    pg.keyboard.press('/'); pg.wait_for_timeout(400); chk(pg.is_visible('#gsearch'),'slash opens search')
    pg.keyboard.type('リチウム'); pg.wait_for_timeout(600)
    pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(100)
    f=pg.evaluate("document.activeElement.dataset.gs||''"); print('focus',f); chk(f!='','arrow moves focus')
    pg.screenshot(path='/tmp/wide_gs.png')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200); chk(not pg.is_visible('#gsearch'),'esc closes search')
    # tools toc
    pg.click('[data-nav=tools]'); pg.wait_for_timeout(500)
    t=pg.inner_text('#main'); chk('よく使う' in t and '薬剤関連' in t,'toc groups'); 
    pg.locator('[data-tpin=kampo]').click(); pg.wait_for_timeout(300); chk('漢方' in pg.locator('.ttoc').first.inner_text(),'pin')
    pg.evaluate("document.querySelector('[data-tgo=ccr]').click()"); pg.wait_for_timeout(400)
    pg.click('[data-nav=tools]'); pg.wait_for_timeout(400)
    pg.screenshot(path='/tmp/toc.png')
    # start page
    pg.evaluate("localStorage.setItem('pu-start','tool:rx')"); pg.reload(); pg.wait_for_timeout(3500)
    chk(pg.locator('#rx-q').count()==1,'start page rx')
    pg.evaluate("localStorage.setItem('pu-start','feed')")
    print('errs',pg.errs); chk(not pg.errs,'errs')
    b.close()
print('PASS',ok,'FAIL',ng)
