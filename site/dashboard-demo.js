'use strict';
/* Demo mode for the dashboard. Every number here is made up in the browser. No network calls, nothing stored. */
(()=>{
const PLAN='starter',TOTAL=100000,LEFT=37570;
const DAILY=[2310,1980,3120,4410,5230,1710,1240,3890,4620,5110,4980,2230,3480,4870]; // credits per day, oldest first
const REQ=[2150,1850,2890,4020,4770,1620,1190,3560,4210,4690,4530,2090,3190,4440];
const LIMITS={free:{concurrent:5,rpm:30},pass:{concurrent:10,rpm:60},starter:{concurrent:25,rpm:120},growth:{concurrent:50,rpm:300},scale:{concurrent:100,rpm:600}};
const NOW=Date.now(),MIN=60000;
const days=()=>DAILY.map((c,i)=>({day:new Date(NOW-(DAILY.length-1-i)*864e5).toISOString().slice(0,10),credits:c,requests:REQ[i]}));
const usage=()=>({plan:PLAN,credits_left:LEFT,credits_total:TOTAL,period_end:Math.floor((NOW+12*864e5)/1000),
 limits:{requests_per_minute:LIMITS[PLAN].rpm,concurrent_scrapes:LIMITS[PLAN].concurrent,batch_urls:100,crawl_pages:1000,saved_pages:1000},saved_pages:412,daily:days()});
const RECEIPT=(u,st)=>({requested_url:u,final_url:u,status:st,content_sha256:'9f2c1a7e04b3d6585ac0e1f7b22d9c4e8a15f3b60d7e92c4a1b8830f5de6a7c1',robots:'allowed',fetched_at:new Date(NOW).toISOString()});
// [minutes ago, endpoint, url, status, ms, credits, receipt?]
const ROWS=[[3,'/v1/scrape','https://www.nytimes.com/2026/12/10/technology/ai-chips.html',200,1340,1],[8,'/v1/scrape','https://docs.stripe.com/payments/checkout',200,980,1],
 [14,'/v1/scrape','https://example-shop.com/products/trail-runner-2',200,3120,3],[21,'/v1/scrape','https://www.acme-hardware.com/old-catalog/hammer-9000',404,610,0],
 [37,'/v1/websearch','best open source vector database 2026',200,1710,1],[52,'/v1/map','https://www.python.org/',200,2240,1],
 [75,'/v1/scrape','https://news.ycombinator.com/item?id=42424242',200,860,1],[110,'/v1/crawl','https://docs.djangoproject.com/en/5.1/',200,640,5],
 [160,'/v1/scrape','https://en.wikipedia.org/wiki/Web_scraping',200,720,1],[240,'/v1/scrape','https://www.reuters.com/world/europe/',200,1480,1],
 [380,'/v1/scrape','https://github.com/vercel/next.js/releases',200,1010,1],[520,'/v1/scrape','https://shop.example.org/cart-abandoned-page',404,540,0]];
const log=()=>ROWS.map(r=>{const o={t:NOW-r[0]*MIN,ep:r[1],url:r[2],status:r[3],ms:r[4],credits:r[5],ok:r[3]<400,receipt:null};if(/scrape/.test(r[1])&&r[3]===200)o.receipt=RECEIPT(r[2],200);return o;});
const KEYS=[['Production agent','rs_live_a81f…c2d9','full',60000,'3 minutes ago','Active'],['Claude Code (laptop)','rs_live_5e0b…7a41','read_only',20000,'2 hours ago','Active'],
 ['Pricing monitor','rs_live_c93d…1f08','no_extract',5000,'yesterday','Active'],['CI smoke test','rs_live_07ab…e5c6','read_only',500,'9 days ago','Active'],['Old staging key','rs_live_f2c4…0b93','full',null,'41 days ago','Revoked']];
const SCOPE={full:'Full: scrape, search, crawl, extract',read_only:'Read only: no crawls or monitors that write',no_extract:'No extract: no AI schema extraction (no extra credits)'};
const NO=()=>{const e=new Error('Demo data only. Sign up free to run this.');e.status=402;throw e;};
const demoApi=async(path,body,opt={})=>{const p=path.split('?')[0],m=opt.method||(body===undefined?'GET':'POST');
 if(m==='GET'){
  if(p==='/api/account')return{plan:PLAN,active:true,credits_left:LEFT,credits_total:TOTAL,period_end:usage().period_end};
  if(p==='/v1/usage')return usage();
  if(p==='/v1/monitor')return{monitors:[{id:'m1',url:'https://competitor.example.com/pricing',interval_seconds:86400,last_change:Math.floor((NOW-6*3600e3)/1000)},{id:'m2',url:'https://docs.example.com/changelog',interval_seconds:3600,last_change:null}]};
  if(p==='/v1/packages')return{packages:[{id:'sec-filings',description:'Recent SEC filings for a company'},{id:'weather',description:'Forecast and alerts for a location'},{id:'treasury-rates',description:'Current US Treasury yields'}]};
  if(p==='/v1/webhooks/deliveries')return{data:[{id:'d1',created:new Date(NOW-2*3600e3).toISOString().slice(0,16).replace('T',' '),event:'crawl.completed',status:'delivered',http_status:200,duration_ms:212},{id:'d2',created:new Date(NOW-26*3600e3).toISOString().slice(0,16).replace('T',' '),event:'monitor.changed',status:'failed',http_status:503,duration_ms:5004}]};
  if(p==='/api/status')return{status:'ok',note:'Sample response (demo)'};
  if(p==='/v2/search/status')return{providers:[{name:'SearXNG (ours)',state:'up',configured:true},{name:'Internet Archive fallback',state:'up',configured:true}]};
 }
 if(p==='/v1/search'&&m==='POST')return{scope:'Sample saved pages (demo)',results:[{url:'https://docs.stripe.com/payments/checkout',title:'Stripe Checkout',snippet:'Build a low-code payment page...'},{url:'https://en.wikipedia.org/wiki/Web_scraping',title:'Web scraping',snippet:'Web scraping is data scraping used for extracting data from websites...'}]};
 return NO();};
const notice=()=>toast('Sign up free to use this.');
const tipBtn=(label,cls)=>`<button class="btn ${cls||'sec'} sm" type="button" data-demo data-tip="Sign up free to use this" aria-label="${label}. Sign up free to use this">${label}</button>`;
const wireDemo=el=>el.querySelectorAll('[data-demo]').forEach(b=>b.onclick=notice);
function keysPage(el){
 el.innerHTML=head('API keys','Sample keys. Each key has its own name, scope and monthly cap.')+`<div class="card"><div class="row" style="margin-bottom:8px"><h2 class="grow" style="margin:0">Keys</h2>${tipBtn('Create key','')}</div><div class="tw"><table><thead><tr><th>Name</th><th>Key</th><th>Scope</th><th>Monthly cap</th><th>Last used</th><th>Status</th><th></th></tr></thead><tbody>${KEYS.map(k=>`<tr><td><b>${esc(k[0])}</b></td><td class="mono">${esc(k[1])}</td><td><span class="pill" title="${esc(SCOPE[k[2]])}">${k[2]}</span></td><td>${k[3]?fmt(k[3])+' credits':'No cap'}</td><td>${esc(k[4])}</td><td><span class="pill ${k[5]==='Active'?'ok':'bad'}">${k[5]}</span></td><td>${k[5]==='Active'?tipBtn('Rotate')+' '+tipBtn('Revoke'):''}</td></tr>`).join('')}</tbody></table></div>
 <p class="small muted">Scopes: <b>full</b> runs everything. <b>read_only</b> cannot start crawls or monitors. <b>no_extract</b> cannot run AI extraction, so it never spends the extra 150 credits.</p></div>`;wireDemo(el);}
function settingsPage(el){
 const used=TOTAL-LEFT,pc=Math.round(used/TOTAL*100),A=[[50,'Sent 4 days ago'],[80,'Not reached yet'],[100,'Not reached yet']];
 el.innerHTML=head('Settings','Sample plan, limits and alerts.')+`<div class="card"><h2>Plan</h2><p>Starter · Active · $49 a month · ${fmt(TOTAL)} credits · Saved pages 412 of 1,000</p>${tipBtn('Manage billing','')}</div>
 <div class="card"><h2>Rate limits and concurrency by plan</h2><div class="tw"><table><thead><tr><th>Plan</th><th>Credits a month</th><th>Requests a minute</th><th>Concurrent scrapes</th></tr></thead><tbody>${[['free','Free','1,500'],['pass','Project Pass','10,000'],['starter','Starter','100,000'],['growth','Growth','500,000'],['scale','Scale','1,000,000']].map(r=>`<tr${r[0]===PLAN?' style="color:var(--accent)"':''}><td><b>${r[1]}</b>${r[0]===PLAN?' (yours)':''}</td><td>${r[2]}</td><td>${LIMITS[r[0]].rpm}</td><td>${LIMITS[r[0]].concurrent}</td></tr>`).join('')}</tbody></table></div><p class="small muted">Sample figures for this demo.</p></div>
 <div class="card"><h2>Usage alerts</h2><p class="muted small" style="margin-top:0">Emails at 50, 80 and 100 percent of your credits. You are at ${pc}%.</p><div class="tw"><table><thead><tr><th>Alert</th><th>Status</th><th></th></tr></thead><tbody>${A.map(a=>`<tr><td>At ${a[0]}%</td><td><span class="pill ${pc>=a[0]?'ok':'warn'}">${a[1]}</span></td><td>${tipBtn('Edit')}</td></tr>`).join('')}</tbody></table></div></div>
 <div class="grid2">${comingCard('Spend cap','Plans already stop at zero credits and never bill overage.')}${comingCard('Team members','Invites and shared workspaces are not built.')}</div>`;wireDemo(el);}
window.AFL_DEMO={api:demoApi,log,pages:{keys:keysPage,settings:settingsPage}};
})();
