'use strict';
/* Apex Flow Web Scraper dashboard. Every number comes from the hosted API or from calls made in this tab.
   Widgets whose backend is not live are labelled "Coming". API key lives in this tab's memory only. */
const BASE='https://webscraper.apexflowlabs.com';
const $=id=>document.getElementById(id);
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=n=>Number(n||0).toLocaleString();
const S={key:'',acct:null,usage:null,log:[],done:JSON.parse(sessionStorage.getItem('afl_done')||'{}'),tool:sessionStorage.getItem('afl_tool')||'claude-code'};
const PRICE={pass:0.0005,starter:0.00049,growth:0.0004,scale:0.00036}; // list USD per credit, from the pricing page
const PKEYS=[ // platform keys the connector layer reads (src/connectors/apis.py); the server never stores them
 ['github','GitHub','Higher rate limits on repos, issues and releases'],['youtube','YouTube','Video and channel details from the official API'],
 ['reddit','Reddit','Posts and threads through the official API'],['stackexchange','Stack Exchange','Higher question and answer limits'],
 ['mastodon','Mastodon','Reads from servers that ask for a token'],['coingecko','CoinGecko','Coin prices with your own quota'],
 ['guardian','The Guardian','Article search and text from its open API'],['nyt','New York Times','Article search from its official API'],
 ['meta','Meta (Instagram, Facebook)','Public page data from the Graph API']];
let pk=JSON.parse(localStorage.getItem('afl_pk')||sessionStorage.getItem('afl_pk')||'{}');
const savePk=remember=>{if(S.demo)return;const s=JSON.stringify(pk);sessionStorage.setItem('afl_pk',s);if(remember)localStorage.setItem('afl_pk',s);else localStorage.removeItem('afl_pk');};
const pkHeader=()=>Object.entries(pk).filter(([,v])=>v).map(([k,v])=>k+'='+v).join('; ');
const mark=k=>{S.done[k]=1;if(S.demo)return;sessionStorage.setItem('afl_done',JSON.stringify(S.done));};
const saveTool=()=>{if(!S.demo)sessionStorage.setItem('afl_tool',S.tool);};
const soon=t=>`<span class="soon" title="${esc(t||'Not live yet')}">Coming</span>`;

function toast(m){const t=$('toast');t.textContent=m;t.hidden=false;clearTimeout(toast.t);toast.t=setTimeout(()=>t.hidden=true,4000);}
async function copy(text,btn){try{await navigator.clipboard.writeText(text)}catch{const a=document.createElement('textarea');a.value=text;document.body.append(a);a.select();document.execCommand('copy');a.remove();}
 if(btn){const o=btn.textContent;btn.textContent='Copied';setTimeout(()=>btn.textContent=o,1400);}}

async function api(path,body,opt={}){
 if(S.demo)return window.AFL_DEMO.api(path,body,opt);
 const t0=performance.now(),h={Authorization:'Bearer '+S.key,...(opt.headers||{})};
 if(body!==undefined)h['Content-Type']='application/json';
 let r,d={};
 try{r=await fetch(path,{method:opt.method||(body===undefined?'GET':'POST'),headers:h,body:body===undefined?undefined:JSON.stringify(body)});d=await r.json().catch(()=>({}));}
 catch(e){if(!opt.quiet)logCall(path,0,performance.now()-t0,0,null,false);throw new Error('Network error. Check your connection and try again.');}
 const ms=performance.now()-t0,cr=d.credits_used??d.creditsUsed??d.metadata?.creditsUsed??0;
 if(!opt.quiet)logCall(path,r.status,ms,cr,d.result?.receipt||d.receipt||d.data?.receipt||null,r.ok);
 if(!r.ok){const e=new Error(d.error||d.message||('Request failed ('+r.status+')'));e.status=r.status;e.body=d;throw e;}
 return d;}
function logCall(path,status,ms,credits,receipt,ok){S.log.unshift({t:Date.now(),ep:path.split('?')[0],status,ms,credits:+credits||0,receipt,ok});S.log=S.log.slice(0,200);}
const pct=(a,p)=>{if(!a.length)return null;const s=[...a].sort((x,y)=>x-y);return s[Math.min(s.length-1,Math.ceil(p*s.length)-1)];};

async function refresh(){
 S.acct=await api('/api/account',undefined,{quiet:true});
 try{S.usage=await api('/v1/usage',undefined,{quiet:true});}catch{S.usage=null;}
 renderSide();}
const plan=()=>S.acct?.plan||'free';
const left=()=>S.acct?.credits_left??S.usage?.credits_left??0;
const total=()=>S.acct?.credits_total||S.usage?.credits_total||0;
const perCredit=()=>PRICE[plan()]||null;

/* ---------- navigation ---------- */
const NAV=[
 ['setup','Setup Agent'],['overview','Overview'],['data','Data packages'],
 ['G','Playground'],['scrape','Scrape a web page'],['search','Search the web'],['map','Map a site'],['crawl','Crawl entire website'],['monitor','Monitor the web'],
 ['parse','Parse a file','soon'],['interact','Interact with a page','soon'],['agent','Agent','soon'],
 ['G','Account'],['activity','Activity log'],['receipts','Receipts'],['webhooks','Webhooks'],['usage','Usage'],['keys','API keys'],['status','Status and benchmark'],['settings','Settings']];
