import sys,re; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kxt import *
ok=0; ng=[]
def chk(c,msg):
    global ok
    if c: ok+=1
    else: ng.append(msg)
with sync_playwright() as p:
    b,ctx,pg=start(p); tool(pg,'rx')
    def q(t):
        pg.fill('#rx-q',t); pg.wait_for_timeout(350)
        return pg.inner_text('#rx-list')
    def first(t):
        # names of cards in main (before 同一成分 / ほかの候補)
        L=q(t); main=re.split('関連製剤（|ほかの候補',L)[0]
        return L,main
    L,m=first('VPA'); print('VPA:',L[:400].replace('\n',' | '))
    chk('未収載' not in L,'VPA no 未収載'); chk('（剤形・製品違い）' in m and '製剤）' not in m.split('\n')[1] if False else '（剤形・製品違い）' in m,'VPA grouped')
    L,m=first('エビリファイOD錠'); chk('エビリファイ\n' in m and '持続性水懸' not in m and '持続性水懸' in L,'abilify od')
    L,m=first('エビリファイ持続性水懸筋注400mg'); chk('持続性水懸' in m and 'エビリファイ\n' not in m,'abilify lai '+m[:200])
    L,m=first('アリピプラゾール錠3mg「サワイ」'); chk('メーカー名（サワイ）' in L and '持続性' not in m,'ari sawai '+m[:300])
    L,m=first('リスパダール内用液'); chk('リスパダール\n' in m and 'コンスタ' not in m,'ris liq '+m[:200])
    L,m=first('リスパダールコンスタ筋注25mg'); chk('コンスタ' in m and 'リスパダール\n' not in m,'ris consta '+m[:200])
    L,m=first('デパケン錠200mg'); chk('デパケン' in m and 'セレニカR' in L,'depaken')
    L,m=first('デパケンR錠200mg'); chk('デパケンR' in m,'depakenR')
    L,m=first('セレニカR'); chk('セレニカR' in m and 'デパケン' not in m,'selenica '+m[:200])
    L,m=first('セロクエル'); chk('セロクエル' in m and 'ビプレッソ' not in m.replace('徐放錠はビプレッソ','') and 'ビプレッソ\n' in L,'seroquel')
    L,m=first('ビプレッソ'); chk('ビプレッソ' in m and 'セロクエル\n' not in m,'bipresso')
    L,m=first('インヴェガ'); chk('インヴェガ' in m and 'ゼプリオン' in L and 'ゼプリオン' not in m,'invega')
    L,m=first('ゼプリオン'); chk('ゼプリオン\n' in m and 'TRI' not in m and 'TRI' in L,'xeplion '+m[:300])
    L,m=first('ゼプリオンTRI'); chk('TRI' in m and 'ゼプリオン\n' not in m,'tri '+m[:300])
    L,m=first('セロクエル内用液'); chk('に一致する剤形' in L,'fake form')
    L,m=first('エビリファイOD錠5mg'); chk('規格（5mg）' in L,'fake strength')
    L,m=first('エビリファイOD錠6mg'); chk('規格' not in L,'real strength')
    for d in ['カルバマゼピン','ラモトリギン','クロナゼパム','オランザピン','メチルフェニデート','リスペリドン','パリペリドン','リチウム']:
        L,m=first(d); chk('未収載' not in m,'dup '+d+': '+m[:200].replace('\n',' '))
    # global search VPA
    pg.keyboard.press('Escape')
    pg.click('#gsbtn') if pg.locator('#gsbtn').count() else pg.click('.gsbtn')
    pg.fill('#gs-q','VPA'); pg.wait_for_timeout(500)
    t=pg.inner_text('#gs-body') if pg.locator('#gs-body').count() else pg.inner_text('body')
    print('GS:',t[:500].replace('\n',' | '))
    chk(t.count('バルプロ酸')>=1 ,'gs vpa')
    chk(not pg.errs,'errs %s'%pg.errs)
    b.close()
print('PASS',ok,'FAIL',ng)
