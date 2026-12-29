import sys,re; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kxt import *
ok=0; ng=[]
def chk(c,msg):
    global ok
    if c: ok+=1
    else: ng.append(msg)
with sync_playwright() as p:
    b,ctx,pg=start(p)
    # gs dose table for lurasidone
    pg.keyboard.press('/'); pg.wait_for_timeout(300)
    pg.fill('#gs-q','ラツーダ'); pg.wait_for_timeout(600)
    t=pg.inner_text('#gs-body') if pg.locator('#gs-body').count() else pg.inner_text('body')
    print('GS:',t[:600].replace('\n',' | '))
    chk('統合失調症（成人）' in t and '開始 40mg/日' in t and '双極性障害のうつ症状（成人）' in t and '開始 20mg/日' in t and '上限 60mg/日' in t,'lur table')
    chk('食後' in t,'food cond')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    # clear button
    tool(pg,'rx'); pg.fill('#rx-q','リチウム'); pg.wait_for_timeout(300)
    chk(pg.is_visible('#rx-q + .qclr'),'clr visible')
    pg.click('#rx-q + .qclr'); pg.wait_for_timeout(300)
    chk(pg.input_value('#rx-q')=='' and '抗精神病薬' in pg.inner_text('#rx-list'),'cleared list')
    # pins reorder
    pg.click('[data-nav=tools]'); pg.wait_for_timeout(300)
    pg.select_option('#tsel','toc') if pg.locator('#tsel option[value=toc]').count() else None
    pg.wait_for_timeout(300)
    if pg.locator('[data-tup]').count():
        before=pg.evaluate("JSON.parse(localStorage.getItem('pu-tpin')||'null')")
        k=pg.get_attribute('[data-tup]','data-tup'); pg.click('[data-tup]'); pg.wait_for_timeout(200)
        after=pg.evaluate("JSON.parse(localStorage.getItem('pu-tpin'))"); print('pins',before,after)
        chk(after and after.index(k)==0,'pin up')
    else: chk(False,'no tup button')
    # CCr near-threshold names
    tool(pg,'ccr'); pg.select_option('[data-t=ccr-sex]','m')
    for k,v in (('age','80'),('wt','60'),('cr','1.0')): pg.fill(f'[data-t=ccr-{k}]',v)
    pg.wait_for_timeout(200); d=pg.inner_text('#ccr-drugs'); print(d[:300])
    chk('関係する薬：' in d and 'パリペリドン' in d,'near names')
    chk(not pg.errs,'errs %s'%pg.errs)
    b.close()
print('PASS',ok,'FAIL',ng)