const route=()=>(location.hash.replace('#/','')||'setup').split('?')[0];
const maskKey=k=>k?k.slice(0,8)+'…'+k.slice(-4):'';
function renderSide(){
 const r=route(),used=Math.max(0,total()-left()),p=total()?Math.min(100,used/total()*100):0;
 $('side').innerHTML=`<div class="brand"><i></i><span>Apex Flow<br><small class="muted">Web Scraper</small></span></div>
 <div class="team"><span>Personal workspace</span>${soon('Teams are not live yet')}</div>
 <nav aria-label="Pages">${NAV.map(n=>n[0]==='G'?`<div class="grp">${n[1]}</div>`:`<a class="nav" href="#/${n[0]}" ${r===n[0]?'aria-current="page"':''}>${n[1]}${n[2]==='soon'?soon():''}</a>`).join('')}</nav>
 <div id="bottom"><div class="card" style="margin:0 0 10px;padding:14px"><div class="small muted">Credits left</div><div style="font-size:22px;font-weight:800">${fmt(left())}</div>
 <div class="meter"><b style="width:${100-p}%"></b></div><div class="small muted">${esc(plan())} plan${S.acct?.period_end?' · renews '+new Date(S.acct.period_end*1000).toLocaleDateString():''}</div>
 <a class="btn sm" style="margin-top:8px" href="/#pricing">${['free','pass'].includes(plan())?'Upgrade':'Plans'}</a></div>
 <div class="small muted" style="padding:0 6px">Key <span class="mono">${esc(maskKey(S.key))}</span> · <a href="#" id="logout">Sign out</a></div></div>`;
 $('logout').onclick=e=>{e.preventDefault();if(S.demo){location.assign('/dashboard.html');return;}S.key='';S.acct=null;S.usage=null;S.log=[];$('app').hidden=true;$('login').hidden=false;};
}
function view(){const r=route();if(!S.key)return;renderSide();$('side').classList.remove('open');$('menu').setAttribute('aria-expanded','false');const sc=$('scrim');if(sc)sc.remove();
 const fn=PAGES[r]||PAGES.setup;$('view').innerHTML='';Promise.resolve(fn($('view'))).catch(e=>{$('view').innerHTML=`<div class="card"><h2>Something went wrong</h2><p>${esc(e.message)}</p></div>`;});$('main').focus({preventScroll:true});scrollTo(0,0);}
addEventListener('hashchange',view);

/* ---------- shared pieces ---------- */
const head=(t,l,extra)=>`<h1>${t}</h1><p class="lede">${l}</p>${extra||''}`;
const cbox=(text,id)=>`<div class="copybox"><pre ${id?`id="${id}"`:''}>${esc(text)}</pre><button class="btn sm" data-copy="${esc(text)}" type="button">Copy</button></div>`;
function wire(root){root.querySelectorAll('[data-copy]').forEach(b=>{if(!b.onclick)b.onclick=()=>copy(b.dataset.copy,b);});}
function lineChart(days,key,color,label){ // area chart from real daily rows
 if(!days.length)return '<div class="empty">No usage in this period yet.</div>';
 const W=640,H=190,P=34,max=Math.max(1,...days.map(d=>d[key])),x=i=>P+(W-P-10)*(days.length===1?0.5:i/(days.length-1)),y=v=>H-24-(H-44)*v/max;
 const pts=days.map((d,i)=>[x(i),y(d[key])]),line=pts.map(p=>p.join(',')).join(' ');
 return `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}"><line x1="${P}" y1="${H-24}" x2="${W-10}" y2="${H-24}" stroke="#16323e"/><text x="2" y="${y(max)+4}">${fmt(max)}</text><text x="2" y="${H-20}">0</text>
 <polygon points="${P},${H-24} ${line} ${pts[pts.length-1][0]},${H-24}" fill="${color}" opacity=".18"/><polyline points="${line}" fill="none" stroke="${color}" stroke-width="2.2"/>
 ${pts.map((p,i)=>`<circle cx="${p[0]}" cy="${p[1]}" r="3" fill="${color}"><title>${esc(days[i].day)}: ${fmt(days[i][key])}</title></circle>`).join('')}
 <text x="${P}" y="${H-6}">${esc(days[0].day.slice(5))}</text><text x="${W-40}" y="${H-6}">${esc(days[days.length-1].day.slice(5))}</text></svg>`;}
function daysFull(n){ // fill missing days with zero so the chart tells the truth
 const map=Object.fromEntries((S.usage?.daily||[]).map(d=>[d.day,d])),out=[],now=new Date();
 for(let i=n-1;i>=0;i--){const d=new Date(now-i*864e5),k=d.toISOString().slice(0,10);out.push({day:k,credits:map[k]?.credits||0,requests:map[k]?.requests||0});}return out;}
const sum=(a,k)=>a.reduce((s,x)=>s+(x[k]||0),0);
function comingCard(title,why){return `<div class="card ph"><h3>${title} ${soon()}</h3><p class="muted small" style="margin:0">${why}</p></div>`;}

