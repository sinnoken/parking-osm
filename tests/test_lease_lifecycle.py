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
        lz=lambda s,c:[l for l in s['leases'] if l['spaceId']==sp(s,c)['id'] and l['status']!='void'][-1]
        bl=lambda s,L:sorted([x for x in s['bills'] if x['leaseId']==L['id']],key=lambda x:(x['period'],x['no']))
        cred=lambda s,tid:round(sum(p['amount']-sum(a['amount'] for a in p['alloc']) for p in s['pays'] if p['tenantId']==tid and not p['void'] and not p.get('refund')),2)
        # A price change: void + reissue, money moves
        s=await S();L=lz(s,'A-03');await ev(f"()=>chargeDlg('{L['id']}')");await pg.fill('#dlgB input[name=amount]','4000');await pg.fill('#dlgB input[name=from]','2026-12-01');await pg.dispatch_event('#dlgB input[name=from]','input')
        print('改價提示:',await pg.inner_text('#rebT'));await ok_();await close()
        s=await S();bs=bl(s,L);old=[x for x in bs if x['period']=='2026-12' and x['void']];new=[x for x in bs if x['period']=='2026-12' and not x['void']]
        ok(len(old)==1 and len(new)==1 and new[0]['amount']==4000 and new[0]['paid']==3800 and old[0]['replacedBy']==[new[0]['no']] and new[0]['replaces']==[old[0]['no']] and old[0]['amount']==3800,
           f"A 改價：原單作廢保留 {old[0]['no']}→{new[0]['no']} 4000，已收 3800 自動轉過去")
        # B cycle change on a quarterly lease: no double billing
        b5=sp(s,'B-05')['id'];await ev(f"()=>rentDlg('{b5}')");await pg.select_option('select[name=tid]','__new');await pg.fill('input[name=nname]','季繳客');await pg.fill('input[name=start]','2026-10-01');await pg.fill('input[name=end]','2027-09-30');await pg.select_option('select[name=cycle]','3');await pg.fill('input[name=ca0]','3000');await ok_()
        s=await S();Q=lz(s,'B-05');bq=[x for x in bl(s,Q) if not x['void']];ok(len(bq)==1 and bq[0]['amount']==9000 and bq[0]['periodEnd']=='2026-12-31',f"B1 季繳開一張 10–12 月 {bq[0]['amount']}")
        await ev(f"()=>leaseEditDlg('{Q['id']}')");await pg.select_option('#dlgB select[name=cycle]','1');await ok_();await close()
        s=await S();ok(len([x for x in bl(s,Q) if not x['void']])==1,'B2 季繳改月繳：已蓋住的 11、12 月不會重複開單')
        # E overpay + refund
        await ev(f"()=>recvDlg('{Q['tenantId']}')");await pg.fill('#dlgB input[name=amount]','9500');await ok_()
        s=await S();ok(cred(s,Q['tenantId'])==500,'E1 多收 500 記為預收')
        await ev(f"()=>refundDlg('{Q['tenantId']}')");await pg.fill('#dlgB input[name=amount]','500');await ok_();await close()
        s=await S();rf=[p for p in s['pays'] if p.get('refund')];ok(cred(s,Q['tenantId'])==0 and rf and rf[0]['amount']==-500,'E2 退還預收：開退款單 '+rf[0]['no'])
        # C notice in the future, then cancel
        s=await S();L5=lz(s,'A-05');e0=L5['end'];await ev(f"()=>endLeaseDlg('{L5['id']}')");await pg.fill('#dlgB input[name=date]','2027-01-20');await pg.dispatch_event('#dlgB input[name=date]','input');print('退租提示:',await pg.inner_text('#endHint'));await ok_()
        s=await S();L5=lz(s,'A-05');ok(L5['status']=='active' and L5['noticeOn'] and L5['end']=='2027-01-20' and sp(s,'A-05')['status']=='rented','C1 預告退租：合約照常生效，車位仍是已租')
        await ev(f"()=>unendLease('{L5['id']}')");await close();s=await S();L5=lz(s,'A-05');ok(L5['end']==e0 and not L5['noticeOn'],'C2 取消退租通知：完約日回復 '+e0)
        # D deposit offset and its reversal
        s=await S();L7=lz(s,'A-07');await ev(f"()=>depDlg('{L7['id']}')");await pg.select_option('#dlgB select[name=type]','扣減');await pg.wait_for_timeout(80);print('扣減預設金額:',await pg.input_value('#dlgB input[name=amount]'))
        await pg.fill('#dlgB input[name=amount]','3800');await ok_();await close()
        s=await S();L7=lz(s,'A-07');dp=[p for p in s['pays'] if p.get('fromDep')];bal=sum((1 if d['type']=='收取' else -1)*d['amount'] for d in L7['dep'])
        ok(dp and dp[0]['amount']==3800 and bal==3800 and any(d.get('payId')==dp[0]['id'] for d in L7['dep']),'D1 按金扣減 3800 沖銷帳單，按金結餘 3800')
        await ev(f"()=>payVoidDlg('{dp[0]['id']}')");await pg.fill('#dlgB input[name=reason]','扣錯');await ok_()
        s=await S();L7=lz(s,'A-07');bal=sum((1 if d['type']=='收取' else -1)*d['amount'] for d in L7['dep']);ok(bal==7600,'D2 沖正抵銷收款，按金扣減一併取消：結餘 '+str(bal))
        # G move A-11 to B-08 today
        s=await S();L11=lz(s,'A-11');await ev(f"()=>moveDlg('{L11['id']}')");await pg.select_option('#dlgB select[name=to]',sp(s,'B-08')['id']);await ok_()
        s=await S();o=[l for l in s['leases'] if l['id']==L11['id']][0];N=lz(s,'B-08');ob=[x for x in bl(s,o) if not x['void'] and x['period']=='2026-12'];nb=[x for x in bl(s,N) if not x['void']]
        nbal=sum((1 if d['type']=='收取' else -1)*d['amount'] for d in N['dep'])
        ok(o['status']=='ended' and o['end']=='2026-12-13' and N['start']=='2026-12-14' and nbal==9000 and sp(s,'A-11')['status']=='vacant' and sp(s,'B-08')['status']=='rented','G1 轉車位：舊約 12-13 完結，新約 12-14 起，按金 9000 轉過去')
        ok(ob and nb and ob[0]['paid']==ob[0]['amount'] and nb[0]['paid']==nb[0]['amount'] and round(ob[0]['amount']+nb[0]['amount'],2)==4500,f"G2 12 月已付 4500 分到兩張單：{ob[0]['amount']} + {nb[0]['amount']}，都已付清")
        # H book next tenant after A-03
        s=await S();a3=sp(s,'A-03');L3=lz(s,'A-03');await ev(f"()=>rentDlg('{a3['id']}')");st=await pg.input_value('input[name=start]');await pg.select_option('select[name=tid]',index=2);await ok_()
        s=await S();ls=[l for l in s['leases'] if l['spaceId']==a3['id'] and l['status']=='active'];ok(len(ls)==2 and st>L3['end'] and sp(s,'A-03')['tenantId']==L3['tenantId'],f'H 預約下一位租戶：{st} 起，現租戶不受影響')
        await ev(f"()=>rentDlg('{a3['id']}')");await pg.wait_for_timeout(100);t=await pg.inner_text('#toast');ok('不定期' in t or await pg.locator('#dlg[open]').count()==1,'H2 再預約時檢查重疊');await close()
        # F void lease
        b6=sp(s,'B-06')['id'];await ev(f"()=>rentDlg('{b6}')");await pg.select_option('select[name=tid]',index=1);await ok_()
        s=await S();L6=lz(s,'B-06');await ev(f"()=>voidLeaseDlg('{L6['id']}')");await pg.fill('#dlgB input[name=reason]','選錯車位');await ok_()
        s=await S();L6=[l for l in s['leases'] if l['id']==L6['id']][0];ok(L6['status']=='void' and all(x['void'] for x in bl(s,L6)) and sp(s,'B-06')['status']=='vacant','F1 撤銷合約：帳單全部作廢，車位空置')
        await ev(f"()=>voidLeaseDlg('{lz(s,'A-04')['id']}')");ok('不能撤銷' in await pg.inner_text('#dlgT'),'F2 有收款的合約不能撤銷');await close()
        # I expiry roll-over on reload
        await ev("()=>{const o=JSON.parse(localStorage.getItem('osm-parking-v1'));const L=o.leases.find(l=>l.no==='L-004');L.end='2026-12-10';localStorage.setItem('osm-parking-v1',JSON.stringify(o))}")
        await pg.reload();await pg.wait_for_timeout(900);s=await S();L4=[l for l in s['leases'] if l['no']=='L-004'][0];ok(L4['status']=='active' and L4['end']=='' and L4['rolledFrom']=='2026-12-10','I 過了完約日自動轉不定期：'+str(L4.get('rolledFrom')))
        await pg.click('[data-view=leases]');await pg.select_option('#flS','todo');await pg.wait_for_timeout(150);await pg.screenshot(path=shot('e2-todo.png'))
        await pg.click('[data-view=bills]');await pg.click('[data-p=mx]');await pg.wait_for_timeout(150);await pg.screenshot(path=shot('e2-mx.png'))
        await pg.click('[data-view=dash]');await pg.wait_for_timeout(150);await pg.screenshot(path=shot('e2-dash.png'))
        print('errors',errs);await b.close()
asyncio.run(main())
