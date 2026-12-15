import asyncio,json
from playwright.async_api import async_playwright
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *
ST="()=>JSON.parse(localStorage.getItem('osm-parking-v1')||'null')"
def ok(c,msg): print(('PASS ' if c else 'FAIL ')+msg)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH)
        ctx=await b.new_context(viewport={'width':1440,'height':900},accept_downloads=True);pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.route('**/*',route);await pg.goto(URL);await pg.wait_for_timeout(600)
        await pg.click('[data-act=demoGo]');await pg.wait_for_timeout(300)
        S=lambda:pg.evaluate(ST);sp=lambda s,c:[x for x in s['spaces'] if x['code']==c][0]
        async def goto(c,tab=None):
            s=await S();await pg.evaluate("id=>{const c=document.querySelector('[data-act=close]');if(c)c.click();document.querySelector(`[data-act=goto][data-id='${id}']`).click()}",sp(s,c)['id']);await pg.wait_for_timeout(150)
            if tab: await pg.click(f'[data-tab={tab}]')
        # N5 daily price
        await goto('B-05');await pg.click('.quick [data-act=checkin]');await pg.fill('input[name=plate]','DY 1');await pg.select_option('select[name=tplan]','daily');v=await pg.input_value('input[name=trate]');await pg.click('#dlgOk');await pg.wait_for_timeout(150)
        ok(v=='220' and sp(await S(),'B-05')['trate']==220,'N5 改選日租時單價變 220（'+v+'）')
        # N6 + N8 rent one dialog with new tenant, mid-month start
        await goto('B-06');await pg.click('.quick [data-act=rent]');await pg.select_option('select[name=tid]','__new');await pg.fill('input[name=nname]','新租客');
        st=await pg.evaluate("(()=>{const d=new Date();d.setDate(28);return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-28'})()")
        await pg.fill('input[name=start]',st);await pg.dispatch_event('input[name=start]','change');await pg.wait_for_timeout(100)
        info=await pg.inner_text('#fbInfo');end=await pg.input_value('input[name=end]');await pg.click('#dlgOk');await pg.wait_for_timeout(200)
        s=await S();b6=sp(s,'B-06');bill=[x for x in s['bills'] if x['spaceId']==b6['id']][-1]
        nt=[t for t in s['tenants'] if t['name']=='新租客'];ok(nt and any(l['spaceId']==b6['id'] and l['tenantId']==nt[0]['id'] for l in s['leases']) and (b6['tenantId'] or st>s['logs'][-1]['t'][:10]),'N8 一個對話框內新增租戶並出租（將來起租＝已預約）')
        ok('按日計' in info and bill['amount']<3800 and bill['due']>=st,f'N6 首張帳單按日計（{bill["amount"]}），到期日 {bill["due"]} 不早於起租日 {st}')
        ok(end>st,'N8b 完約日跟隨起租日：'+end)
        # N4 archived tenant bill edit
        await pg.click('[data-view=map]');await goto('A-07','rent');await pg.click('[data-act=endLease]');await pg.click('#dlgOk');await pg.wait_for_timeout(150);await pg.evaluate("()=>{const d=document.getElementById('dlg');if(d.open)d.close()}")
        s=await S();t=[x for x in s['tenants'] if x['name']=='何嘉欣'][0]
        await pg.click('[data-view=tenants]');await pg.evaluate("id=>document.querySelector(`[data-act=delTenant][data-id='${id}']`).click()",t['id']);await pg.click('#dlgOk');await pg.wait_for_timeout(150)
        await pg.click('[data-view=bills]');await pg.click('[data-p=list]');await pg.fill('#fbs','何嘉欣');await pg.wait_for_timeout(100);await pg.click('#tblBills [data-act=editBill] >> nth=0');await pg.fill('input[name=desc]','改說明');await pg.click('#dlgOk');await pg.wait_for_timeout(150)
        ok('何嘉欣' in await pg.inner_text('#tblBills'),'N4 編輯封存租戶的帳單，租戶仍保留')
        # N3 side dialog closes on view switch
        await pg.click('[data-view=map]');await pg.keyboard.press('Escape');await pg.click('[data-act=editMode]');await pg.click('[data-act=plan]');await pg.click('input[value=rect]');await pg.click('#dlgOk')
        for pt in [(200,700),(800,700),(800,760)]: await pg.mouse.click(*pt);await pg.wait_for_timeout(120)
        await pg.wait_for_timeout(600);o1=await pg.evaluate("document.getElementById('dlg').open");await pg.click('[data-view=bills]');await pg.click('[data-p=list]');await pg.wait_for_timeout(200)
        o2=await pg.evaluate("document.getElementById('dlg').open");ok(o1 and not o2,'N3 切換頁面會關閉側邊視窗')
        await pg.click('[data-view=map]');await pg.click('[data-act=editMode]');await pg.click('[data-act=plan]');await pg.click('input[value=rect]');await pg.click('#dlgOk')
        for pt in [(200,700),(800,700),(800,760)]: await pg.mouse.click(*pt);await pg.wait_for_timeout(120)
        await pg.wait_for_timeout(500);await pg.click('[data-act=editMode]');await pg.click('[data-mode=add]');await pg.wait_for_timeout(200)
        m=await pg.evaluate("document.querySelector('.tools [data-mode=add]').classList.contains('on')");o3=await pg.evaluate("document.getElementById('dlg').open")
        ok(m and not o3,'N3b 視窗打開時改用「新增」：視窗關閉，只剩新增模式');await pg.keyboard.press('Escape')
        # N10 legend counts match dashboard
        await pg.evaluate("()=>{const c=document.querySelector('[data-act=close]');if(c)c.click()}")
        leg=await pg.inner_text('.leg');s=await S();rented=sum(1 for x in s['spaces'] if x['status']=='rented')
        ok(f'已租\n{rented}' in leg or f'已租{rented}' in leg.replace('\n','').replace(' ',''),f'N10 圖例「已租」與資料一致（{rented}）')
        # N11 add at low zoom places directly at zoom 21
        await pg.click('[data-act=editMode]');await pg.mouse.move(600,500)
        for i in range(4): await pg.mouse.wheel(0,500);await pg.wait_for_timeout(350)
        n0=len((await S())['spaces']);await pg.click('[data-act=editMode]');await pg.click('[data-mode=add]');await pg.mouse.click(600,500);await pg.wait_for_timeout(500)
        z=await pg.inner_text('.scaleinfo');ok(len((await S())['spaces'])==n0+1 and '1:260' in z or '1:2' in z,'N11 比例太小時一次放大並放下車位：'+z)
        await pg.keyboard.press('Escape')
        # N1 corrupt -> import -> persists
        bad={'settings':{'name':'還原測試'},'spaces':[{'id':'a','code':'R-1','lat':22.3,'lng':114.2}]};open(TMP+'/good.json','w').write(json.dumps(bad))
        await pg.evaluate("localStorage.setItem('osm-parking-v1','{broken')");await pg.reload();await pg.wait_for_timeout(500)
        await pg.reload();await pg.wait_for_timeout(400)
        ncor=await pg.evaluate("Object.keys(localStorage).filter(k=>k.includes('corrupt')).length")
        await pg.set_input_files('#importFile',TMP+'/good.json');await pg.wait_for_timeout(300);await pg.click('#dlgOk');await pg.wait_for_timeout(300)
        await pg.reload();await pg.wait_for_timeout(500);s=await S()
        ok(s and s['settings']['name']=='還原測試' and '讀取失敗' not in await pg.inner_text('#banner'),'N1 讀取失敗後匯入備份能正常儲存')
        ok(ncor==1,f'N1b 損壞副本只存一份（{ncor}）')
        ok('今日已備份' in await pg.inner_text('#bkChip'),'N13 匯入後備份狀態：'+await pg.inner_text('#bkChip'))
        print('errors',errs);await b.close()
asyncio.run(main())