/* ---------- agent setup ---------- */
const TOOLS=[['claude-code','Claude Code'],['cursor','Cursor'],['codex','Codex'],['chatgpt','ChatGPT'],['claude-desktop','Claude Desktop'],['gemini','Gemini'],['grok','Grok Build'],['vscode','VS Code'],['windsurf','Windsurf'],['cline','Cline'],['n8n','n8n, Make, Zapier'],['langchain','LangChain'],['llamaindex','LlamaIndex'],['curl','cURL'],['python','Python'],['node','Node.js']];
function snippet(t,K){const U=BASE+'/v1/mcp';
 const m={
 'claude-code':['Open a terminal and paste this one line. Then restart Claude Code.',`claude mcp add --transport http apex-scraper ${U} --header "Authorization: Bearer ${K}"`],
 'cursor':['Open .cursor/mcp.json in your project (or ~/.cursor/mcp.json for every project) and paste this.',`{\n  "mcpServers": {\n    "apex-scraper": {\n      "url": "${U}",\n      "headers": { "Authorization": "Bearer ${K}" }\n    }\n  }\n}`],
 'codex':['Paste these two lines in your terminal. The first saves your key for this session.',`export APEX_SCRAPER_API_KEY=${K}\ncodex mcp add apex-scraper --url ${U} --bearer-token-env-var APEX_SCRAPER_API_KEY`],
 'chatgpt':['The ChatGPT app only takes MCP servers that use OAuth or no sign-in, so use a custom GPT instead. Create a GPT, open Configure, Actions, Create new action, and import this address. Then set Authentication to API Key, Auth Type Bearer, and paste your key.',`Import URL:  ${BASE}/openapi.json
Authentication:  API Key, Bearer
Key:  ${K}`],
 'gemini':['Add this to ~/.gemini/settings.json (Gemini CLI). Then restart it.',`{
  "mcpServers": {
    "apex-scraper": {
      "httpUrl": "${U}",
      "headers": { "Authorization": "Bearer ${K}" }
    }
  }
}`],
 'windsurf':['Create .devin/mcp_config.json in your project (or ~/.config/devin/mcp_config.json for every project) and paste this. Keep a real key in .devin/mcp_config.local.json so it stays out of version control.',`{
  "mcpServers": {
    "apex-scraper": {
      "url": "${U}",
      "headers": { "Authorization": "Bearer ${K}" }
    }
  }
}`],
 'cline':['Paste this in a terminal.',`cline mcp add apex-scraper ${U} --transport http \
  --header "Authorization: Bearer ${K}" --yes`],
 'llamaindex':['Install the adapter, then paste the code (async).',`pip install llama-index-tools-mcp

from llama_index.tools.mcp import BasicMCPClient, McpToolSpec
client = BasicMCPClient("${U}", headers={"Authorization": "Bearer ${K}"})
tools = await McpToolSpec(client=client).to_tool_list_async()`],
 'claude-desktop':['Open Settings, Developer, Edit Config. Paste this into claude_desktop_config.json. You need Node.js. Restart the app.',`{\n  "mcpServers": {\n    "apex-scraper": {\n      "command": "npx",\n      "args": ["-y","mcp-remote","${U}","--header","Authorization:\${AUTH_HEADER}"],\n      "env": { "AUTH_HEADER": "Bearer ${K}" }\n    }\n  }\n}`],
 'grok':['Add a remote MCP server in Grok Build with this address and header. We have no tested guide for Grok Build yet, so check its own help for the exact screen.',`Server URL:  ${U}\nHeader:      Authorization: Bearer ${K}`],
 'vscode':['Create .vscode/mcp.json and paste this. VS Code will ask for your key once. Paste the key from step 1 when it asks.',`{\n  "inputs": [{ "type": "promptString", "id": "apex-scraper-key", "description": "Apex Flow Web Scraper API key", "password": true }],\n  "servers": {\n    "apex-scraper": {\n      "type": "http",\n      "url": "${U}",\n      "headers": { "Authorization": "Bearer \${input:apex-scraper-key}" }\n    }\n  }\n}`],
 'n8n':['In n8n use an HTTP Request node, in Make an HTTP module, in Zapier a Webhooks step. Method POST. Use this address. Add the header below. Send JSON.',`URL:     ${BASE}/v1/scrape\nHeader:  Authorization: Bearer ${K}\nBody:    {"url":"https://example.com","render":"never"}`],
 'langchain':['Install the adapter, then paste the code.',`pip install langchain-mcp-adapters\n\nfrom langchain_mcp_adapters.client import MultiServerMCPClient\nclient = MultiServerMCPClient({"apex-scraper": {\n  "transport": "http",\n  "url": "${U}",\n  "headers": {"Authorization": "Bearer ${K}"}}})\ntools = await client.get_tools()`],
 'curl':['Paste this in a terminal.',`curl -s ${BASE}/v1/scrape \\\n  -H "Authorization: Bearer ${K}" -H "Content-Type: application/json" \\\n  -d '{"url":"https://example.com","render":"never"}'`],
 'python':['Install the package, then paste the code.',`pip install "git+https://github.com/Apexflowlabsllc/apex-flow-web-scraper.git"\n\nimport os\nos.environ["APEX_SCRAPER_API_KEY"] = "${K}"\nfrom rainbo_scrape.hosted_client import Apex\napex = Apex()\nprint(apex.scrape("https://example.com", outputs=["markdown"])["result"]["markdown"])`],
 'node':['Copy sdk/node/hosted.mjs from our GitHub into your project (Node 18 or newer), then paste the code.',`import { Apex } from "./hosted.mjs";\nprocess.env.APEX_SCRAPER_API_KEY = "${K}";\nconst apex = new Apex();\nconst { result } = await apex.scrape("https://example.com", { outputs: ["markdown"] });\nconsole.log(result.markdown);`]};
 return m[t]||m['curl'];}
