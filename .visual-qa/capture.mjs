import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import { chromium } from 'playwright';

const origin = new URL(process.env.SITE_URL || 'http://127.0.0.1:8888');
const root = process.env.OUTDIR || 'visual-artifacts';
const widths = [1440, 390];
const homes = new Set(['/', '/en/', '/uk/', '/ka/']);
const out = [];
const browser = await chromium.launch({
  args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-dev-shm-usage'],
});

const key = path => path.replace(/^\//, '').replace(/\/$/, '').replaceAll('/', '__') || 'home-ru';
const lang = path => /^\/(en|uk|ka)(\/|$)/.exec(path)?.[1] || 'ru';
const contexts = {};
await mkdir(root, { recursive:true });
try {
  const sitemap = await fetch(new URL('/sitemap.xml', origin)).then(r => {if (!r.ok) throw Error('sitemap '+r.status); return r.text();});
  const routes = [...new Set([...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map(match => new URL(match[1]).pathname))];
  if (routes.length!==66) throw Error('Expected the revised 66-page sitemap, got '+routes.length);
  for (const width of widths) for (const reduced of [false, true]) {
    contexts[width + ':' + reduced] = await browser.newContext({
      viewport: { width, height:width===390 ? 844 : 900 },
      deviceScaleFactor:1, isMobile:width===390, hasTouch:width===390,
      reducedMotion:reduced?'reduce':'no-preference', locale:'ru-RU',
    });
    await contexts[width + ':' + reduced].route('**/*', async route => {
      const url = new URL(route.request().url());
      if (route.request().method() === 'POST' || url.pathname === '/funnel' || url.pathname === '/analytics' || url.pathname === '/collect')
        return route.fulfill({status:204,body:''});
      if (url.origin === origin.origin || url.protocol === 'data:' || url.protocol === 'blob:') return route.continue();
      return route.abort('blockedbyclient');
    });
  }
  const tasks = [];
  for (const width of widths) for (const path of routes) tasks.push([path,width,!homes.has(path)]);
  for (const path of routes.filter(path=>homes.has(path))) tasks.push([path,390,true]);
  const homeTasks = tasks.filter(([path])=>homes.has(path));
  if (process.env.QA_SCOPE==='probe') await capture('/',1440,false);
  else if (!['sitemap','fallback'].includes(process.env.QA_SCOPE)) for (const task of homeTasks) await capture(...task);
  const inside = ['home','probe','fallback'].includes(process.env.QA_SCOPE) ? [] : tasks.filter(([path])=>!homes.has(path));
  await Promise.all(Array.from({length:4}, async()=> {
    while (inside.length) {const task=inside.shift(); await capture(...task);}
  }));
  console.log(JSON.stringify({checks:out.length, errors:out.filter(check=>check.errors.length).length,
    host:origin.hostname, homes:out.filter(check=>homes.has(check.path)).map(check=>({path:check.path,width:check.width,reduced:check.reduced, state:check.state, errors:check.errors}))},null,2));
  if (['home','probe','fallback'].includes(process.env.QA_SCOPE)) await fallbackTest();
  if (process.env.VERIFY_CONSENT==='true') await consentTest();
  if (process.env.STRICT_MODE==='true') {
    const problems=out.filter(check=>check.errors.length);
    if(problems.length) process.exitCode=1;
  }

  async function fallbackTest() {
    const context=await browser.newContext({viewport:{width:1440,height:900},javaScriptEnabled:false,locale:'ru-RU'});
    const page=await context.newPage();
    await context.route('**/*',route=>new URL(route.request().url()).origin===origin.origin ? route.continue() : route.abort('blockedbyclient'));
    await page.goto(new URL('/#projects',origin).toString(),{waitUntil:'load'});
    const photos=await page.locator('#projects img').count();
    const cssClass=await page.locator('#projects').getAttribute('class');
    const heading=await page.locator('#projects h2').first().textContent();
    const panel=page.locator('#projects .project-fallback');
    const poster=panel.locator('img').first();
    await panel.scrollIntoViewIfNeeded({timeout:5000});
    const visibility=await poster.evaluate(async img=>{
      await Promise.race([img.decode().catch(()=>{}),new Promise(resolve=>setTimeout(resolve,3500))]);
      const r=img.getBoundingClientRect();
      const y=Math.max(0,Math.min(innerHeight-1,Math.round(r.y+r.height/2)));
      const hit=document.elementFromPoint(r.x+r.width/2,y);
      return {top:r.top,width:r.width,loaded:img.naturalWidth,covered:hit!==img,hit:hit?.tagName,
        loader:getComputedStyle(document.getElementById('loader')).display};
    });
    await panel.screenshot({path:root+'/1440-home-ru-projects-no-js.png',timeout:12000});
    await writeFile(root+'/fallback-check.json',JSON.stringify({photos,cssClass,heading,visibility},null,2)+'\n');
    await context.close();
    if(photos!==15) throw Error('Expected 15 public project photos without scripts, saw '+photos);
    assert.ok(visibility.loaded>0 && visibility.loader==='none', JSON.stringify(visibility));

  }

  async function consentTest() {
    const context=await browser.newContext({viewport:{width:390,height:844},locale:'ru-RU'});
    const page=await context.newPage();
    const eventLog=[];
    await context.route('**/*',async route=>{
      const req=route.request(),url=new URL(req.url());
      if(req.method()==='POST') {
        eventLog.push({url:url.origin+url.pathname,body:req.postDataJSON()});
        return route.fulfill({status:204,body:'',headers:{'Access-Control-Allow-Origin':origin.origin}});
      }
      if(url.origin===origin.origin || url.protocol==='data:' || url.protocol==='blob:') return route.continue();
      return route.abort('blockedbyclient');
    });
    await page.goto(new URL('/services/telegram-bots/',origin).toString(),{waitUntil:'domcontentloaded'});
    const endpoint=await page.locator('meta[name="blackstack-funnel"]').getAttribute('content',{timeout:5000});
    assert.ok(endpoint,'measurement meta present');
    await page.waitForTimeout(250);
    assert.equal(eventLog.length,0,'no measurement on first visit');
    const reject=page.locator('#privacyNotice button').first();
    await reject.click();
    await page.waitForTimeout(150);
    assert.equal(eventLog.length,0,'no measurement after essential-only consent');
    const open=page.locator('[data-privacy-settings]').first();
    await open.click();
    const choice=page.locator('#privacySettings input[name="measurement"]');
    await choice.check();
    await page.locator('#privacySettings button').nth(1).click();
    const bot=page.locator('a[href*="t.me/blackstackstudio_bot"]').first();
    await bot.evaluate(link=>{
      link.addEventListener('click',event=>event.preventDefault(),{once:true});
      link.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}));
    });
    await page.waitForTimeout(350);
    assert.deepEqual(eventLog.map(row=>row.body?.event),['page_view','cta_click']);
    assert.equal(eventLog[1].body.target,'bot');
    assert.ok(eventLog.every(row=>row.url===endpoint),'all intercepted events point to configured collector');
    assert.ok(eventLog.every(row=>Object.keys(row.body).sort().join(',')==='device,event,lang,page,referral,target'));
    await open.click();
    await choice.uncheck();
    await page.locator('#privacySettings button').nth(1).click();
    await page.reload({waitUntil:'domcontentloaded'});
    await page.waitForTimeout(200);
    assert.equal(eventLog.length,2,'no further requests after withdrawal');
    await writeFile(root+'/consent-check.json',JSON.stringify({passed:true,events:eventLog},null,2)+'\n');
    await context.close();
  }

  async function capture(path, width, reduced) {
    const context = contexts[width + ':' + reduced];
    const page = await context.newPage();
    const stem = width + '-' + key(path) + (reduced && homes.has(path) ? '-reduced' : '');
    const check = {path, width, reduced, lang:lang(path), stem, errors:[], requestedMeasurement:[]};
    out.push(check);
    page.on('pageerror', e=>check.errors.push('pageerror '+e.message));
    page.on('console', msg=>{if(msg.type()==='error' && /Portfolio scene unavailable|WebGLRenderer|Cannot|Uncaught/.test(msg.text())) check.errors.push('console '+msg.text());});
    page.on('request', req=>{if(req.method()==='POST' && /funnel|stats|analytics|collect/i.test(req.url())) check.requestedMeasurement.push(new URL(req.url()).origin+new URL(req.url()).pathname);});
    page.on('response', response=>{
      const u=new URL(response.url());
      if(u.origin===origin.origin && response.status()>=400 && !u.pathname.endsWith('favicon.ico')) check.errors.push('http '+response.status()+' '+u.pathname);
    });
    try {
      const response=await page.goto(new URL(path,origin).toString(), {waitUntil:'domcontentloaded', timeout:25000});
      check.status=response.status();
      assert.equal(check.status,200);
      await page.evaluate(()=>Promise.race([document.fonts.ready, new Promise(r=>setTimeout(r,1600))]));
      if(homes.has(path) && path==='/') await page.screenshot({path:root+'/'+stem+'-fresh.png',timeout:30000});
      await page.evaluate(()=>window.BlackStackPrivacy?.setConsent?.({preferences:false,attribution:false, externalMedia:false,measurement:false}));
      const layout=await page.evaluate(()=>({
        htmlLang:document.documentElement.lang,
        h1:document.querySelector('h1')?.textContent?.trim(),
        width:document.documentElement.scrollWidth,
        client:document.documentElement.clientWidth,
        bot:Array.from(document.querySelectorAll('a[href*="t.me/blackstack"]')).filter(a=>a.href.includes('studio_bot')).length,
        title:document.title,
      }));
      check.layout=layout;
      if (path.endsWith('/design/')) {
        const images = page.locator('.art-card img, .work-card img');
        await images.first().waitFor({state:'attached',timeout:9000});
        await page.waitForFunction(()=>Array.from(document.querySelectorAll('.art-card img, .work-card img'))
          .some(img=>img.complete && img.naturalWidth>0), {}, {timeout:14000});
        check.galleryLoaded=await images.evaluateAll(imgs=>imgs.filter(img=>img.complete && img.naturalWidth>0).length);
      }

      if(layout.htmlLang!==lang(path)) check.errors.push('unexpected locale '+layout.htmlLang);
      if(!layout.h1) check.errors.push('missing h1');
      if(layout.width>layout.client+2) check.errors.push('horizontal overflow '+layout.width+'>'+layout.client);
      if((homes.has(path)||path.includes('/services/')) && !layout.bot) check.errors.push('missing bot links');
      await page.screenshot({path:root+'/'+stem+'.png',timeout:30000});
      if(!homes.has(path)) return;
      const projects=page.locator('#projects');
      await projects.evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}));
      if (reduced) {
        await page.locator('.portfolio-mobile__card, .bs-spiral__grid > *, .project-fallback ul li').first().waitFor({state:'attached',timeout:5000});
      } else {
        try {
          await page.waitForFunction(()=>document.querySelector('#projects canvas.bs-spiral__webgl') &&
            document.getElementById('projects')?.dataset.active, { }, {timeout:9500});
        } catch {}
      }
      check.state=await page.locator('#projects').evaluate(el=>({
        class:el.className, text:el.innerText.slice(0,800), active:el.dataset.active,
        camera:el.dataset.camera, progress:el.dataset.progress,
        canvas:!!el.querySelector('canvas.bs-spiral__webgl'),
        mobileCards:el.querySelectorAll('.portfolio-mobile__card').length,
        fallbackCards:el.querySelectorAll('.project-fallback li').length,
        top:Math.round(el.getBoundingClientRect().top+scrollY), height:Math.round(el.getBoundingClientRect().height),
      }));
      await page.screenshot({path:root+'/'+stem+'-projects.png',timeout:30000});
      if(!reduced && width===1440) {
        if(!check.state.canvas || !check.state.active) check.errors.push('desktop spiral not active');
        else {
          await page.evaluate(({top,height})=>window.scrollTo({top:top+Math.min(height*0.42,5000),behavior:'instant'}),check.state);
          try {
            await page.waitForFunction(({active,progress})=>{
              const scene=document.getElementById('projects');
              return scene.dataset.active!==active || Math.abs(Number(scene.dataset.progress)-Number(progress))>.15;
            },check.state,{timeout:13000});
          } catch {}
          await page.screenshot({path:root+'/'+stem+'-projects-advance.png',timeout:30000});
          check.after=await page.locator('#projects').evaluate(el=>({active:el.dataset.active,camera:el.dataset.camera,progress:el.dataset.progress,scroll:scrollY}));
          if(check.after.active===check.state.active && check.after.progress===check.state.progress) check.errors.push('desktop spiral did not advance during scroll');
        }
      }
      if(reduced && !check.state.mobileCards) check.errors.push('reduced-motion showcase missing');
      const team=page.locator('#team');
      if(await team.count()) {
        await team.evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}));
        await page.screenshot({path:root+'/'+stem+'-team.png',timeout:30000});
      }
      const services=page.locator('#services');
      if(await services.count()) {
        await services.evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}));
        await page.screenshot({path:root+'/'+stem+'-services.png',timeout:30000});
      }
      await page.evaluate(()=>window.scrollTo({top:document.documentElement.scrollHeight,behavior:'instant'}));
      await page.screenshot({path:root+'/'+stem+'-footer.png',timeout:30000});
    } catch(error) {check.errors.push(error.message);}
    finally {
      if(check.requestedMeasurement.length) check.errors.push('measurement attempted without consent');
      await page.close();
    }
  }
} finally {
  await writeFile(root+'/checks.json', JSON.stringify(out,null,2)+'\n');
  await browser.close();
}
