import asyncio,json
from playwright.async_api import async_playwright
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *
ST="()=>JSON.parse(localStorage.getItem('osm-parking-v1')||'null')"
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH)
        for name,vp,mob in [('d',{'width':1440,'height':900},False),('m',{'width':390,'height':844},True)]:
            ctx=await b.new_context(viewport=vp,is_mobile=mob,has_touch=mob);pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
            await pg.route('**/*',route);await pg.goto(URL);await pg.wait_for_timeout(600)
            await pg.click('[data-act=demoGo]');await pg.wait_for_timeout(400)
            if name=='d':
                await pg.click('[data-act=editMode]');s=await pg.evaluate(ST);a5=[x for x in s['spaces'] if x['code']=='A-05'][0]
                bx=await pg.evaluate("""()=>{const l=[...document.querySelectorAll('.lbl')].find(e=>e.textContent.startsWith('A-05'));const r=l.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}""")
                await pg.mouse.move(*bx);await pg.mouse.down();await pg.mouse.move(bx[0]+30,bx[1]+50,steps=8);await pg.mouse.up();await pg.wait_for_timeout(250)
                b5=[x for x in (await pg.evaluate(ST))['spaces'] if x['code']=='A-05'][0];print('drag moved m:',round((b5['lat']-a5['lat'])*111320,2),'| toast:',await pg.inner_text('#toast'))
                await pg.screenshot(path=shot('r4-d-sel.png'))
                await pg.keyboard.press('Escape');await pg.keyboard.press('n');await pg.mouse.move(300,700);await pg.wait_for_timeout(200);await pg.mouse.move(320,720);await pg.wait_for_timeout(200)
                print('ghost hint:',await pg.inner_text('#hint'));await pg.screenshot(path=shot('r4-d-ghost.png'))
                await pg.keyboard.press('Escape')
                await pg.click('[data-act=editMode]');await pg.click('[data-act=plan]');await pg.click('input[value=rect]');await pg.click('#dlgOk')
                for pt in [(200,720),(800,720),(800,860)]: await pg.mouse.click(*pt);await pg.wait_for_timeout(100)
                await pg.wait_for_timeout(300);await pg.click('[data-act=pCalc]');await pg.wait_for_selector('.sols',timeout=30000);print('plan:',(await pg.inner_text('.sol.on b')));await pg.click('#dlgOk');await pg.wait_for_timeout(300);print('after plan:',await pg.inner_text('.ph h2'),'dlg open:',await pg.evaluate("document.getElementById('dlg').open"),await pg.inner_text('#dlgT'))
                await pg.keyboard.press('Escape');await pg.wait_for_timeout(200);print('after esc open:',await pg.evaluate("document.getElementById('dlg').open"))
                await pg.click('[data-view=dash]');await pg.wait_for_timeout(200);print('after dash open:',await pg.evaluate("document.getElementById('dlg').open"))
            for v in ['dash','bills','settings']:
                await pg.click(f'[data-view={v}]');await pg.wait_for_timeout(300)
                if v=='bills': await pg.screenshot(path=shot(f'r4-{name}-mx.png'));await pg.click('[data-p=list]');await pg.click('#tblBills [data-bid] >> nth=2');await pg.click('#tblBills [data-bid] >> nth=3');await pg.wait_for_timeout(100)
                await pg.screenshot(path=shot(f'r4-{name}-{v}.png'))
            await pg.click('[data-view=map]');await pg.wait_for_timeout(300)
            if mob:
                await pg.tap('.chip >> nth=3');await pg.wait_for_timeout(400);await pg.screenshot(path=shot('r4-m-sheet.png'))
            print(name,'errors',errs);await ctx.close()
        await b.close()
asyncio.run(main())
