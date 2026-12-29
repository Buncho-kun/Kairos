# 薬の検索と まとめて検索 の両経路で、検索した製剤と表示内容・詳細の遷移先が一致するかを確かめる
import sys,re,json; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kxt import *
# 期待：主表示の製剤ID（None=製剤を選ばせる）、経路、警告
CASES=[
 ('ゼプリオン','xep','注射',None),
 ('ゼプリオンTRI','xept','注射',None),
 ('ゼプリオンTRI水懸筋注','xept','注射',None),
 ('インヴェガ','pal','内服',None),
 ('パリペリドン',None,None,None),
 ('エビリファイ','ari','内服',None),
 ('エビリファイOD錠','ari','内服',None),
 ('エビリファイ錠3mg','ari','内服',None),
 ('エビリファイ持続性水懸筋注400mg','abm','注射',None),
 ('アリピプラゾール錠3mg「サワイ」','ari','内服','メーカー名'),
 ('リスパダール','ris','内服',None),
 ('リスパダール内用液','ris','内服',None),
 ('リスパダールコンスタ筋注25mg','rlai','注射',None),
 ('デパケン','vpa','内服',None),
 ('デパケンR','vpa','内服',None),
 ('デパケンR錠200mg','vpa','内服',None),
 ('セレニカR','vpar','内服',None),
 ('VPA',None,None,None),
 ('セロクエル','que','内服',None),
 ('ビプレッソ','bpr','内服',None),
 ('ラツーダ','lur','内服',None),
 ('ﾗﾂｰﾀﾞ錠20mg','lur','内服',None),
 ('ルラシドン塩酸塩錠','lur','内服',None),
 ('ラツーダ錠999mg','lur','内服','規格（999mg）'),
 ('ラツーダ注射液','lur','内服','剤形（注射剤）'),
 ('エビリファイOD錠400mg','ari','内服','規格（400mg）'),
]
ok=0; ng=[]
def chk(c,msg):
    global ok
    if c: ok+=1
    else: ng.append(msg)
with sync_playwright() as p:
    b,ctx,pg=start(p)
    tool(pg,'rx'); pg.wait_for_timeout(800)
    RX=pg.evaluate("()=>KX_T.rxList()"); print('rx',len(RX))
    D={x['id']:x for x in RX}
    for q,eid,route,warn in CASES:
        # --- 経路1：薬の検索
        tool(pg,'rx'); pg.fill('#rx-q',q); pg.wait_for_timeout(300)
        L=pg.inner_text('#rx-list')
        main=re.split('関連製剤（|ほかの候補',L)[0]
        first=pg.evaluate("()=>{const c=document.querySelector('#rx-list [data-fold^=\"t:rx:\"]'); return c? c.dataset.fold.slice(5):null}")
        if eid:
            chk(first==eid,'[rx] %s 先頭 %s≠%s'%(q,first,eid))
            others=[k for k,x in D.items() if k!=eid and x['ik']==D[eid]['ik']]
            # 内服と注射の取り違え：主表示に別経路の製剤がない
            mids=pg.evaluate("""()=>{const out=[]; for(const el of document.querySelectorAll('#rx-list [data-fold^="t:rx:"], #rx-list .rx-sib')){ if(el.classList.contains('rx-sib')) break; out.push(el.dataset.fold.slice(5)); } return out}""")
            chk(pg.evaluate("k=>KX_T.route(k)",eid)==route,'[rx] %s 経路 %s'%(q,route))
            for k in mids:
                if k in D and pg.evaluate("k=>KX_T.route(k)",k)!=route and not warn:
                    chk(False,'[rx] %s 主表示に別経路 %s'%(q,k))
        if warn: chk(warn in L,'[rx] %s 警告なし'%q)
        else: chk('収載されていません' not in L,'[rx] %s 余計な警告'%q)
        # --- 経路2：まとめて検索
        pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
        pg.evaluate("()=>document.querySelector('.gsbtn')&&document.querySelector('.gsbtn').click()"); pg.wait_for_timeout(250)
        pg.fill('#gs-q',q); pg.wait_for_timeout(500)
        row=pg.locator('.gsd').first
        rt=row.inner_text() if row.count() else ''
        if warn: chk(warn in rt,'[gs] %s 警告なし: %s'%(q,rt[:120]))
        else: chk('収載されていません' not in rt,'[gs] %s 余計な警告'%q)
        if eid:
            x=D[eid]; b1=x['b'].split('、')[0]
            chk(rt.startswith(b1) or rt.split('\n')[0].startswith(b1) or (warn and b1 in rt[:200]),'[gs] %s 先頭 %s'%(q,rt[:60].replace('\n','/')))
            exp=pg.evaluate("k=>KX_T.firstDose(k)",eid)
            if exp: chk(exp in rt,'[gs] %s 用量が%sのものでない（期待 %s）'%(q,eid,exp))
            else: chk('用量情報は未収載' in rt,'[gs] %s 未収載表示'%q)
            for k in [k for k,y in D.items() if k!=eid and y['ik']==x['ik']]:
                od=pg.evaluate("k=>KX_T.firstDose(k)",k)
                if od and od!=exp and od in rt.split('関連製剤')[0]: chk(False,'[gs] %s 別製剤 %s の用量が主表示'%(q,k))
            # 詳細ボタンの遷移先
            btn=row.locator('[data-gs=tool][data-tool=rx]').first
            chk(btn.get_attribute('data-v')==eid,'[gs] %s 詳細の遷移先 %s'%(q,btn.get_attribute('data-v')))
            btn.click(); pg.wait_for_timeout(500)
            op=pg.evaluate("()=>{const c=document.querySelector('#rx-list [data-fold^=\"t:rx:\"]'); return c? [c.dataset.fold.slice(5), c.getAttribute('aria-expanded')||c.open||c.className]:null}")
            chk(op and op[0]==eid,'[gs] %s 詳細で先頭が %s'%(q,op))
            # 換算ボタンが別製剤を引き継がない
            # （ボタンは表示中の製剤に一致したときだけ出る）
        else:
            chk('製剤を選んでください' in rt,'[gs] %s 選択を促さない: %s'%(q,rt[:100]))
            chk('開始 ' not in rt,'[gs] %s 代表薬の用量を表示'%q)
            pg.keyboard.press('Escape')
    # CP 引き継ぎ：ゼプリオンTRI の行から CP換算 を押したとき、ゼプリオン（4週）を入れない
    pg.evaluate("()=>document.querySelector('.gsbtn').click()"); pg.wait_for_timeout(250); pg.fill('#gs-q','ゼプリオンTRI'); pg.wait_for_timeout(500)
    cps=pg.locator('.gsd').first.locator('[data-tool=cp]')
    if cps.count():
        v=cps.first.get_attribute('data-v'); n=pg.evaluate("v=>KX_T.cpName(v)",v); chk('TRI' in n or '12' in n,'[gs] TRI のCP引き継ぎ %s'%n)
    else: chk(True,'')
    pg.keyboard.press('Escape')
    chk(not pg.errs,'errs %s'%pg.errs)
    b.close()
print('PASS',ok,'FAIL',len(ng)); [print(' -',x) for x in ng]
