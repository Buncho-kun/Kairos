import sys; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kxt import *
ok=0; ng=[]
def chk(c,msg):
    global ok
    if c: ok+=1
    else: ng.append(msg)
with sync_playwright() as p:
    b,ctx,pg=start(p, ctx_kw={'permissions':['clipboard-read','clipboard-write']}); tool(pg,'sc')
    def openSc(id):
        if pg.locator('[data-t=sc-back]').count(): pg.click('[data-t=sc-back]'); pg.wait_for_timeout(300)
        pg.evaluate("id=>{const b=document.querySelector('[data-t=sc-open][data-v='+id+']'); b&&b.click();}", id); pg.wait_for_timeout(400)
        if pg.locator('[data-t=sc-clr]').count(): pg.click('[data-t=sc-clr]'); pg.wait_for_timeout(200)
    def ans(id,i,v): pg.click(f'[data-t=sc-o][data-v={id}][data-i="{i}"][data-s="{v}"]'); pg.wait_for_timeout(80)
    def copy():
        pg.click('[data-t=sc-copy]'); pg.wait_for_timeout(200); return pg.evaluate("navigator.clipboard.readText()")
    openSc('phq9'); ans('phq9',8,3)
    r=pg.inner_text('#scres'); c=copy(); print('PHQ partial:',r.replace('\n',' | ')); print('COPY:',c)
    chk('評価未完了' in r and '最小限' not in r and '重要な警告' in r and 'C-SSRS' in r, 'phq partial view')
    chk(c.startswith('【評価未完了】') and '最小限' not in c and '非公式訳' in c and '項目9' in c, 'phq partial copy')
    for i in range(8): ans('phq9',i,0)
    r=pg.inner_text('#scres'); c=copy(); print('PHQ full:',r.replace('\n',' | ')); print('COPY:',c)
    chk('3' in r and '最小限' in r and '重要な警告' in r, 'phq full'); chk('非公式訳' in c and c.startswith('PHQ-9：3/27'), 'phq full copy')
    # badge in header
    print('hdr', pg.inner_text('.dxh')[:200].replace('\n',' '))
    # gad7 partial
    openSc('gad7'); ans('gad7',0,3); ans('gad7',1,3); r=pg.inner_text('#scres'); chk('評価未完了' in r and '重度' not in r,'gad7'); 
    # cssrs
    openSc('cssrs'); ans('cssrs',1,1); r=pg.inner_text('#scres'); print('CSSRS q2 yes:',r.replace('\n',' | ')); chk('評価未完了' in r and '少なくとも' in r,'cssrs partial')
    for i,v in ((0,0),(2,0),(3,0),(4,0),(5,0)): ans('cssrs',i,v)
    r=pg.inner_text('#scres'); c=copy(); print('CSSRS done:',r.replace('\n',' | '),'\nCOPY',c); chk('評価未完了' not in r and 'リスク' in r,'cssrs done')
    openSc('cssrs'); ans('cssrs',0,0); ans('cssrs',1,0); ans('cssrs',5,0); r=pg.inner_text('#scres'); chk('該当なし' in r,'cssrs skip done')
    # cam
    openSc('cam'); ans('cam',0,0); r=pg.inner_text('#scres'); print('CAM f1 no:',r.replace('\n',' | ')); chk('満たさない' in r,'cam neg early')
    openSc('cam'); ans('cam',0,1); r=pg.inner_text('#scres'); chk('評価未完了' in r,'cam partial')
    # hamd item3 alert
    openSc('hamd'); ans('hamd',2,3); r=pg.inner_text('#scres'); chk('重要な警告' in r and '評価未完了' in r,'hamd alert')
    # score mode
    openSc('phq9'); pg.click('[data-t=sc-mode]'); pg.wait_for_timeout(300); t=pg.inner_text('.scq'); print('SCORE MODE:',t[:200].replace('\n',' | ')); chk('採点モード' in t and '物事をすることへの興味' not in t,'score mode')
    pg.click('[data-t=sc-mode]'); pg.wait_for_timeout(200)
    # all scales: empty state & full answer with min option produce done
    res=pg.evaluate("""()=>Object.keys(window.KX_T||{})""")
    pg.screenshot(path='/tmp/sc.png', full_page=False)
    print('errs',pg.errs); chk(not pg.errs,'errs')
    b.close()
print('PASS',ok,'FAIL',ng)
