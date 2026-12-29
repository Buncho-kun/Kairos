import sys; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kxt import *
ok=0; ng=[]
def chk(c,msg):
    global ok
    if c: ok+=1
    else: ng.append(msg)
with sync_playwright() as p:
    b,ctx,pg=start(p); tool(pg,'rx')
    cases={'ラツーダ錠20mg':'ルラシドン','ﾗﾂｰﾀﾞ':'ルラシドン','ルラシドン塩酸塩錠':'ルラシドン','アリピプラゾール錠3mg「サワイ」':'アリピプラゾール','エビリファイOD錠':'アリピプラゾール','Li':'炭酸リチウム','VPA':'バルプロ酸','CBZ':'カルバマゼピン','LTG':'ラモトリギン','QTP':'クエチアピン','OLZ':'オランザピン','RIS':'リスペリドン','ARP':'アリピプラゾール','らつーだ':'ルラシドン','ＲＩＳ':'リスペリドン','パキシルCR錠12.5mg':'パロキセチン（徐放錠）','クエチアピン徐放錠':'クエチアピン（徐放）'}
    for q,exp in cases.items():
        pg.fill('#rx-q',q); pg.wait_for_timeout(250)
        first=pg.locator('#rx-list .rn-n b').first.inner_text() if pg.locator('#rx-list .rn-n b').count() else 'NONE'
        n=pg.locator('#rx-list .rn-n b').count()
        print(f'{q!r:28} -> {first} ({n})'); chk(exp in first, 'rx '+q)
    # global search
    for q,exp in [('ﾗﾂｰﾀﾞ','ルラシドン'),('ラツーダ錠20mg','ルラシドン'),('VPA','バルプロ酸')]:
        pg.click('#gsbtn'); pg.fill('#gs-q',q); pg.wait_for_timeout(500)
        t=pg.locator('.gsd .gt').first.inner_text() if pg.locator('.gsd').count() else 'NONE'
        print('gs',q,'->',t.replace('\n',' ')); chk(exp in t,'gs '+q)
        pg.click('#gs-close'); pg.wait_for_timeout(200)
    tool(pg,'ix'); pg.fill('#ix-q','ﾘｽﾊﾟﾀﾞｰﾙ錠1mg'); pg.wait_for_timeout(300)
    t=pg.inner_text('#ix-sug'); print('ix',t[:80].replace('\n',' ')); chk('リスペリドン' in t,'ix kana')
    print('errs',pg.errs); chk(not pg.errs,'errs')
    b.close()
print('PASS',ok,'FAIL',ng)
