import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH)
        pg=await (await b.new_context(viewport={'width':1440,'height':900})).new_page()
        errs=[];pg.on('framenavigated',lambda f:print('NAV',f.url,flush=True));pg.on('pageerror',lambda e:(errs.append(str(e)),print('ERR',e.stack[:300],flush=True)))
        await pg.route('**/*',route);await pg.goto(URL);await pg.wait_for_timeout(500)
        await pg.click('[data-act=demoGo]');await pg.wait_for_timeout(400)
        S=lambda:pg.evaluate(ST)
        ev=pg.evaluate
        def bst(b):
            if b['void']: return 'void'
            if b['paid']>=b['amount']-.005: return 'paid'
            if b['due']<'2026-12-14': return 'overdue'
            return 'partial' if b['paid']>0 else 'unpaid'
        async def lb(lid): return [bst(x)+':'+str(x['paid']) for x in sorted([x for x in (await S())['bills'] if x['leaseId']==lid and not x['void']],key=lambda x:x['period'])]
        s=await S();ok(len(s['leases'])==10 and len(s['pays'])>=20,f"0 舊格式示範資料自動轉成合約 {len(s['leases'])} 份、收款 {len(s['pays'])} 筆")
        b5=[x for x in s['spaces'] if x['code']=='B-05'][0]['id']
        await ev(f"()=>rentDlg('{b5}')");await pg.wait_for_timeout(150)
        await pg.select_option('select[name=tid]','__new');await pg.fill('input[name=nname]','王小明')
        await pg.fill('input[name=start]','2026-10-16');await pg.fill('input[name=end]','2027-10-15');await pg.fill('input[name=ca0]','3000');await pg.fill('input[name=ci1]','管理費');await pg.fill('input[name=ca1]','200');await pg.fill('input[name=deposit]','6000')
        print('預覽:',(await pg.inner_text('#fbInfo'))[:120].replace('\n',' '))
        await pg.click('#dlgOk');await pg.wait_for_timeout(300)
        s=await S();L=[l for l in s['leases'] if l['spaceId']==b5][0];bs=sorted([x for x in s['bills'] if x['leaseId']==L['id']],key=lambda x:x['period'])
        sp=[x for x in s['spaces'] if x['id']==b5][0]
        ok(sp['status']=='rented' and sp['rate']==3200,f"1 出租建立合約 {L['no']}，車位已租，月費 {sp['rate']}")
        ok([x['period'] for x in bs]==['2026-10','2026-11','2026-12'] and abs(bs[0]['amount']-1651.62)<.01 and bs[1]['amount']==3200,f"2 自動開到本期：{[(x['period'],x['amount']) for x in bs]}")
        ok(len(bs[0]['lines'])==2 and '按日計' in bs[0]['lines'][0]['item'],'2b 首期按日計，分項列出：'+bs[0]['lines'][0]['item'])
        tid=L['tenantId']
        # matrix
        await pg.click('[data-view=bills]');await pg.fill('#mxQ','王小明');await pg.wait_for_timeout(150);t=await pg.inner_text('#mx')
        ok('未付' in t and '欠 HK$3,200' in t,'3 收款表顯示每月狀態')
        # partial payment
        await ev(f"()=>recvDlg('{tid}')");await pg.wait_for_timeout(150);await pg.fill('#dlgB input[name=amount]','5000');await pg.wait_for_timeout(100)
        print('對帳:',(await pg.inner_text('#allocSum')).replace('\n',' '))
        await pg.click('#dlgOk');await pg.wait_for_timeout(300)
        st=await lb(L['id'])
        ok(st[0].startswith('paid') and st[1].startswith('paid') and st[2].startswith('partial'),'4 收 5000 由最舊帳單起沖銷：'+str(st))
        t=await pg.inner_text('#mx');ok('部分已付' in t and '欠 HK$3,051.62' in t,'5 收款表顯示部分已付及餘額')
        # overpay -> credit
        await ev(f"()=>recvDlg('{tid}')");await pg.wait_for_timeout(150);await pg.fill('#dlgB input[name=amount]','3600');await pg.click('#dlgOk');await pg.wait_for_timeout(300)
        s=await S();cr=round(sum(p['amount']-sum(a['amount'] for a in p['alloc']) for p in s['pays'] if p['tenantId']==tid and not p['void']),2);ok(abs(cr-548.38)<.01,f'6 多收的記為預收：{cr}')
        await pg.click('[data-p=pays]');await pg.wait_for_timeout(100);t=await pg.inner_text('#tblPays');ok('預收 HK$548.38' in t,'6b 收款紀錄顯示沖銷及預收')
        # matrix cell click opens bill
        await pg.click('[data-p=mx]');await pg.click('#mx [data-act=mxCell] >> nth=0');await pg.wait_for_timeout(150);ok('王小明' in await pg.inner_text('#dlgT'),'7 點收款表格子打開帳單');await pg.click('#dlgCancel') if await pg.is_visible('#dlgCancel') else await pg.keyboard.press('Escape')
        # price change mid-lease
        await ev(f"()=>chargeDlg('{L['id']}')");await pg.wait_for_timeout(150);print('改價表單:',(await pg.inner_text('#dlgB'))[:80].replace('\n',' '))
        await pg.keyboard.press('Escape')
        # end lease
        await ev(f"()=>endLeaseDlg('{L['id']}')");await pg.wait_for_timeout(150);await pg.fill('input[name=date]','2026-12-14');await pg.click('#dlgOk');await pg.wait_for_timeout(400);print('結算框:',await pg.inner_text('#dlgT'));await pg.keyboard.press('Escape')
        s=await S();L2=[l for l in s['leases'] if l['id']==L['id']][0];sp=[x for x in s['spaces'] if x['id']==b5][0]
        ok(L2['status']=='ended' and sp['status']=='vacant' and not sp['tenantId'],'8 退租：合約完結、車位空置')
        print('提示:',(await pg.inner_text('#stick'))[:90].replace('\n',' '))
        # reload: no duplicate bills
        n=len(s['bills']);await pg.reload();await pg.wait_for_timeout(700);s=await S();ok(len(s['bills'])==n and len(s['leases'])==11,f'9 重新整理後不會重複開單（{n}→{len(s["bills"])}）')
        # void a payment
        p0=[p for p in s['pays'] if p['tenantId']==tid][0]
        await ev(f"()=>payVoidDlg('{p0['id']}')");await pg.wait_for_timeout(150);r=pg.locator('#dlgB input[name=reason]')
        if await r.count(): await r.fill('入錯數')
        await pg.click('#dlgOk');await pg.wait_for_timeout(300)
        st=await lb(L['id']);ok(any(x.startswith('overdue') for x in st),'10 沖正收款後帳單回復欠款：'+str(st))
        await pg.click('[data-view=leases]');await pg.wait_for_timeout(150);await pg.select_option('#flS','');await pg.wait_for_timeout(100);ok('L-011' in await pg.inner_text('#tblLeases'),'11 合約頁列出合約')
        await pg.screenshot(path=shot('e1-leases.png'))
        await ev(f"()=>leaseView('{L['id']}')");await pg.wait_for_timeout(200);await pg.screenshot(path=shot('e1-leaseview.png'))
        await pg.keyboard.press('Escape');await pg.click('[data-view=dash]');await pg.wait_for_timeout(200);await pg.screenshot(path=shot('e1-dash.png'),full_page=True)
        print('errors',errs);await b.close()
asyncio.run(main())
