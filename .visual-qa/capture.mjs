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
const publicHost = 'blackstackstudio.com';
const contexts = {};
await mkdir(root, { recursive:true });
try {
  const sitemap = await fetch(new URL('/sitemap.xml', origin)).then(r => {if (!r.ok) throw Error('sitemap '+r.status); return r.text();});
  const routes = [...new Set([...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map(match => new URL(match[1]).pathname))];
  if (!routes.length) throw Error('Empty sitemap');
  for (const width of widths) for (const reduced of [false, true]) {
    contexts[width + ':' + reduced] = await browser.newContext({
      viewport: { width, height:width===390 ? 844 : 900 },
      deviceScaleFactor:1, isMobile:width===390, hasTouch:width===390,
      reducedMotion:reduced?'reduce':'no-preference', locale:'ru-RU',
    });
    await contexts[width + ':' + reduced].route('**/*', async route => {
      const url = new URL(route.request().url());
      if (url.pathname === '/funnel' || url.pathname === '/analytics' || url.pathname === '/collect')
        return route.fulfill({status:204,body:''});
      if (url.origin === origin.origin || url.protocol === 'data:' || url.protocol === 'blob:') return route.continue();
      return route.abort('blockedbyclient');
    });
  }
  const tasks = [];
  for (const width of widths) for (const path of routes) tasks.push([path,width,!homes.has(path)]);
  for (const path of routes.filter(path=>homes.has(path))) tasks.push([path,390,true]);
  const homeTasks = tasks.filter(([path])=>homes.has(path));
  for (const task of homeTasks) await capture(...task);
  const inside = tasks.filter(([path])=>!homes.has(path));
  await Promise.all(Array.from({length:4}, async()=> {
    while (inside.length) {const task=inside.shift(); await capture(...task);}
  }));
  console.log(JSON.stringify({checks:out.length, errors:out.filter(check=>check.errors.length).length,
    host:origin.hostname, homes:out.filter(check=>homes.has(check.path)).map(check=>({path:check.path,width:check.width,reduced:check.reduced, state:check.state, errors:check.errors}))},null,2));
  if (process.env.STRICT_MODE==='true') {
    const problems=out.filter(check=>check.errors.length);
    if(problems.length) process.exitCode=1;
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
      if(homes.has(path) && path==='/') await page.screenshot({path:root+'/'+stem+'-fresh.png',timeout:14000});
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
      if(layout.htmlLang!==lang(path)) check.errors.push('unexpected locale '+layout.htmlLang);
      if(!layout.h1) check.errors.push('missing h1');
      if(layout.width>layout.client+2) check.errors.push('horizontal overflow '+layout.width+'>'+layout.client);
      if((homes.has(path)||path.includes('/services/')) && !layout.bot) check.errors.push('missing bot links');
      await page.screenshot({path:root+'/'+stem+'.png',timeout:14000});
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
      await page.screenshot({path:root+'/'+stem+'-projects.png',timeout:14000});
      if(!reduced && width===1440) {
        if(!check.state.canvas || !check.state.active) check.errors.push('desktop spiral not active');
        else {
          await page.evaluate(({top,height})=>window.scrollTo({top:top+Math.min(height*0.42,5000),behavior:'instant'}),check.state);
          await page.waitForTimeout(1000);
          check.after=await page.locator('#projects').evaluate(el=>({active:el.dataset.active,camera:el.dataset.camera,progress:el.dataset.progress,scroll:scrollY}));
          if(check.after.active===check.state.active && check.after.progress===check.state.progress) check.errors.push('desktop spiral did not advance during scroll');
          await page.screenshot({path:root+'/'+stem+'-projects-advance.png',timeout:14000});
        }
      }
      if(reduced && !check.state.mobileCards) check.errors.push('reduced-motion showcase missing');
      const team=page.locator('#team');
      if(await team.count()) {
        await team.evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}));
        await page.screenshot({path:root+'/'+stem+'-team.png',timeout:14000});
      }
      const services=page.locator('#services');
      if(await services.count()) {
        await services.evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}));
        await page.screenshot({path:root+'/'+stem+'-services.png',timeout:14000});
      }
      await page.evaluate(()=>window.scrollTo({top:document.documentElement.scrollHeight,behavior:'instant'}));
      await page.screenshot({path:root+'/'+stem+'-footer.png',timeout:14000});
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
