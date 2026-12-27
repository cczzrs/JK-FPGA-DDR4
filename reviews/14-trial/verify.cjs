// 打开编辑器实测：加载、拖动、旋转、换面、撤销、屏幕折返、飞线、导出；同时导出图片。
const {chromium}=require('playwright-core'),assert=require('node:assert/strict'),path=require('path'),fs=require('fs'),{pathToFileURL}=require('url')
;(async()=>{
 const br=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,args:['--disable-background-networking']})
 const tmp=path.resolve(__dirname,'../../build/14'),n=fs.readFileSync(path.join(__dirname,'placement.csv'),'utf8').trim().split('\n').length-1
 try{
  for(const ext of ['html','svg']){
   const pg=await br.newPage({viewport:{width:1440,height:900},acceptDownloads:true});pg.setDefaultTimeout(8000)
   const err=[];pg.on('pageerror',e=>err.push(e.stack));pg.on('request',r=>{if(/^https?:/.test(r.url()))err.push(r.url())})
   await pg.goto(pathToFileURL(path.join(__dirname,'JK-FPGA-layout.'+ext)).href);await pg.waitForSelector('#editor.live')
   assert.equal(await pg.locator('.item').count(),n)
   const T=k=>pg.locator('#'+k).textContent(),tr=k=>pg.locator('#p-'+k).getAttribute('transform')
   const num=await T('num');console.log(ext,'冲突',num,'状态',await T('status'),'|',await T('dsNote'))
   if(num!=='0'){await pg.click('#check');console.log(await pg.locator('#list button').evaluateAll(a=>a.slice(0,20).map(b=>b.title)));await pg.click('#channels')}
   for(const k of ['PARLIO','POWER','AIN','LED','SLOW']){await pg.selectOption('#family',k);console.log(k,'端点直距 平均',await T('avg'),'最长',await T('max'));await pg.click('#segments');console.log('  分段合计 平均',await T('avg'),'最长',await T('max'));await pg.click('#direct')}
   if(ext==='html'){
    await pg.selectOption('#family','CORE');await pg.screenshot({path:path.join(tmp,'ui-front.png')})
    await pg.click('#both');await pg.selectOption('#family','POWER');await pg.click('#segments');await pg.screenshot({path:path.join(tmp,'ui-both.png')});await pg.click('#direct')
    await pg.click('#all');await pg.fill('#search','U1063');await pg.press('#search','Enter');assert.equal(await T('ref'),'U1063');await pg.fill('#search','');await pg.click('#front')
    const a=await tr('SW6'),b=await pg.locator('#p-SW6 .hit').boundingBox()
    const t0=Date.now();await pg.mouse.move(b.x+b.width/2,b.y+b.height/2);await pg.mouse.down();await pg.mouse.move(b.x+60,b.y+40,{steps:6});await pg.mouse.up();console.log('拖动 6 步用时 ms',Date.now()-t0)
    assert.notEqual(await tr('SW6'),a);await pg.keyboard.press('r');assert.match(await tr('SW6'),/rotate\(90\)/);await pg.keyboard.press('f');assert.equal(await pg.locator('#parts-B #p-SW6').count(),1)
    for(let i=0;i<3;i++)await pg.keyboard.press('Control+z');assert.equal(await tr('SW6'),a);assert.equal(await T('num'),num)
    const [dl]=await Promise.all([pg.waitForEvent('download'),pg.selectOption('#export','csv')]);const f=path.join(tmp,'export.csv');await dl.saveAs(f);assert.equal(fs.readFileSync(f,'utf8').trim().split(/\r?\n/).length,n+1)
    const [d2]=await Promise.all([pg.waitForEvent('download'),pg.click('#save')]);const g=path.join(tmp,'saved.svg');await d2.saveAs(g);await pg.setInputFiles('#file',g);await pg.waitForTimeout(300);assert.match(await T('toastText'),/已导入/)
   }
   assert.deepEqual(err,[]);await pg.close()
  }
  const pg=await br.newPage({viewport:{width:2400,height:940}});await pg.goto(pathToFileURL(path.join(__dirname,'pair.svg')).href)
  await pg.evaluate(()=>{const s=document.documentElement;s.setAttribute('width','100%');s.setAttribute('height','100%')});await pg.screenshot({path:path.join(__dirname,'pair.png')})
  console.log('通过')
 }finally{await br.close()}
})().catch(e=>{console.error(e);process.exit(1)})
