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
        pg.select_option('[data-t=ccr-sex]', sex)
        for k,v in (('age',age),('wt',wt),('cr',cr)): pg.fill(f'[data-t=ccr-{k}]', str(v))
        pg.wait_for_timeout(150)
        return pg.inner_text('#ccr-out'), pg.inner_text('#ccr-drugs')
    o,d=setv(80,'m',60,'1.00'); print('A',o.replace('\n',' '),'|',d[:500].replace('\n',' '))
    chk('50' in o and 'インヴェガ' in d, 'A')
    o,d=setv(80,'m',59.6,'1.00'); print('B',o.replace('\n',' '),'|',d[:300].replace('\n',' '))
    chk('49.7' in o, 'B disp')
    o,d=setv(80,'m',60,'1.01'); print('C',o.replace('\n',' '))
    chk('49.5' in o,'C disp')
    o,d=setv(80,'m',60,'100'); print('D',o.replace('\n',' '),'| drugs:',repr(d[:40]))
    chk('計算していません' in o and d.strip()=='', 'D')
    for bad in ['','0','-1','abc','Infinity','NaN','1e5']:
        o,d=setv(80,'m',60,bad); chk(d.strip()=='' , 'bad cr '+bad); 
    o,d=setv('８０','m','６０','１．００'); chk('50' in o, 'zenkaku'); print('Z',o.replace('\n',' '))
    o,d=setv(80,'m','1,000','1.0'); print('comma',o.replace('\n',' ')[:120])
    o,d=setv(12,'m',40,'0.5'); chk('18歳以上' in o and d.strip()=='', 'child')
    o,d=setv(80,'m',60,'15'); print('warn',d[:150].replace('\n',' '))
    # boundary tests via hook
    res=pg.evaluate("""()=>{const R=KX_T.renal(), out=[];
      R.forEach(d=>d.r.forEach((r,i)=>{
        [[r[0],r[4]||'>='],[r[1],r[5]||'<']].forEach(([th,op],j)=>{ if(th<=0||th>=200) return;
          const f=v=>KX_T.rnIn(r,v);
          const exp = j==0 ? {below:false, at: op==='>=', above:true} : {below:true, at: op==='<=', above:false};
          const got={below:f(th-0.01), at:f(th), above:f(th+0.01)};
          // also float noise
          const got2={at:f(th+1e-12), at2:f(th-1e-12)};
          const okk = got.below===exp.below && got.at===exp.at && got.above===exp.above && got2.at===exp.at && got2.at2===exp.at;
          out.push([d.id,i,j,th,op,okk]); });
      }));
      // overlap/gap check per drug
      const gaps=[]; R.forEach(d=>{ for(let v=0.25; v<120; v+=0.25){ const n=d.r.filter(r=>KX_T.rnIn(r,v)).length; if(n>1) gaps.push([d.id,v,'overlap']); } });
      return {out,gaps};}""")
    bad=[x for x in res['out'] if not x[5]]
    print('boundary checks',len(res['out']),'fail',bad,'overlaps',res['gaps'][:5])
    chk(not bad and not res['gaps'],'boundaries')
    pg.screenshot(path='/tmp/ccr.png', full_page=True)
    print('errs',pg.errs); chk(not pg.errs,'pageerrors')
    b.close()
print('PASS',ok,'FAIL',ng)
