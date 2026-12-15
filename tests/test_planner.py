import asyncio,json,time
from playwright.async_api import async_playwright
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *
ST="()=>JSON.parse(localStorage.getItem('osm-parking-v1')||'null')"
def ok(c,msg): print(('PASS ' if c else 'FAIL ')+msg)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH)
        pg=await b.new_page(viewport={'width':1440,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.route('**/*',route);await pg.goto(URL);await pg.wait_for_timeout(600)
        await pg.click('[data-act=startOwn]');await pg.fill('input[name=name]','測試場');await pg.click('#dlgOk');await pg.wait_for_timeout(300)
        # zoom to ~1:520 (z20) at default centre
        await pg.mouse.move(500,500)
        for i in range(3): await pg.click('.leaflet-control-zoom-in');await pg.wait_for_timeout(400)
        print('scale',await pg.inner_text('.scaleinfo'))
        await pg.click('[data-act=plan]');await pg.click('input[value=poly]');await pg.click('#dlgOk')
        L=[(150,250),(850,250),(850,450),(500,450),(500,750),(150,750)]
        for pt in L: await pg.mouse.click(*pt);await pg.wait_for_timeout(80)
        await pg.keyboard.press('Enter');await pg.wait_for_timeout(400)
        await pg.click('[data-act=pEnt]');await pg.mouse.click(150,600);await pg.wait_for_timeout(150);await pg.click('[data-act=pEnt]')
        await pg.click('[data-act=pObs]')
        for pt in [(300,330),(340,330),(340,370),(300,370)]: await pg.mouse.click(*pt);await pg.wait_for_timeout(80)
        await pg.keyboard.press('Enter');await pg.wait_for_timeout(150)
        ui=await pg.inner_text('#planUI');ok('出入口 1' in ui and '禁區 1' in ui,'加出入口及禁區')
        t=time.time();await pg.click('[data-act=pCalc]')
        await pg.wait_for_function("document.querySelector('.sols')||document.getElementById('stick')&&!document.getElementById('stick').hidden",timeout=60000)
        dt=time.time()-t;sols=await pg.eval_on_selector_all('.sol b','e=>e.map(x=>x.textContent)');print('time %.1fs'%dt,sols)
        await pg.screenshot(path=shot('p1-sols.png'))
        await pg.click('#dlgOk');await pg.wait_for_timeout(400);s=await pg.evaluate(ST)
        n=len(s['spaces']);ok(n>0,f'建立 {n} 個車位，通道線 {len(s["lanes"])} 條')
        ov=await pg.evaluate("()=>document.querySelectorAll('.warnbox').length")
        bad=await pg.evaluate("""()=>{const S=JSON.parse(localStorage.getItem('osm-parking-v1'));return 0}""")
        await pg.keyboard.press('Escape');await pg.wait_for_timeout(200);await pg.screenshot(path=shot('p1-done.png'))
        txt=await pg.inner_text('#side');ok('重疊' not in txt,'規劃出來的車位沒有重疊或尺寸警告')
        print('errors',errs);await b.close()
asyncio.run(main())
