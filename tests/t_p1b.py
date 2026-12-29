import sys,re; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kxt import *
ok=0; ng=[]
def chk(c,msg):
    global ok
    if c: ok+=1
    else: ng.append(msg)
with sync_playwright() as p:
    b,ctx,pg=start(p, ctx_kw={'permissions':['clipboard-read','clipboard-write']}); pg.on('dialog', lambda d: d.accept())
    tool(pg,'ix')
    def add(q):
        pg.fill('#ix-q', q); pg.wait_for_timeout(300)
        btn=pg.locator('#ix-sug [data-t=ix-add]')
        if btn.count(): btn.first.click()
        else: pg.click('[data-t=ix-unadd]')
        pg.wait_for_timeout(300)
    for d in ['ルラシドン','クラリスロマイシン','炭酸リチウム','ホゲホゲ錠']: add(d)
    o=pg.inner_text('#ix-out'); print(o[:600].replace('\n',' | '))
    for k in ['入力した薬\n4剤','全組み合わせ\n6組','併用禁忌\n1組','未収載のため評価不能\n3組','全6組中 3組']:
        chk(k in o,'ix '+k)
    def copy(sel='#ix-out [data-t=copy]'):
        pg.click(sel); pg.wait_for_timeout(250); return pg.evaluate("navigator.clipboard.readText()")
    pg.evaluate("localStorage.setItem('pu-copyfmt','plain')"); c=copy(); print(c)
    chk('##' not in c and '>' not in c and '**' not in c,'plain copy no md')
    chk('全組み合わせ 6組' in c and '未収載のため評価不能 3組' in c and 'ホゲホゲ' in c,'copy scope')
    pg.evaluate("localStorage.setItem('pu-copyfmt','md')"); c=copy(); chk(c.startswith('## '),'md copy')
    pg.evaluate("localStorage.setItem('pu-copyfmt','short')"); c=copy(); print(c); chk(c.startswith('【相互作用確認】') and '対象4剤' in c and '全6組中3組検索' in c and '併用禁忌：ルラシドン＋クラリスロマイシン' in c and '未収載薬：ホゲホゲ錠（3組未評価）' in c and '網羅的な評価ではない' in c and c.count('クラリスロマイシン')<=2,'short copy')
    pg.evaluate("localStorage.setItem('pu-copyfmt','plain')")
    # set lots of patient inputs then reset
    tool(pg,'ccr'); pg.select_option('[data-t=ccr-sex]','f'); pg.fill('[data-t=ccr-age]','70'); pg.fill('[data-t=ccr-cr]','0,9'); pg.check('[data-t=ccr-round]')
    tool(pg,'cp'); pg.fill('[data-t=cp-mg][data-i="0"]','4'); pg.click('[data-t=cp-add]') if pg.locator('[data-t=cp-add]').count() else None
    pg.click('[data-cv=bz]'); pg.wait_for_timeout(300); pg.fill('[data-t=bz-mg][data-i="0"]','2')
    tool(pg,'sc')
    def openSc(id):
        if pg.locator('[data-t=sc-back]').count(): pg.click('[data-t=sc-back]'); pg.wait_for_timeout(300)
        pg.evaluate("id=>{const b=document.querySelector('[data-t=sc-open][data-v='+id+']'); b&&b.click();}", id); pg.wait_for_timeout(400)
    openSc('cssrs'); pg.click('[data-t=sc-o][data-v=cssrs][data-i="1"][data-s="1"]'); pg.wait_for_timeout(100)
    openSc('gad7'); pg.click('[data-t=sc-o][data-v=gad7][data-i="0"][data-s="2"]'); pg.select_option('[data-t=sc-meth]','other')
    pg.click('#ptbtn'); pg.wait_for_timeout(400)
    chk(not pg.is_visible('#ptbtn'),'pt hidden after reset')
    chk(pg.evaluate("document.querySelector('[data-t=sc-meth]').value")=='','meth reset')
    r=pg.evaluate("()=>KX_T.scReport('cssrs')"); chk('未回答' in r or '0 /' in r or '回答 0' in r,'cssrs reset '+r[:80])
    tool(pg,'ccr'); chk(pg.evaluate("document.querySelector('[data-t=ccr-sex]').value")=='' and pg.input_value('[data-t=ccr-cr]')=='' and not pg.is_checked('[data-t=ccr-round]'),'ccr reset')
    tool(pg,'cp'); pg.click('[data-cv=cp]'); pg.wait_for_timeout(300); chk(pg.locator('[data-t=cp-mg]').count()==1 and pg.input_value('[data-t=cp-mg][data-i="0"]')=='','cp reset')
    tool(pg,'ix'); chk('ルラシドン' not in pg.inner_text('#ix-out'),'ix reset')
    # back button doesn't restore
    pg.go_back(); pg.wait_for_timeout(400); pg.go_forward(); pg.wait_for_timeout(400)
    chk(not pg.is_visible('#ptbtn'),'history no restore')
    chk(not pg.errs,'errs %s'%pg.errs)
    b.close()
print('PASS',ok,'FAIL',ng)