const stepCls=k=>S.done[k]?'step done card':'step card';
function setupPage(el){
 const K=S.key||'YOUR_API_KEY',sn=snippet(S.tool,K);
 el.innerHTML=head('Setup Agent','Four short steps. Each card tells you exactly what to do.')+
 `<div class="${stepCls('s1')}"><div class="num">${S.done.s1?'&#10003;':'1'}</div><div><h2>Create your API key</h2>
  <p class="muted">Your key is like a password for the scraper. You are signed in with this one:</p>${cbox(S.key)}
  <p class="small muted">Copy it and keep it safe. The full key shows only in this tab.</p>
  <button class="btn big" data-done="s1" data-copy="${esc(S.key)}" type="button">Copy my key</button>
  <a class="btn sec big" href="#/keys">Manage keys</a></div></div>
 <div class="${stepCls('s2')}"><div class="num">${S.done.s2?'&#10003;':'2'}</div><div><h2>Pick your tool</h2>
  <p class="muted">Tap the tool you use. Then copy the text and paste it where it says. Your key is already filled in.</p>
  <div class="chips" role="group" aria-label="Tool">${TOOLS.map(t=>`<button type="button" data-tool="${t[0]}" aria-pressed="${t[0]===S.tool}">${t[1]}</button>`).join('')}</div>
  <p>${esc(sn[0])}</p>${cbox(sn[1])}
  <button class="btn big" data-done="s2" data-copy="${esc(sn[1])}" type="button">Copy this</button></div></div>
 <div class="${stepCls('s3')}" id="st3"><div class="num">${S.done.s3?'&#10003;':'3'}</div><div><h2>Test it</h2>
  <p class="muted">This reads example.com with your key and shows what you get back. It costs 1 credit.</p>
  <button class="btn big" id="runtest" type="button">Run a test scrape</button><div id="testout" aria-live="polite"></div></div></div>
 <div class="${stepCls('s4')}"><div class="num">${S.done.s4?'&#10003;':'4'}</div><div><h2>Switch from Firecrawl</h2>
  <p class="muted">Already use Firecrawl? Keep your code. Change one line: the base address. Your key goes in the same place.</p>
  <div class="grid2"><div><div class="small muted">Before</div>${cbox('app = Firecrawl(api_key="fc-...", api_url="https://api.firecrawl.dev")')}</div>
  <div><div class="small muted">After</div>${cbox(`app = Firecrawl(api_key="${K}", api_url="${BASE}")`)}</div></div>
  <p class="small muted">With cURL, change <span class="mono">https://api.firecrawl.dev/v2/scrape</span> to <span class="mono">${BASE}/v2/scrape</span>. We cover scrape, crawl, map, batch and search. Firecrawl features we do not have, such as stateful browser sessions, are listed on <a href="/compare.html">our compare page</a>.</p>
  <button class="btn" data-done="s4" type="button">I changed it</button></div></div>
 <div class="card"><h2>Optional extras</h2><div class="grid">
  <div><h3>Add a webhook</h3><p class="small muted">Get a message when a crawl or monitor finishes.</p><a class="btn sec sm" href="#/webhooks">Open webhooks</a></div>
  <div><h3>Set a spend cap ${soon()}</h3><p class="small muted">Plans already stop at zero credits. You are never billed extra.</p></div>
  <div><h3>Invite a teammate ${soon()}</h3><p class="small muted">Shared workspaces are not live yet.</p></div></div></div>`+byoPanel();
 wire(el);bindByo(el);
 el.querySelectorAll('[data-done]').forEach(b=>b.addEventListener('click',()=>{mark(b.dataset.done);const st=b.closest('.step');st.classList.add('done');st.querySelector('.num').innerHTML='&#10003;';}));
 el.querySelectorAll('[data-tool]').forEach(b=>b.onclick=()=>{S.tool=b.dataset.tool;saveTool();setupPage(el);});
 $('runtest').onclick=async e=>{const b=e.currentTarget;b.disabled=true;$('testout').innerHTML='<p>Working…</p>';
  try{const d=await api('/v1/scrape',{url:'https://example.com',render:'never'});const md=d.result?.markdown||d.result?.text||'';
   mark('s3');$('testout').innerHTML=`<p><span class="pill ok">It worked</span> <span class="small muted">${d.credits_used??1} credit used · status ${esc(d.result?.receipt?.status??'')}</span></p><pre>${esc(md.slice(0,600))}</pre>`;
   const st=$('st3');st.classList.add('done');st.querySelector('.num').innerHTML='&#10003;';await refresh();}
  catch(err){$('testout').innerHTML=`<p><span class="pill bad">Did not work</span> ${esc(err.message)}</p>`;}finally{b.disabled=false;}};
}
function byoPanel(){
 return `<div class="card" id="byo"><h2>Add my keys</h2><p class="muted">Some sites let you read more when you bring your own key. Save one here and we send it with single-page scrapes from this dashboard. We never store it on our servers. It stays in this browser.</p>
 <div class="tw"><table><thead><tr><th>Platform</th><th>What it unlocks</th><th>Your key</th><th></th></tr></thead><tbody>${PKEYS.map(([id,n,w])=>`<tr><td><b>${n}</b></td><td class="muted">${w}</td>
 <td>${pk[id]?`<span class="mono">${esc(pk[id].slice(0,3)+'••••••'+pk[id].slice(-3))}</span>`:`<input data-pk="${id}" type="password" autocomplete="off" aria-label="${n} key" placeholder="Paste key" style="margin:0;min-width:150px">`}</td>
 <td>${pk[id]?`<button class="btn sec sm" data-pkdel="${id}" type="button">Delete</button>`:`<button class="btn sm" data-pksave="${id}" type="button">Save</button>`}</td></tr>`).join('')}</tbody></table></div>
 <label class="small" style="display:flex;gap:8px;align-items:center;margin-top:10px"><input type="checkbox" id="pkrem" style="width:auto;margin:0" ${localStorage.getItem('afl_pk')?'checked':''}> Remember on this device (otherwise cleared when you close this tab)</label>
 <p class="small muted">Sent as the <span class="mono">X-Platform-Keys</span> header. Not accepted on crawls, monitors or saved options.</p></div>`;}
function bindByo(el){const rem=()=>!!$('pkrem')?.checked;
 el.querySelectorAll('[data-pksave]').forEach(b=>b.onclick=()=>{const id=b.dataset.pksave,v=el.querySelector(`[data-pk="${id}"]`).value.trim();if(!v||/[\r\n;=\s]/.test(v))return toast('Paste one key with no spaces, semicolons or equals signs.');pk[id]=v;savePk(rem());toast('Saved in this browser.');view();});
 el.querySelectorAll('[data-pkdel]').forEach(b=>b.onclick=()=>{delete pk[b.dataset.pkdel];savePk(rem());toast('Deleted.');view();});
 const r=$('pkrem');if(r)r.onchange=()=>savePk(rem());}

/* ---------- overview ---------- */
function overview(el){
 const d7=daysFull(7),used7=sum(d7,'credits'),req7=sum(d7,'requests'),L=S.usage?.limits;
 el.innerHTML=head('Overview','Your credits, your agent and your limits.',
 `<div class="banner"><b>Web search runs on our own SearXNG.</b><span class="muted">See <a href="#/status">Status</a> for provider health.</span></div>`)+
 `<div class="grid2"><div class="card"><h2>Credits used, last 7 days</h2><div class="big">${fmt(used7)}</div><p class="small muted">${fmt(req7)} requests · from your account's usage log</p>${lineChart(d7,'credits','#19d9ee','Credits used per day, last 7 days')}</div>
 <div class="card"><h2>Credits left</h2><div class="big">${fmt(left())}</div><p class="small muted">${esc(plan())} plan${total()?' · '+fmt(total())+' credits per period':''}</p>
 ${L?`<table><tbody>${[['Requests per minute',L.requests_per_minute],['Concurrent scrapes',L.concurrent_scrapes],['URLs per batch',L.batch_urls],['Crawl pages',L.crawl_pages],['Saved pages',L.saved_pages]].map(r=>`<tr><td>${r[0]}</td><td>${fmt(r[1])}</td></tr>`).join('')}</tbody></table>`:''}</div></div>
 <div class="card"><h2>Agent integrations</h2><p class="muted">Connect the tools your agent already uses. Pick one to get the ready-to-paste command.</p>
 <div class="grid">${TOOLS.slice(0,9).map(t=>`<a class="card" style="margin:0;text-decoration:none;color:inherit" href="#/setup" data-tool="${t[0]}"><b>${t[1]}</b><div class="small muted">Get install command</div></a>`).join('')}</div>
 <p class="small muted" style="margin-top:12px">Example for Claude Code (key hidden here):</p>${cbox(snippet('claude-code','rs_live_…')[1])}</div>`;
 wire(el);el.querySelectorAll('[data-tool]').forEach(a=>a.onclick=()=>{S.tool=a.dataset.tool;saveTool();});}

