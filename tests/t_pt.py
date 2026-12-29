import sys; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kxt import *
ok=0; ng=[]
def chk(c,msg):
    global ok
    if c: ok+=1
    else: ng.append(msg)
with sync_playwright() as p:
    b,ctx,pg=start(p); pg.on('dialog', lambda d: d.accept())
    chk(not pg.is_visible('#ptbtn'),'hidden initially')
    tool(pg,'ccr'); pg.fill('[data-t=ccr-age]','70'); pg.wait_for_timeout(200)
    chk(pg.is_visible('#ptbtn'),'visible after input')
    tool(pg,'sc'); pg.evaluate("document.querySelector('[data-t=sc-open][data-v=phq9]').click()"); pg.wait_for_timeout(300)
    pg.click('[data-t=sc-o][data-v=phq9][data-i="0"][data-s="2"]'); pg.wait_for_timeout(100)
    pg.screenshot(path='/tmp/pt.png')
    pg.click('#ptbtn'); pg.wait_for_timeout(400)
    chk(not pg.is_visible('#ptbtn'),'hidden after reset')
    chk('未入力' in pg.inner_text('#scres'),'scale cleared')
    tool(pg,'ccr'); chk(pg.input_value('[data-t=ccr-age]')=='','ccr cleared')
    # favorites kept
    print('errs',pg.errs); chk(not pg.errs,'errs')
    b.close()
print('PASS',ok,'FAIL',ng)
