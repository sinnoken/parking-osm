import asyncio
from playwright.async_api import async_playwright
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH)
        pg=await b.new_page(viewport={'width':1440,'height':900});await pg.route('**/*',route);await pg.goto(URL);await pg.wait_for_timeout(500)
        await pg.click('[data-act=demoGo]');await pg.wait_for_timeout(300);await pg.evaluate("document.getElementById('toast').classList.remove('on')");await pg.screenshot(path=shot('r9-d-map.png'))
        ctx=await b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True);m=await ctx.new_page();errs=[];m.on('pageerror',lambda e:errs.append(str(e)))
        await m.route('**/*',route);await m.goto(URL);await m.wait_for_timeout(500);await m.tap('[data-act=demoGo]');await m.wait_for_timeout(300)
        await m.screenshot(path=shot('r9-m-map.png'))
        await m.tap('[data-act=editMode]');await m.wait_for_timeout(400);await m.tap('[data-act=toolsToggle]');await m.tap('[data-act=plan]');await m.tap('input[value=rect]');await m.tap('#dlgOk')
        for pt in [(80,420),(330,420),(330,470)]: await m.tap('#map',position={'x':pt[0],'y':pt[1]-200});await m.wait_for_timeout(150)
        await m.wait_for_timeout(800);await m.screenshot(path=shot('r9-m-plan.png'));print('m errs',errs);await b.close()
asyncio.run(main())
