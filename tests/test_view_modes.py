import asyncio,json
from playwright.async_api import async_playwright
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *
ST="()=>JSON.parse(localStorage.getItem('osm-parking-v1')||'null')"
def ok(c,msg): print(('PASS ' if c else 'FAIL ')+msg)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH)
        pg=await b.new_page(viewport={'width':1440,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.route('**/*',route);await pg.goto(URL);await pg.wait_for_timeout(600)
        await pg.click('[data-act=demoGo]');await pg.wait_for_timeout(400);await pg.evaluate("document.getElementById('toast').classList.remove('on')")
        ok(not await pg.evaluate("document.body.classList.contains('emode')"),'示範資料開啟時是檢視模式')
        ok(not await pg.is_visible('[data-mode=add]') and await pg.is_visible('#kstrip'),'檢視模式：繪圖工具隱藏，顯示總覽數字列')
        k=await pg.inner_text('#kstrip');print('  kstrip:',k.replace('\n',' '))
        dm=await pg.evaluate("document.querySelectorAll('path.dm').length");ok(dm>=60,f'每個車位都有方向標記（{dm} 條線）')
        await pg.screenshot(path=shot('r10-view.png'))
        # view: no drag, view tabs
        s0=await pg.evaluate(ST);a5=[x for x in s0['spaces'] if x['code']=='A-05'][0]
        bx=await pg.evaluate("""()=>{const l=[...document.querySelectorAll('.lbl')].find(e=>e.textContent.startsWith('A-05'));const r=l.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}""")
        await pg.mouse.move(*bx);await pg.mouse.down();await pg.mouse.move(bx[0]+30,bx[1]+40,steps=6);await pg.mouse.up();await pg.wait_for_timeout(200)
        b5=[x for x in (await pg.evaluate(ST))['spaces'] if x['code']=='A-05'][0];ok(abs(b5['lat']-a5['lat'])<1e-9,'檢視模式拖不動車位')
        await pg.mouse.click(*bx);await pg.wait_for_timeout(150) if False else None
        await pg.evaluate("()=>{const c=document.querySelector('[data-act=close]');if(c)c.click()}");await pg.click('.chip >> nth=4');await pg.wait_for_timeout(150)
        tabs=await pg.eval_on_selector_all('.ptabs button','e=>e.map(x=>x.textContent)');ok(tabs[0]=='概況' and '租用／進出' in tabs,'檢視模式分頁：'+'/'.join(tabs))
        ok(await pg.locator('.hd').count()==0 and await pg.locator('[data-f=w]').count()==0,'檢視模式沒有控制點和尺寸欄位')
        await pg.screenshot(path=shot('r10-viewsel.png'))
        # colour modes
        await pg.evaluate("()=>{const c=document.querySelector('[data-act=close]');if(c)c.click()}");await pg.click('#cmodeSeg [data-c=pay]');await pg.wait_for_timeout(150);leg=await pg.inner_text('.leg');ok('逾期欠款' in leg and '已繳清' in leg,'上色：按繳費狀況，圖例：'+leg.replace('\n',' ')[:60])
        await pg.evaluate("()=>{const c=document.querySelector('[data-act=close]');if(c)c.click()}");await pg.wait_for_timeout(100);await pg.screenshot(path=shot('r10-pay.png'))
        m=await b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True);await m.route('**/*',route);await m.goto(URL);await m.wait_for_timeout(400);await m.tap('[data-act=demoGo]');await m.wait_for_timeout(300);await m.screenshot(path=shot('r10-m.png'));await m.close()
        await pg.click('#kstrip button:has-text("在場車輛")');await pg.wait_for_timeout(150);ok(await pg.evaluate("document.querySelector('#cmodeSeg [data-c=stay]').classList.contains('on')"),'點總覽「在場車輛」切換為按在場時長上色')
        # edit mode
        await pg.keyboard.press('e');await pg.wait_for_timeout(200)
        ok(await pg.evaluate("document.body.classList.contains('emode')") and await pg.is_visible('[data-mode=add]') and await pg.is_visible('.ebadge'),'按 E 進入編輯模式：工具、藍框、標籤出現')
        await pg.click('.chip >> nth=4');await pg.wait_for_timeout(150);tabs=await pg.eval_on_selector_all('.ptabs button','e=>e.map(x=>x.textContent)');ok(tabs==['車位屬性','紀錄'],'編輯模式分頁：'+'/'.join(tabs))
        s1=await pg.evaluate(ST);sid=[x for x in s1['spaces'] if x['code']=='A-05'][0]['angle'];await pg.keyboard.press('f');await pg.wait_for_timeout(150)
        a2=[x for x in (await pg.evaluate(ST))['spaces'] if x['code']=='A-05'][0]['angle'];ok(abs(((a2-sid)%360+360)%360-180)<0.01,f'F 掉頭：{sid}° → {a2}°')
        await pg.screenshot(path=shot('r10-edit.png'))
        await pg.click('[data-act=viewMode]');await pg.wait_for_timeout(150);ok(not await pg.evaluate("document.body.classList.contains('emode')"),'按「檢視」返回檢視模式')
        # add switches to edit automatically
        await pg.keyboard.press('n');await pg.wait_for_timeout(100);ok(await pg.evaluate("document.body.classList.contains('emode')"),'按 N 新增時自動進入編輯模式')
        await pg.keyboard.press('Escape')
        print('errors',errs);await b.close()
asyncio.run(main())
