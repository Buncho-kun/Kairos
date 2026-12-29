import sys; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kxt import *
ok=0; ng=[]
def chk(c,msg):
    global ok
    if c: ok+=1
    else: ng.append(msg)
with sync_playwright() as p:
    b,ctx,pg=start(p, ctx_kw={'permissions':['clipboard-read','clipboard-write']}); tool(pg,'ix')
    def add(q):
        pg.fill('#ix-q', q); pg.wait_for_timeout(300)
        btn=pg.locator('#ix-sug [data-t=ix-add]')
        if btn.count(): btn.first.click()
        else: pg.click('[data-t=ix-unadd]')
        pg.wait_for_timeout(300)
    add('リスペリドン'); add('パロキセチン'); add('レキソタン'); add('ガスモチン')
    o=pg.inner_text('#ix-out'); print(o[:700].replace('\n',' | '))
    chk('未収載' in o and 'ガスモチン' in o and '全6組中 1組' in o and 'レキソタン' in o,'ix coverage')
    pg.click('#ix-out [data-t=copy]'); pg.wait_for_timeout(200); c=pg.evaluate("navigator.clipboard.readText()"); print(c)
    chk('未収載' in c and ('全組み合わせ' in c or '組検索' in c),'ix copy')
    print('errs',pg.errs); chk(not pg.errs,'errs')
    b.close()
print('PASS',ok,'FAIL',ng)
