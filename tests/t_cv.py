import sys,re; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kxt import *
ok=0; ng=[]
def chk(c,msg):
    global ok
    if c: ok+=1
    else: ng.append(msg)
with sync_playwright() as p:
    b,ctx,pg=start(p, ctx_kw={'permissions':['clipboard-read','clipboard-write']})
    tool(pg,'cp'); pg.click('[data-cv=cp]'); pg.wait_for_timeout(300)
    o=lambda: pg.inner_text('#cp-out')
    chk('用量を入れると計算します' in o(),'cp empty '+o())
    pg.fill('[data-t=cp-mg][data-i="0"]','2'); pg.wait_for_timeout(150)
    chk('用量を入れると計算します' not in o() and '暫定' not in o() and '1剤の換算' in o(),'cp one '+o())
    pg.click('[data-t=cp-add]'); pg.wait_for_timeout(200)
    chk('暫定' in o() and '未入力' in o(),'cp partial '+o())
    pg.fill('[data-t=cp-mg][data-i="1"]','5'); pg.wait_for_timeout(150)
    chk('暫定' not in o() and '2剤の合計' in o(),'cp two '+o())
    pg.fill('[data-t=cp-mg][data-i="1"]','5,0'); pg.wait_for_timeout(150)
    chk('計算していません' in o(),'cp bad')
    pg.fill('[data-t=cp-mg][data-i="1"]',''); pg.wait_for_timeout(150)
    chk('暫定' in o(),'cp cleared row -> partial')
    pg.click('[data-t=cp-del][data-i="1"]') if pg.locator('[data-t=cp-del][data-i="1"]').count() else None
    pg.wait_for_timeout(200); chk('暫定' not in o() and '1剤' in o(),'cp after delete '+o())
    pg.click('[data-cv=bz]'); pg.wait_for_timeout(300)
    ob=lambda: pg.inner_text('#bz-out')
    chk('用量を入れると計算します' in ob(),'bz empty')
    pg.fill('[data-t=bz-mg][data-i="0"]','1'); pg.wait_for_timeout(150)
    chk('用量を入れると計算します' not in ob(),'bz one '+ob())
    pg.click('[data-t=bz-add]'); pg.wait_for_timeout(200); chk('暫定' in ob(),'bz partial')
    pg.click('[data-cv=cp]'); pg.wait_for_timeout(300); chk('1剤' in o(),'switch back cp')
    chk(not pg.errs,'errs %s'%pg.errs)
    b.close()
print('PASS',ok,'FAIL',ng)
