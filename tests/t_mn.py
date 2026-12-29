import sys; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kxt import *
ok=0; ng=[]
def chk(c,msg):
    global ok
    if c: ok+=1
    else: ng.append(msg)
with sync_playwright() as p:
    b,ctx,pg=start(p)
    hol=['2026-1-1','2026-1-12','2026-2-11','2026-2-23','2026-3-20','2026-4-29','2026-5-3','2026-5-4','2026-5-5','2026-5-6','2026-7-20','2026-8-11','2026-9-21','2026-9-22','2026-9-23','2026-10-12','2026-11-3','2026-11-23','2027-1-1','2027-1-11','2027-3-21','2027-3-22','2027-9-20','2027-9-23']
    non=['2026-1-2','2026-5-7','2026-9-24','2026-12-28','2027-3-23','2026-11-24']
    for d in hol:
        y,m,dd=map(int,d.split('-')); r=pg.evaluate(f"KX_T.jpHoliday({y},{m},{dd})"); chk(r, 'hol '+d)
    for d in non:
        y,m,dd=map(int,d.split('-')); r=pg.evaluate(f"KX_T.jpHoliday({y},{m},{dd})"); chk(not r, 'non '+d)
    pg.click('[data-nav=manual]'); pg.wait_for_timeout(500)
    print(pg.inner_text('#main')[:120].replace('\n',' '))
    pg.click('[data-manual=lithium-toxicity]'); pg.wait_for_timeout(700)
    t=pg.inner_text('#sheet-body'); chk('搬送時に伝えること' in t and '院内メモ' in t,'jumps')
    links=pg.locator('#sheet-body [data-mlink]').count(); print('links',links); chk(links>0,'related links')
    pg.click('[data-jump=handoff]'); pg.wait_for_timeout(300); chk(pg.locator('[data-hoff]').first.is_visible(),'handoff open')
    pg.screenshot(path='/tmp/mn.png')
    pg.locator('#sheet-body [data-mlink]').first.click(); pg.wait_for_timeout(500); print('opened', pg.inner_text('#d-title'))
    print('errs',pg.errs); chk(not pg.errs,'errs'); b.close()
print('PASS',ok,'FAIL',ng)
