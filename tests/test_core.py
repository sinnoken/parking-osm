import asyncio,json
from playwright.async_api import async_playwright
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *
ST="()=>JSON.parse(localStorage.getItem('osm-parking-v1')||'null')"
def ok(c,msg): print(('PASS ' if c else 'FAIL ')+msg)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH)
        ctx=await b.new_context(viewport={'width':1440,'height':900},accept_downloads=True);pg=await ctx.new_page()
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.route('**/*',route);await pg.goto(URL);await pg.wait_for_timeout(600)
        await pg.click('[data-act=demoGo]');await pg.wait_for_timeout(300)
        S=lambda:pg.evaluate(ST)
        code2id=lambda s,c:[x for x in s['spaces'] if x['code']==c][0]
        async def goto(c):
            s=await S();await pg.evaluate("id=>{const c=document.querySelector('[data-act=close]');if(c)c.click();document.querySelector(`[data-act=goto][data-id='${id}']`).click()}",code2id(s,c)['id']);await pg.wait_for_timeout(150)
        # 1 Enter submits
        await pg.click('[data-view=tenants]');await pg.click('[data-act=newTenant]');await pg.fill('input[name=name]','測試租戶');await pg.keyboard.press('Enter');await pg.wait_for_timeout(200)
        ok(any(t['name']=='測試租戶' for t in (await S())['tenants']),'1 Enter 在對話框內＝儲存')
        # 2 Tab keeps focus in panel and same space
        await pg.click('[data-view=map]');await pg.click('[data-act=editMode]');await goto('A-05');await pg.click('[data-f=code]');await pg.fill('[data-f=code]','A-05X');await pg.keyboard.press('Tab');await pg.wait_for_timeout(200)
        f=await pg.evaluate("document.activeElement.dataset.f");h2=await pg.inner_text('.ph h2')
        ok(f=='zone' and h2=='A-05X',f'2 Tab 後焦點在下一欄（{f}），仍是同一車位（{h2}）')
        await pg.keyboard.press('Tab');await pg.wait_for_timeout(150);ok(await pg.inner_text('.ph h2')=='A-05X','2b 再按 Tab 不會跳去其他車位')
        await pg.keyboard.press('Escape');await pg.evaluate("document.activeElement.blur()");await pg.click('[data-act=viewMode]')
        # 5 lease: end lease clears, assign shows defaults
        await goto('A-04');await pg.click('[data-tab=rent]');await pg.click('[data-act=endLease]');await pg.click('#dlgOk');await pg.wait_for_timeout(200);await pg.evaluate("()=>{const d=document.getElementById('dlg');if(d.open)d.close()}")
        a4=code2id(await S(),'A-04');ok(a4['tenantId']=='' and a4['rate']=='' and a4['start']=='' and a4['status']=='vacant','5 退租清空合約，車位變空置')
        await pg.click('[data-act=rent] >> nth=0');await pg.select_option('select[name=tid]',index=1);await pg.wait_for_timeout(100)
        st=await pg.input_value('input[name=start]');ok(st==await pg.evaluate("(()=>{const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')})()"),'5b 新租戶的起租日預設今日，不繼承舊合約')
        await pg.click('#dlgOk');await pg.wait_for_timeout(200);a4=code2id(await S(),'A-04');ok(a4['plan']=='monthly' and a4['status']=='rented','5c 出租後為月租、已租')
        # visitor checkin on B-04 then rent -> plan not hourly
        await goto('B-04');await pg.click('[data-act=checkin] >> nth=0');await pg.fill('input[name=plate]','ZZ 1');await pg.click('#dlgOk');await pg.wait_for_timeout(150)
        b4=code2id(await S(),'B-04');ok(b4['since'] and b4['status']=='vacant' and b4['plan']=='','6 臨時車進場：用途不變，時租不寫入合約')
        await pg.click('[data-act=checkout] >> nth=0');await pg.click('#dlgOk');await pg.wait_for_timeout(150);b4=code2id(await S(),'B-04');ok(not b4['since'] and b4['tplan']=='','6b 離場後清除臨時收費')
        # rented space check-in keeps rented
        await goto('A-05X');await pg.click('[data-act=checkin] >> nth=0');await pg.click('#dlgOk');await pg.wait_for_timeout(150)
        a5=code2id(await S(),'A-05X');ok(a5['status']=='rented' and a5['since'],'6c 已租車位進場後仍是「已租」')
        opts=await pg.eval_on_selector_all('[data-f=status] option','e=>e.map(o=>o.textContent)') if await pg.locator('[data-f=status]').count() else []
        await pg.click('[data-act=editMode]');await pg.click('[data-tab=info]');opts=await pg.eval_on_selector_all('[data-f=status] option','e=>e.map(o=>o.textContent)');ok('佔用中' not in opts,'6d 用途選單沒有「佔用中」：'+'/'.join(opts));await pg.click('[data-act=viewMode]')
        # 8 undo label + fin confirm + redo
        await pg.click('[data-tab=bill]');await pg.click('.pb [data-act=pay] >> nth=0');await pg.click('#dlgOk');await pg.wait_for_timeout(200)
        await pg.evaluate("document.activeElement.blur()");await pg.keyboard.press('Control+z');await pg.wait_for_timeout(150)
        t=await pg.inner_text('#dlgT') if await pg.locator('#dlg[open]').count() else '';ok('帳務' in t,'8 復原帳務操作要先確認：'+t)
        await pg.click('#dlgOk');await pg.wait_for_timeout(250);ok('已復原' in await pg.inner_text('#toast'),'8b 提示寫明復原了甚麼：'+(await pg.inner_text('#toast'))[:30])
        await pg.keyboard.press('Control+y');await pg.wait_for_timeout(200);ok('已重做' in await pg.inner_text('#toast'),'8c Ctrl+Y 重做')
        # 9 delete tenant with bills -> archive
        await pg.click('[data-view=tenants]');s=await S();t=[x for x in s['tenants'] if x['name']=='何嘉欣'][0]

        # end lease of A-07 first then delete
        await pg.click('[data-view=map]');await goto('A-07');await pg.click('[data-tab=rent]');await pg.click('[data-act=endLease]');await pg.click('#dlgOk');await pg.wait_for_timeout(150);await pg.evaluate("()=>{const d=document.getElementById('dlg');if(d.open)d.close()}")
        await pg.click('[data-view=tenants]');await pg.evaluate("id=>document.querySelector(`[data-act=delTenant][data-id='${id}']`).click()",t['id']);await pg.wait_for_timeout(100)
        ok('封存' in await pg.inner_text('#dlgB'),'9 有帳單的租戶只能封存');await pg.click('#dlgOk');await pg.wait_for_timeout(200)
        await pg.click('[data-view=bills]');await pg.click('[data-p=list]');await pg.select_option('#fbst','overdue');await pg.wait_for_timeout(150);ok('何嘉欣' in await pg.inner_text('#tblBills'),'9b 封存後欠單仍顯示租戶名稱')
        # 10 gen bills label follows month & confirms
        await pg.click('[data-p=mx]');await pg.wait_for_timeout(100);n0=len((await S())['bills']);await pg.click('[data-act=genNow]');await pg.wait_for_timeout(150);ok(len((await S())['bills'])==n0,'10 已全部開單時「補開」不會重複開單')
        await pg.click('[data-p=list]')

        # void
        await pg.select_option('#fbst','');await pg.click('[data-act=voidBill] >> nth=0');await pg.click('#dlgOk');ok('作廢原因' in await pg.inner_text('#dlgMsg') or await pg.locator('#dlg[open]').count()==1,'作廢要填原因')
        await pg.fill('input[name=reason]','重複開單');await pg.click('#dlgOk');await pg.wait_for_timeout(150);ok(any(x['void'] for x in (await S())['bills']),'帳單已作廢並保留')
        # 14 search by tenant plate gives actions
        await pg.click('[data-view=map]');await pg.fill('#q','TT7766');await pg.wait_for_timeout(150);r=await pg.inner_text('#qres');ok('進場' in r and 'A-08' in r,'14 用租戶車牌搜尋可直接進場：'+r.replace('\n',' ')[:60])
        await pg.keyboard.press('Escape')
        # 7 zoom guard
        await pg.evaluate("()=>{const c=document.querySelector('[data-act=close]');if(c)c.click()}");await pg.click('[data-act=editMode]');await pg.click('.chip >> nth=0');await pg.wait_for_timeout(100);hd1=await pg.locator('.hd').count()
        await pg.mouse.move(500,500)
        for i in range(4): await pg.mouse.wheel(0,500);await pg.wait_for_timeout(350)
        hd2=await pg.locator('.hd').count();ok(hd1>0 and hd2==0,f'7 比例太小時不顯示控制點（{hd1}→{hd2}）')
        await pg.keyboard.press('Control+c');s0=json.dumps((await S())['spaces']);await pg.keyboard.press('Control+v');await pg.wait_for_timeout(150);ok(len((await S())['spaces'])==len(json.loads(s0)),'7b 比例太小時 Ctrl+V 被阻止')
        sc=await pg.inner_text('.scaleinfo');ok('比例太小' in sc,'7c 提示一致')
        # 3 import bad json (missing status) and garbage
        import tempfile,os
        bad={'settings':{'name':'X'},'spaces':[{'id':'a','code':'Q-1','lat':22.3,'lng':114.2}]}
        open(TMP+'/bad.json','w').write(json.dumps(bad));open(TMP+'/junk.json','w').write('{oops')
        await pg.set_input_files('#importFile',TMP+'/junk.json');await pg.wait_for_timeout(300);ok('無法匯入' in await pg.inner_text('#stick') and len((await S())['spaces'])>1,'3 壞檔案：提示清楚，資料不變')
        await pg.evaluate("()=>{const o=JSON.parse(localStorage.getItem('osm-parking-v1'));o.settings.demo=false;localStorage.setItem('osm-parking-v1',JSON.stringify(o))}");await pg.reload();await pg.wait_for_timeout(500)
        ok('示範' not in await pg.inner_text('#banner') and await pg.is_visible('#bkChip'),'4 頂欄常駐顯示備份狀態：'+await pg.inner_text('#bkChip'))
        async with pg.expect_download() as dl:
            await pg.set_input_files('#importFile',TMP+'/bad.json');await pg.wait_for_timeout(300);await pg.click('#dlgOk')
        d=await dl.value;ok('匯入前' in d.suggested_filename,'3b 匯入前自動下載備份：'+d.suggested_filename)
        await pg.reload();await pg.wait_for_timeout(600);s=await S();ok(len(s['spaces'])==1 and s['spaces'][0]['status']=='vacant' and not errs,'3c 缺欄位的檔案會補齊，重新整理後仍正常')
        # 3d corrupt storage not overwritten
        await pg.evaluate("localStorage.setItem('osm-parking-v1','{broken')");await pg.reload();await pg.wait_for_timeout(500)
        ok('讀取失敗' in await pg.inner_text('#banner') and await pg.evaluate("localStorage.getItem('osm-parking-v1')")=='{broken','3d 資料損壞時不覆寫，顯示可下載原始資料')
        print('errors',errs[:5]);await b.close()
asyncio.run(main())
