import sys; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kxt import *
ok=0; ng=[]
def chk(c,msg):
    global ok
    if c: ok+=1
    else: ng.append(msg)
with sync_playwright() as p:
    b,ctx,pg=start(p); tool(pg,'ccr')
    def setv(age,sex,wt,cr):
        if sex is not None: pg.select_option('[data-t=ccr-sex]', sex)
        for k,v in (('age',age),('wt',wt),('cr',cr)): pg.fill(f'[data-t=ccr-{k}]', str(v))
        pg.wait_for_timeout(120)
        return pg.inner_text('#ccr-out'), pg.inner_text('#ccr-drugs')
    o,d=setv(80,None,60,'0.8'); chk('未入力：性別' in o and d.strip()=='','sex unselected: '+o)
    o,d=setv(80,'m',60,'0.8'); chk('62.5' in o and '70.4' in o and '血清Cr 0.8' in o,'0.8 '+o)
    o,d=setv(80,'m',60,'1.2'); chk('41.7' in o,'1.2')
    o,d=setv(80,'m',60,'０．８'); chk('62.5' in o,'zen 0.8')
    for bad in ['0,8','０，８','1,2','1,000','1.2.3','1..2','1 2','1mg','-1','0','NaN','Infinity','1e3']:
        o2,d2=setv(80,'m',60,bad)
        chk('計算していません' in o2 and d2.strip()=='' and '62.5' not in o2, 'cr bad '+bad+' -> '+o2.replace('\n',' '))
    o,d=setv(80,'m',60,'0,8'); chk('カンマは使えません' in o,'comma msg')
    o,d=setv(80,'m',60,''); chk('未入力' in o and d.strip()=='','empty')
    o,d=setv('80','m','60,5','1.0'); chk('計算していません' in o,'wt comma')
    o,d=setv('8,0','m','60','1.0'); chk('計算していません' in o,'age comma')
    # boundary
    for wt,exp,lv in (('59.99','49.99','禁忌'),('60.00','50','用量'),('60.01','50.01','用量')):
        o,d=setv(80,'m',wt,'1.00'); i=d.find('インヴェガ'); chk(exp in o and i>=0,'bnd '+wt+' '+o.replace('\n',' '))
    # height invalid blocks
    pg.fill('[data-t=ccr-ht]','160,5'); pg.wait_for_timeout(120); chk('計算していません' in pg.inner_text('#ccr-out'),'ht comma')
    pg.fill('[data-t=ccr-ht]',''); pg.wait_for_timeout(100)
    # CP
    tool(pg,'cp'); pg.fill('[data-t=cp-mg][data-i="0"]','2'); pg.wait_for_timeout(150)
    t=pg.inner_text('#cp-out'); chk('—' not in t.split('mg')[0],'cp ok '+t)
    pg.fill('[data-t=cp-mg][data-i="0"]','2,5'); pg.wait_for_timeout(150)
    t=pg.inner_text('#cp-out'); chk('計算していません' in t,'cp comma '+t); chk('カンマ' in pg.inner_text('#cp-v0'),'cp row msg')
    pg.fill('[data-t=cp-mg][data-i="0"]','1mg'); pg.wait_for_timeout(150); chk('計算していません' in pg.inner_text('#cp-out'),'cp 1mg')
    pg.fill('[data-t=cp-mg][data-i="0"]',''); pg.wait_for_timeout(150)
    pg.click('[data-cv=bz]'); pg.wait_for_timeout(400); pg.fill('[data-t=bz-mg][data-i="0"]','1,5'); pg.wait_for_timeout(150)
    chk('計算していません' in pg.inner_text('#bz-out'),'bz comma')
    pg.fill('[data-t=bz-mg][data-i="0"]','１．５'); pg.wait_for_timeout(150)
    chk('計算していません' not in pg.inner_text('#bz-out'),'bz zen ok')
    pg.fill('[data-t=bz-mg][data-i="0"]',''); pg.wait_for_timeout(100)
    # parser unit
    r=pg.evaluate("""()=>{const out={}; ['0.8','0,8','０．８','０，８','1.2','1,2','1,000','1.2.3','1..2','1 2','1mg','-1','0','','NaN','Infinity','1e3',' 0.8 ','.5','5.'].forEach(x=>{out[x]=String(KX_T.num(x))}); return out}""")
    print(r)
    exp={'0.8':'0.8','0,8':'NaN','０．８':'0.8','０，８':'NaN','1.2':'1.2','1,2':'NaN','1,000':'NaN','1.2.3':'NaN','1..2':'NaN','1 2':'NaN','1mg':'NaN','-1':'NaN','0':'0','':'NaN','NaN':'NaN','Infinity':'NaN','1e3':'NaN',' 0.8 ':'0.8','.5':'0.5','5.':'5'}
    for k,v in exp.items(): chk(r.get(k)==v,'num %r -> %s'%(k,r.get(k)))
    # PHQ-9 method
    tool(pg,'sc')
    pg.evaluate("()=>{const b=document.querySelector('[data-t=sc-open][data-v=phq9]'); b&&b.click()}"); pg.wait_for_timeout(500)
    head=pg.inner_text('#main'); 
    chk(head.count('非公式訳')<=2,'dup note count %d'%head.count('非公式訳'))
    for i in range(9): pg.click(f'[data-t=sc-o][data-v=phq9][data-i="{i}"][data-s="{3 if i==8 else 0}"]')
    pg.click('[data-t=sc-mode]'); pg.wait_for_timeout(300)
    rep=pg.evaluate("()=>KX_T.scReport('phq9')")
    print(rep)
    chk('正式な質問紙' not in rep,'no formal claim')
    chk('使用した質問紙：未指定' in rep,'unspecified')
    chk('入力方式：アプリの質問文を表示して回答' in rep,'input mode q')
    chk('項目9' in rep or '自殺' in rep,'item9 alert')
    chk('非公式訳' in rep,'unofficial note kept')
    pg.click('[data-t=sc-o][data-v=phq9][data-i="0"][data-s="1"]'); pg.wait_for_timeout(100)
    rep=pg.evaluate("()=>KX_T.scReport('phq9')"); chk('混在' in rep,'mixed')
    pg.select_option('[data-t=sc-meth]','valid'); rep=pg.evaluate("()=>KX_T.scReport('phq9')"); chk('検証済み日本語版の質問紙' in rep and '非公式訳' not in rep,'valid chosen '+rep)
    pg.click('[data-t=sc-mode]'); pg.wait_for_timeout(200)
    chk(pg.evaluate("()=>document.querySelector('[data-t=sc-meth]').value")=='valid','meth kept after mode toggle')
    pg.click('#ptbtn') if False else None
    pg.on('dialog',lambda d: d.accept())
    pg.click('#ptbtn'); pg.wait_for_timeout(300)
    rep=pg.evaluate("()=>KX_T.scReport('phq9')"); chk('未指定' in rep and '入力方式' not in rep,'reset method '+rep)
    if pg.locator('[data-t=sc-mode][aria-pressed=true]').count(): pg.click('[data-t=sc-mode]')
    chk(not pg.errs,'errs %s'%pg.errs)
    b.close()
print('PASS',ok,'FAIL',ng)
