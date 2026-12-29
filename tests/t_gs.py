import sys; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kxt import *
ok=0; ng=[]
def chk(c,msg):
    global ok
    if c: ok+=1
    else: ng.append(msg)
with sync_playwright() as p:
    b,ctx,pg=start(p)
    pg.click('#gsbtn'); pg.fill('#gs-q','リチウム'); pg.wait_for_timeout(700)
    grps=pg.evaluate("[...document.querySelectorAll('#gs-body h2.grp')].map(x=>x.textContent)")
    print(grps); chk(grps and grps[0].startswith('薬') and grps[1].startswith('身体対応'),'order')
    d=pg.locator('.gsd').first.inner_text(); print(d.replace('\n',' | ')[:400]); chk('妊娠・授乳' in d and '身体疾患と禁忌' in d,'chips')
    m=pg.inner_text('#gs-body'); chk('リチウム中毒' in m,'manual hit')
    pg.screenshot(path='/tmp/gs_li.png')
    pg.locator('.gsd [data-tool=preg]').first.click(); pg.wait_for_timeout(700)
    t=pg.inner_text('#main'); v=pg.evaluate("(document.querySelector('#main input[type=search]')||{}).value"); print('pgq',v); chk('リチウム' in (v or ''),'preg jump')
    pg.click('#gsbtn'); pg.fill('#gs-q','腹痛'); pg.wait_for_timeout(500)
    grps=pg.evaluate("[...document.querySelectorAll('#gs-body h2.grp')].map(x=>x.textContent)"); print(grps); chk(grps[0].startswith('身体対応'),'non-drug order')
    print('errs',pg.errs); chk(not pg.errs,'errs'); b.close()
print('PASS',ok,'FAIL',ng)