/* ---------- playground ---------- */
const resultCard=()=>`<div id="out" class="card" hidden aria-live="polite"></div>`;
function showJSON(d,title){const o=$('out');o.hidden=false;o.innerHTML=`<h3>${title||'Result'}</h3><pre>${esc(JSON.stringify(d,null,2).slice(0,60000))}</pre><button class="btn sec sm" id="dlj" type="button">Download JSON</button>`;$('dlj').onclick=()=>{const u=URL.createObjectURL(new Blob([JSON.stringify(d,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download='result.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);};}
function formPage(el,t,l,fields,btn,run){
 el.innerHTML=head(t,l)+`<form class="card" id="f">${fields}<button class="btn big" type="submit">${btn}</button><span id="fm" class="small muted" role="status" aria-live="polite" style="margin-left:10px"></span></form>`+resultCard();
 $('f').onsubmit=async e=>{e.preventDefault();const b=e.submitter;b.disabled=true;$('fm').textContent='Working…';try{await run();$('fm').textContent='Done.';await refresh();}catch(err){$('fm').textContent=err.message;}finally{b.disabled=false;}};}
function scrapePage(el){
 formPage(el,'Scrape a web page','Read one public page as clean Markdown, with a receipt.',
 `<label for="u">Page address</label><input id="u" type="url" required placeholder="https://example.com" value="https://example.com"><label for="rd">Rendering</label><select id="rd"><option value="never">Standard · 1 credit</option><option value="auto">Automatic · up to 3 credits</option><option value="always">Render in a browser · 3 credits</option></select><p class="small muted">${Object.keys(pk).length?`Sending your ${Object.keys(pk).length} saved platform key(s).`:'Add your own platform keys on the Setup Agent page.'}</p>`,'Scrape page',
 async()=>{const h=pkHeader()?{'X-Platform-Keys':pkHeader()}:{};const d=await api('/v1/scrape',{url:$('u').value,render:$('rd').value},{headers:h});const r=d.result||{},md=r.markdown||r.text||'';
  const o=$('out');o.hidden=false;const rc=r.receipt;const warn=(r.warnings||[]).join(' ');
  o.innerHTML=`<h3>Result</h3><p class="small muted">${d.credits_used} credit${d.credits_used===1?'':'s'} used${d.change?' · '+esc(d.change.status):''}${warn?' · '+esc(warn):''}</p>
  ${rc?`<h3>Receipt</h3><pre>${esc(JSON.stringify(rc,null,2))}</pre>`:''}<h3>Markdown</h3><pre>${esc(md.slice(0,20000))}</pre>`;});}
function searchPage(el){
 el.innerHTML=head('Search the web','Search the web, or search only the pages you already read.')+`<div class="tabs" role="group" aria-label="Search type"><button aria-pressed="true" data-m="web">Web search</button><button aria-pressed="false" data-m="saved">Saved pages (free)</button></div>
 <form class="card" id="f"><label for="q">Words to find</label><input id="q" required maxlength="200" placeholder="mcp server for web scraping"><button class="btn big" type="submit">Search</button><span id="fm" class="small muted" style="margin-left:10px" role="status" aria-live="polite"></span><p class="small muted" id="hint">Web search costs 1 credit and runs on our own SearXNG.</p></form>${resultCard()}`;
 let m='web';el.querySelectorAll('[data-m]').forEach(b=>b.onclick=()=>{m=b.dataset.m;el.querySelectorAll('[data-m]').forEach(x=>x.setAttribute('aria-pressed',x===b));$('hint').textContent=m==='web'?'Web search costs 1 credit and runs on our own SearXNG.':'Searches your latest scraped pages. No credits.';});
 $('f').onsubmit=async e=>{e.preventDefault();const b=e.submitter;b.disabled=true;$('fm').textContent='Working…';try{const d=await api(m==='web'?'/v1/websearch':'/v1/search',{query:$('q').value});
  const rows=d.results||d.data?.web||[];const o=$('out');o.hidden=false;o.innerHTML=`<h3>${rows.length} result${rows.length===1?'':'s'}</h3>${d.scope?`<p class="small muted">${esc(d.scope)}</p>`:''}${rows.map(r=>`<p><a href="${esc(r.url)}" rel="noopener nofollow">${esc(r.title||r.url)}</a><br><span class="small muted">${esc(r.url)}</span><br>${esc(r.snippet||r.description||'')}</p>`).join('')||'<p class="muted">No results.</p>'}<details><summary class="small">Raw JSON</summary><pre>${esc(JSON.stringify(d,null,2).slice(0,30000))}</pre></details>`;$('fm').textContent='Done.';await refresh();}
  catch(err){$('fm').textContent=err.message;}finally{b.disabled=false;}};}
function mapPage(el){formPage(el,'Map a site','List the pages a site publishes in its sitemaps. 1 credit.',`<label for="u">Website address</label><input id="u" type="url" required placeholder="https://example.com">`,'Discover URLs',async()=>{const d=await api('/v1/map',{url:$('u').value,limit:1000});showJSON(d,'Pages found');});}
function crawlPage(el){formPage(el,'Crawl entire website','Start a background crawl. It obeys robots.txt.',`<label for="u">Start address</label><input id="u" type="url" required placeholder="https://example.com/docs"><label for="lim">Page limit</label><input id="lim" type="number" min="1" max="100" value="10">`,'Start crawl',async()=>{
  const s=await api('/v1/crawl',{url:$('u').value,limit:+$('lim').value});const id=s.id||s.job||s.job_id;showJSON(s,'Crawl started');if(!id)return;
  for(let i=0;i<30;i++){await new Promise(r=>setTimeout(r,2000));if(route()!=='crawl')return;const d=await api('/v1/crawl/'+encodeURIComponent(id),undefined,{quiet:true});const slim={...d,results:(d.results||[]).map(r=>({url:r.url||r.receipt?.final_url,status:r.status}))};showJSON(slim,'Crawl '+d.status+' · '+(d.pages_done??0)+' pages');if(d.status&&d.status!=='running')break;}});}
async function monitorPage(el){
 el.innerHTML=head('Monitor the web','Watch pages and learn when they change. 1 credit per check.')+`<form class="card" id="f"><label for="u">Page address</label><input id="u" type="url" required placeholder="https://example.com/pricing"><label for="iv">Check every</label><select id="iv"><option value="3600">Hour</option><option value="86400">Day</option><option value="604800">Week</option></select><button class="btn big" type="submit">Create monitor</button><span id="fm" class="small muted" style="margin-left:10px" role="status"></span></form><div class="card"><h2>Your monitors</h2><div id="ml">Loading…</div></div>`;
 const load=async()=>{try{const d=await api('/v1/monitor',undefined,{quiet:true});const m=d.monitors||[];$('ml').innerHTML=m.length?`<div class="tw"><table><thead><tr><th>Page</th><th>Every</th><th>Last change</th><th></th></tr></thead><tbody>${m.map(x=>`<tr><td>${esc(x.url)}</td><td>${fmt(x.interval_seconds/3600)} h</td><td>${x.last_change?new Date(x.last_change*1000).toLocaleString():'none yet'}</td><td><button class="btn sec sm" data-del="${esc(x.id)}" type="button">Delete</button></td></tr>`).join('')}</tbody></table></div>`:'<div class="empty">No monitors yet.</div>';
  $('ml').querySelectorAll('[data-del]').forEach(b=>b.onclick=async()=>{try{await api('/v1/monitor/'+b.dataset.del,undefined,{method:'DELETE'});load();}catch(e){toast(e.message);}});}catch(e){$('ml').textContent=e.message;}};
 $('f').onsubmit=async e=>{e.preventDefault();try{await api('/v1/monitor',{url:$('u').value,interval_seconds:+$('iv').value});$('fm').textContent='Created.';load();}catch(err){$('fm').textContent=err.message;}};load();}
function comingPage(t,why){return el=>{el.innerHTML=head(t+' '+soon(),why)+comingCard(t,'This is not live yet, so there is nothing to run here. We will turn it on when it works end to end.');};}
async function dataPage(el){
 el.innerHTML=head('Data packages','Ready-made answers from public data. 1 credit each.')+'<div id="pk" class="card">Loading…</div>';
 try{const d=await api('/v1/packages',undefined,{quiet:true});const list=d.packages||d.data||(Array.isArray(d)?d:[]);
  $('pk').innerHTML=list.length?`<div class="tw"><table><thead><tr><th>Package</th><th>What it returns</th></tr></thead><tbody>${list.map(p=>`<tr><td class="mono">${esc(p.id||p.name)}</td><td>${esc(p.description||p.title||'')}</td></tr>`).join('')}</tbody></table></div><p class="small muted">Call with POST /v1/packages/&lt;id&gt;. The extra 19 open-data packages ${soon('Built, not live yet')} appear in this list once they ship.</p>`:'<div class="empty">The package list is empty.</div>';}
 catch(e){$('pk').textContent=e.message;}}

/* ---------- account ---------- */
function activity(el){
 el.innerHTML=head('Activity log','Calls made from this dashboard, in this tab. An account-wide log is coming.')+`<div class="card"><div class="tw"><table><thead><tr><th>Time</th><th>Endpoint</th><th>Status</th><th>Time taken</th><th>Credits</th></tr></thead><tbody>${S.log.map(l=>`<tr><td>${new Date(l.t).toLocaleTimeString()}</td><td class="mono">${esc(l.ep)}${l.url?`<br><span class="small muted">${esc(l.url)}</span>`:''}</td><td><span class="pill ${l.ok?'ok':'bad'}">${l.status||'error'}</span></td><td>${Math.round(l.ms)} ms</td><td>${l.credits}</td></tr>`).join('')||'<tr><td colspan="5"><div class="empty">Nothing yet. Run a scrape and it shows up here.</div></td></tr>'}</tbody></table></div></div>${comingCard('Account-wide activity log','Needs a server-side log endpoint, which the hosted API does not have yet.')}`;}
function receipts(el){
 const rows=S.log.filter(l=>l.receipt);
 el.innerHTML=head('Receipts','Every successful read carries a receipt: final address, status, hashes and robots result. These are from scrapes in this tab.')+(rows.length?rows.map(l=>`<div class="card"><h3>${esc(l.receipt.final_url||l.receipt.requested_url||l.ep)}</h3><p class="small muted">${new Date(l.t).toLocaleString()} · ${esc(l.ep)}</p><pre>${esc(JSON.stringify(l.receipt,null,2))}</pre><button class="btn sec sm" data-copy="${esc(JSON.stringify(l.receipt))}" type="button">Copy receipt</button></div>`).join(''):'<div class="empty">No receipts yet. Scrape a page and its receipt appears here.</div>')+comingCard('Saved receipt history and signed receipts','Keeping receipts on the server and signing them with a key are not built yet. Today receipts are not signed.');wire(el);}
async function webhooks(el){
 el.innerHTML=head('Webhooks','Signed messages when crawls and monitors finish, with a delivery log.')+'<div id="wh" class="card">Loading…</div>';
 try{const d=await api('/v1/webhooks/deliveries?limit=50',undefined,{quiet:true});const rows=d.data||[];
  $('wh').innerHTML=`<h2>Delivery log</h2>${rows.length?`<div class="tw"><table><thead><tr><th>When</th><th>Event</th><th>Status</th><th>HTTP</th><th>Time</th><th></th></tr></thead><tbody>${rows.map(r=>`<tr><td>${esc(r.created)}</td><td class="mono">${esc(r.event)}</td><td><span class="pill ${r.status==='delivered'||r.status==='ok'?'ok':'bad'}">${esc(r.status)}</span></td><td>${esc(r.http_status??'')}</td><td>${Math.round(r.duration_ms||0)} ms</td><td><button class="btn sec sm" data-re="${esc(r.id)}" type="button">Redeliver</button></td></tr>`).join('')}</tbody></table></div>`:'<div class="empty">No deliveries yet. Add a webhook to a crawl or monitor to see them here.</div>'}
  <p class="small muted">Each message carries <span class="mono">X-Apex-Signature</span> (HMAC-SHA256 of the timestamp and body). <a href="/docs.html">How to check it</a>.</p>`;
  $('wh').querySelectorAll('[data-re]').forEach(b=>b.onclick=async()=>{try{await api('/v1/webhooks/deliveries/'+b.dataset.re+'/redeliver',{});toast('Redelivered.');webhooks(el);}catch(e){toast(e.message);}});}
 catch(e){$('wh').innerHTML=`<h2>Delivery log ${soon('Built, not on the live API yet')}</h2><p class="muted">Signed webhooks with a delivery log and redelivery are built but not turned on for the live API yet (${esc(e.message)}). This panel switches on by itself when the endpoint answers.</p>`;}}
function usage(el){
 const d14=daysFull(14),used=sum(d14,'credits'),req=sum(d14,'requests'),L=S.log,ok=L.filter(x=>x.ok),bad=L.filter(x=>!x.ok),
  eps=[...new Set(L.map(x=>x.ep))],pc=perCredit(),sessCred=sum(L,'credits'),okPages=ok.filter(x=>/scrape/.test(x.ep)).length,okCred=sum(ok.filter(x=>/scrape/.test(x.ep)),'credits'),freeFail=bad.filter(x=>!x.credits).length;
 el.innerHTML=head('Usage','Credits remaining '+fmt(left())+' · '+esc(plan())+' plan')+
 `<div class="grid"><div class="card stat"><div class="small muted">Credits used (14 days)</div><div class="big">${fmt(used)}</div></div><div class="card stat"><div class="small muted">Requests (14 days)</div><div class="big">${fmt(req)}</div></div>
 <div class="card stat"><div class="small muted">Credits left</div><div class="big">${fmt(left())}</div></div></div>
 <div class="card"><div class="row"><h2 class="grow" style="margin:0">Credits per day</h2><button class="btn sec sm" id="csv" type="button">Export CSV</button></div>${lineChart(d14,'credits','#19d9ee','Credits per day, last 14 days')}<p class="small muted">The hosted API keeps the last 14 days. Filters by key or endpoint ${soon('Needs per-endpoint usage from the API')}</p></div>
 <h2>This session (measured in your browser, this tab only)</h2><div class="grid">
 <div class="card stat"><div class="small muted">Calls</div><div class="big">${L.length}</div><div class="small muted">${ok.length} ok · ${bad.length} failed</div></div>
 <div class="card stat"><div class="small muted">Success rate</div><div class="big">${L.length?Math.round(ok.length/L.length*100)+'%':'—'}</div></div>
 <div class="card stat"><div class="small muted">Credits per good page</div><div class="big">${okPages?(okCred/okPages).toFixed(2):'—'}</div><div class="small muted">${pc&&okPages?'about $'+(okCred/okPages*pc*1000).toFixed(2)+' per 1,000 pages at list price':'needs a paid plan to price'}</div></div>
 <div class="card stat"><div class="small muted">Failed calls not charged</div><div class="big">${freeFail}</div><div class="small muted">of ${bad.length} failed</div></div></div>
 <div class="card"><h3>Latency by endpoint</h3>${eps.length?`<div class="tw"><table><thead><tr><th>Endpoint</th><th>Calls</th><th>p50</th><th>p95</th><th>Credits</th></tr></thead><tbody>${eps.map(e=>{const a=L.filter(x=>x.ep===e),t=a.map(x=>x.ms);return `<tr><td class="mono">${esc(e)}</td><td>${a.length}</td><td>${Math.round(pct(t,.5))} ms</td><td>${Math.round(pct(t,.95))} ms</td><td>${sum(a,'credits')}</td></tr>`;}).join('')}</tbody></table></div><p class="small muted">Includes your network time to our API. With few calls, p95 equals the slowest call.</p>`:'<div class="empty">Run a few calls and latency shows here.</div>'}</div>
 <div class="grid2">${comingCard('Usage by endpoint over time','The API reports daily credits only. A per-endpoint breakdown needs a server change.')}${comingCard('Search source breakdown','Needs per-query provider data from the API. Provider health is on the Status page.')}${comingCard('Connector and platform usage','Needs the API to count connector routes per account.')}${comingCard('Browser concurrency chart',`Your limit today: ${S.usage?.limits?fmt(S.usage.limits.concurrent_scrapes):'see plan'} at once. Live concurrency history is not recorded.`)}</div>`;
 $('csv').onclick=()=>{const t='day,credits,requests\n'+d14.map(r=>[r.day,r.credits,r.requests].join(',')).join('\n');const u=URL.createObjectURL(new Blob([t],{type:'text/csv'}));const a=document.createElement('a');a.href=u;a.download='usage.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);};}
function keys(el){
 el.innerHTML=head('API keys','The key you are using right now.')+`<div class="card"><div class="tw"><table><thead><tr><th>Key</th><th>Status</th><th>Plan</th><th></th></tr></thead><tbody><tr><td class="mono">${esc(maskKey(S.key))}</td><td><span class="pill ok">Active</span></td><td>${esc(plan())}</td><td><button class="btn sm" id="show" type="button">Show once + install</button></td></tr></tbody></table></div>
 <p class="small muted">More keys, names, expiry, create and revoke ${soon('No key-management endpoint yet')} Need a new or revoked key today? <a href="mailto:apexflowlabs@gmail.com">Contact support</a>.</p></div>${byoPanel()}`;
 $('show').onclick=()=>{const t=[['claude-code','Claude Code'],['cursor','Cursor'],['codex','Codex'],['grok','Grok Build']];let cur='claude-code';const dlg=$('dlg');
  const draw=()=>{$('dlgbody').innerHTML=`<h2 id="dlgt">Your API key</h2><p class="small muted">Copy it now and keep it private.</p>${cbox(S.key)}<div class="chips">${t.map(x=>`<button type="button" data-t="${x[0]}" aria-pressed="${x[0]===cur}">${x[1]}</button>`).join('')}</div><p class="small">${esc(snippet(cur,S.key)[0])}</p>${cbox(snippet(cur,S.key)[1])}<button class="btn sec" id="cl" type="button">Close</button>`;wire($('dlgbody'));$('cl').onclick=()=>dlg.close();$('dlgbody').querySelectorAll('[data-t]').forEach(b=>b.onclick=()=>{cur=b.dataset.t;draw();});};draw();dlg.showModal();};
 wire(el);bindByo(el);}
async function status(el){
 el.innerHTML=head('Status and benchmark','What is up right now, and what we measured.')+`<div class="grid2"><div class="card"><h2>Service</h2><div id="st">Checking…</div></div><div class="card"><h2>Search providers</h2><div id="sp">Checking…</div></div></div>
 <div class="card"><h2>Benchmark (measured, our numbers only)</h2><div class="grid"><div class="stat"><div class="big">89 / 95</div><div class="small muted">pages returned correctly</div></div><div class="stat"><div class="big">1.43 s</div><div class="small muted">median</div></div><div class="stat"><div class="big">6.64 s</div><div class="small muted">95th percentile</div></div><div class="stat"><div class="big">1.10</div><div class="small muted">credits per good page</div></div></div>
 <p class="small muted">Run 2026-12-11, URL set v1.0 (95 scored URLs), one try each, fresh fetch, operator Scale key. Baseline, not compared with any other service. Your results may differ. <a href="/benchmarks.html">Method and misses</a>.</p></div>
 <p class="small muted">Public status page: <a href="/status.html">status</a>. Uptime history ${soon('Not recorded yet')}</p>`;
 try{const d=await api('/api/status',undefined,{quiet:true});$('st').innerHTML=`<p><span class="dot ok"></span> API answered.</p><pre>${esc(JSON.stringify(d,null,2).slice(0,800))}</pre>`;}catch(e){$('st').innerHTML=`<p><span class="pill bad">Not reachable</span> ${esc(e.message)}</p>`;}
 try{const d=await api('/v2/search/status',undefined,{quiet:true});$('sp').innerHTML=(d.providers||[]).map(p=>`<p><span class="dot ${p.state==='up'?'ok':''}"></span> <b>${esc(p.name)}</b> · ${esc(p.state)}${p.configured?'':' (off)'}</p>`).join('')||'<pre>'+esc(JSON.stringify(d))+'</pre>';}catch(e){$('sp').innerHTML=`<p class="muted">Not available: ${esc(e.message)}</p>`;}}
function settings(el){
 el.innerHTML=head('Settings','Billing and account.')+`<div class="card"><h2>Plan</h2><p>${esc(plan())} · ${S.acct?.active?'Active':'Inactive'}</p><button class="btn" id="bill" type="button">${['free','pass'].includes(plan())?'View plans and buy credits':'Manage billing'}</button><span id="bm" class="small muted" style="margin-left:10px"></span></div>
 <div class="grid2">${comingCard('Spend cap','Plans already stop at zero credits and never bill overage. A custom cap is not built.')}${comingCard('Team members','Invites and shared workspaces are not built.')}${comingCard('Usage alerts','Emails at 50, 80 and 100 percent are not built.')}</div>
 <div class="card"><h2>Help</h2><p><a href="/support.html">Support</a> · <a href="/docs.html">API docs</a> · <a href="/terms.html">Terms</a> · <a href="/privacy.html">Privacy</a></p></div>`;
 $('bill').onclick=async()=>{try{const d=await api('/api/portal',{});const u=new URL(d.url);if(!['billing.stripe.com','webscraper.apexflowlabs.com'].includes(u.hostname)&&u.origin!==location.origin)throw new Error('Billing link could not be verified.');location.assign(u.href);}catch(e){$('bm').textContent=e.message;}};}
const PAGES={setup:setupPage,overview,data:dataPage,scrape:scrapePage,search:searchPage,map:mapPage,crawl:crawlPage,monitor:monitorPage,
 parse:comingPage('Parse a file','Turn PDFs and documents into text and tables.'),interact:comingPage('Interact with a page','Click and type on a page, step by step.'),agent:comingPage('Agent','Ask a question and let the scraper research it.'),
 activity,receipts,webhooks,usage,keys,status,settings};

/* ---------- start ---------- */
$('menu').onclick=()=>{const o=$('side').classList.toggle('open');$('menu').setAttribute('aria-expanded',o);if(o){const s=document.createElement('div');s.id='scrim';s.onclick=()=>{$('side').classList.remove('open');s.remove();};document.body.append(s);}else $('scrim')?.remove();};
function startDemo(){const b=$('demobtn');if(b)b.disabled=true;const go=()=>{S.demo=true;S.key='rs_demo_sample_key_not_real';Object.assign(PAGES,window.AFL_DEMO.pages);S.log=window.AFL_DEMO.log();if(!location.hash)history.replaceState(null,'','#/overview');openDash();};
 if(window.AFL_DEMO)return go();const sc=document.createElement('script');sc.src='dashboard-demo.js';sc.onload=go;sc.onerror=()=>{if(b)b.disabled=false;$('loginmsg').textContent='Could not load the demo. Try again.';$('login').hidden=false;};document.head.append(sc);}
async function openDash(){try{await refresh();$('login').hidden=true;$('app').hidden=false;if(S.demo)$('demobar').hidden=false;view();}catch(e){S.key='';$('loginmsg').textContent=e.status===401?'That key was not accepted.':e.message;$('login').hidden=false;}}
$('demobtn').onclick=e=>{e.preventDefault();startDemo();};
$('login').onsubmit=e=>{e.preventDefault();S.key=$('key').value.trim();$('key').value='';openDash();};
(async()=>{const qp=new URLSearchParams(location.search),sid=qp.get('session_id');
 if(qp.get('demo')==='1')return startDemo();
 if(sid&&/^(?:cs_(?:test|live)_[A-Za-z0-9]+|trial_[a-f0-9]{32})$/.test(sid)){history.replaceState(null,'',location.pathname);try{const c=await fetch('/api/claim',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({session_id:sid})});const k=await c.json();if(k.key){S.key=k.key;return openDash();}}catch{}}
 $('login').hidden=false;})();
