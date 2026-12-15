import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from common import *
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH)
        pg=await (await b.new_context(viewport={'width':1440,'height':900})).new_page()
        errs=[];pg.on('pageerror',lambda e:(errs.append(str(e)),print('ERR',e.stack[:400],flush=True)))
        await pg.route('**/*',route);await pg.goto(URL);await pg.wait_for_timeout(500)
        await pg.click('[data-act=demoGo]');await pg.wait_for_timeout(400)
        S=lambda:pg.evaluate(ST);ev=pg.evaluate
        async def close(): await ev("()=>{const d=document.getElementById('dlg');if(d.open)d.close()}");await pg.wait_for_timeout(80)
        async def ok_(): await pg.click('#dlgOk');await pg.wait_for_timeout(250)
        sp=lambda s,c:[x for x in s['spaces'] if x['code']==c][0]
        ses=lambda s,pl:[x for x in s['sessions'] if x['plate']==pl][-1]
        s=await S();op=[x for x in s['sessions'] if not x['out']];ok(len(op)==6 and ses(s,'KX 2318')['plan']=='free' and ses(s,'VX 8821')['plan']=='hourly','1 舊資料在場車輛轉成停車紀錄（6 架，月租戶免費）')
        # 2 visitor check-in with suggestion
        await pg.click('#kstrip [data-act=ciGo]');await pg.fill('#dlgB input[name=plate]','ab 123');await pg.wait_for_timeout(100);info=await pg.inner_text('#ciInfo');await ok_()
        s=await S();x=ses(s,'AB 123');ok(sp(s,'B-11')['sess']==x['id'] and 'B-11' in info,'2 臨停車自動建議臨停位 B-11：'+info.replace('\n',' '))
        await pg.click('#kstrip [data-act=ciGo]');await pg.fill('#dlgB input[name=plate]','AB 123');await ok_();ok('已在場' in await pg.inner_text('#dlgMsg'),'3 同一車牌不能重複進場');await close()
        # 4 visitor on a leased monthly space needs confirming
        await ev(f"()=>checkInDlg('{sp(s,'A-05')['id']}')");await pg.fill('#dlgB input[name=plate]','ZZ 9');await pg.wait_for_timeout(80);await ok_()
        m=await pg.inner_text('#dlgMsg');ok('月租位' in m,'4 非登記車牌泊月租位要確認：'+m[:40]);await pg.check('#dlgB input[name=force]');await ok_()
        s=await S();ok(ses(s,'ZZ 9')['plan']=='hourly' and sp(s,'A-05')['plate']=='ZZ 9','4b 確認後照臨停收費')
        # 5 tenant car whose own space is taken
        await pg.click('#kstrip [data-act=ciGo]');await pg.fill('#dlgB input[name=plate]','WC 5170');await pg.wait_for_timeout(80);i5=await pg.inner_text('#ciInfo');ok('黃志強' in i5 and 'A-05' in i5,'5 月租戶自己的位被佔：提示並按臨停收費');await close()
        # 6 checkout with discount reason
        x=ses(await S(),'AB 123');await ev(f"()=>checkOutDlg('{x['id']}')");
        await pg.evaluate("t=>{const i=document.querySelector('#dlgB [name=out]');i.value=t;i.dispatchEvent(new Event('input',{bubbles:true}))}",None) if False else None
        o=await ev("()=>{const d=new Date(Date.now()+0);return d}")
        await pg.fill('#dlgB input[name=since]','') if False else None
        # put entry 2h05m back by editing the record first
        await close();await ev(f"()=>sessDlg('{x['id']}')");inv=await ev("()=>{const d=new Date(Date.now()-125*6e4);const p=n=>String(n).padStart(2,'0');return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())+'T'+p(d.getHours())+':'+p(d.getMinutes())}");await pg.fill('#dlgB input[name=in]',inv);await ok_()
        await ev(f"()=>checkOutDlg('{x['id']}')");await pg.wait_for_timeout(80);calc=await pg.inner_text('#coCalc');fee=float(await pg.input_value('#dlgB input[name=amount]'))
        await pg.fill('#dlgB input[name=amount]',str(fee-10));await ok_();m=await pg.inner_text('#dlgMsg');ok('原因' in m,f'6 應收 {fee}，少收要選原因（{calc.strip()}）')
        await pg.select_option('#dlgB select[name=reason]','優惠');await ok_()
        s=await S();x=ses(s,'AB 123');bb=[y for y in s['bills'] if y['id']==x['billId']][0];ok(x['out'] and x['amount']==fee-10 and x['reason']=='優惠' and bb['paidOn'] and not sp(s,'B-11')['since'],f"6b 離場：實收 {x['amount']}（優惠），已收款，車位清空")
        # 7 unpaid exit then collect
        z=ses(s,'ZZ 9');await ev(f"()=>checkOutDlg('{z['id']}')");await pg.fill('#dlgB input[name=amount]','56');await pg.select_option('#dlgB select[name=reason]','其他');await pg.uncheck('#dlgB input[name=paid]');await ok_();print('MSG',await pg.inner_text('#dlgMsg'),await pg.locator('#dlg[open]').count())
        await pg.click('[data-view=sess]');await pg.select_option('#sfS','due');await pg.wait_for_timeout(120);t=await pg.inner_text('#tblSess');ok('ZZ 9' in t and '未付' in t,'7 未即時收款：進出紀錄顯示未付')
        await pg.click('#tblSess [data-act=pay]');await ok_();s=await S();z=ses(s,'ZZ 9');ok([y for y in s['bills'] if y['id']==z['billId']][0]['paidOn'],'7b 按車牌補收款')
        # 8 edit closed stay: amount up then down
        await ev(f"()=>sessDlg('{z['id']}')");await pg.fill('#dlgB input[name=amount]','80');await ok_()
        s=await S();z=ses(s,'ZZ 9');nb=[y for y in s['bills'] if y['id']==z['billId']][0];ob=[y for y in s['bills'] if y.get('replacedBy')==[nb['no']]]
        ok(ob and ob[0]['void'] and nb['amount']==80 and nb['paid']==56,'8 改實收 80：原單作廢重開，已收 56 轉到新單')
        await ev(f"()=>sessDlg('{z['id']}')");await pg.fill('#dlgB input[name=amount]','30');await ok_()
        s=await S();z=ses(s,'ZZ 9');nb=[y for y in s['bills'] if y['id']==z['billId']][0];rf=[q for q in s['pays'] if q.get('refund') and 'ZZ 9' in q['notes']]
        ok(nb['amount']==30 and nb['paid']==30 and rf and rf[0]['amount']==-26,'8b 改為 30：多收 26 開退款單 '+(rf[0]['no'] if rf else ''))
        # 9 move a car, then void a stay
        v=ses(s,'VX 8821');await ev(f"()=>sessDlg('{v['id']}')");await pg.select_option('#dlgB select[name=spaceId]',sp(s,'B-04')['id']);await ok_()
        s=await S();ok(sp(s,'B-04')['plate']=='VX 8821' and not sp(s,'A-12')['since'],'9 移車位：A-12 → B-04')
        await ev(f"()=>sessVoidDlg('{v['id']}')");await pg.fill('#dlgB input[name=reason]','入錯車牌');await ok_();s=await S();ok(ses(s,'VX 8821')['void'] and not sp(s,'B-04')['since'],'9b 作廢在場紀錄：車位清空')
        # 10 visitor space cannot be rented
        await ev(f"()=>rentDlg('{sp(s,'B-12')['id']}')");await pg.wait_for_timeout(100);ok('臨停位' in await pg.inner_text('#toast'),'10 臨停位不能出租')
        await pg.click('[data-view=sess]');await pg.select_option('#sfS','');await pg.wait_for_timeout(150);await pg.screenshot(path=shot('e3-sess.png'))
        await pg.click('[data-view=map]');await pg.wait_for_timeout(200);await pg.click('#cmodeSeg [data-c=park]');await pg.wait_for_timeout(200);await ev("()=>document.getElementById('toast').classList.remove('on')");await pg.screenshot(path=shot('e3-map.png'))
        print('errors',errs);await b.close()
asyncio.run(main())
