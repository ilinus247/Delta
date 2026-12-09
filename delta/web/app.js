"use strict";
const $ = id => document.getElementById(id);
const colors = ["#9ee9b0", "#ffc27d", "#82ccec", "#d1a7f4"];
const resourceColors = {biomass:"#88c477",ore:"#e8a76c",crystals:"#ad97f3"};
const state = {archive:"",match:"",generation:1,target:-1,latest:0,playing:false,view:"arena",
  data:null,frame:null,terrain:[],previous:null,received:0,chart:[],seat:0,tile:null,token:"",busy:false};
const number = new Intl.NumberFormat(undefined,{maximumFractionDigits:0});
const credit = n => number.format(n);
const money = n => "$"+Number(n).toFixed(3);
const pct = n => Math.round(n*100)+"%";
const titles = {arena:"The Frontier",lab:"Research lab",tournaments:"Tournament records",settings:"Experiment control"};

function el(tag,text,cls) {
  const node = document.createElement(tag);
  if (text!==undefined) node.textContent=text;
  if (cls) node.className=cls;
  return node;
}
function options(node,list,selection) {
  node.replaceChildren(...list.map(([v,name])=>{
    const op=el("option",name);op.value=v;return op;
  }));
  if (list.some(item=>String(item[0])===String(selection))) node.value=selection;
}
function row(label,value) {
  const node=el("div",undefined,"row");
  node.append(el("span",label),el("span",value,"money"));
  return node;
}
function error(message) {
  $("error").textContent=message;
  $("error").hidden=!message;
}
async function api(path,query,body) {
  const response=await fetch(path+(query?"?"+new URLSearchParams(query):""),body?{
    method:"POST",headers:{"Content-Type":"application/json","X-Delta-Token":state.token},
    body:JSON.stringify(body)
  }:undefined);
  const value=await response.json();
  if(!response.ok) throw new Error(value.error||response.statusText);
  return value;
}
function configSetup(values,models) {
  const {model,generations,agent_budget,global_budget,...advanced}=values;
  options($("model"),models.map(m=>[m,m]),model);
  $("agents").value=advanced.game.players;
  $("generations").value=generations;
  $("agent-budget").value=agent_budget;
  $("global-budget").value=global_budget;
  $("configuration-json").value=JSON.stringify(advanced,null,2);
}
function selectMatch(id) {
  if(id===state.match)return;
  Object.assign(state,{match:id,target:-1,frame:null,previous:null,chart:[],tile:null,seat:0,latest:0,playing:false});
  $("play").textContent="Play";
  $("map-label").textContent=id?"Loading replay…":"No match selected";
  renderFrame();
  chart();
}
async function refresh() {
  if(state.busy)return;
  try {
    const all=await api("/api");
    state.token=all.token;
    state.active=all.active;
    if(!state.defaults) {state.defaults=all.defaults;state.models=all.models;configSetup(all.defaults,all.models);}
    if((!state.archive&&all.archives.length)|| (state.followPaid&&all.active)) {
      if(state.archive!== (all.active||all.archives[0].id)) selectMatch("");
      state.archive=all.active||all.archives[0].id;
      state.followPaid=false;
    }
    options($("archive"),[["","Select experiment"],...all.archives.map(a=>[a.id,a.id.slice(0,8)+" · "+a.mode])],state.archive);
    const selection=all.archives.find(a=>a.id===state.archive);
    if($("status").textContent==="Disconnected")error("");
    $("status").textContent=all.paid_preflight?"Live API smoke":selection?.status||"Offline from experiments";
    const runInfo=selection ? `${selection.mode} · ${selection.status}${(selection.next_generation||selection.generation)?" · generation "+(selection.next_generation||selection.generation):""}` : "Select an experiment to inspect its state.";
    const smokeInfo=all.smoke?.message || "";
    $("run-info").textContent=[selection?.error||runInfo,smokeInfo].filter(Boolean).join(" · ");
    document.querySelectorAll("#run-controls button").forEach(b=>b.disabled=!all.active&&!(all.paid_preflight&&b.dataset.action==="stop"));
    $("recover").disabled=!selection||!!all.active||all.paid_preflight||selection.status==="complete";
    if(!selection)return;
    const key=selection.id;
    const details=await api("/api/details",{id:key,generation:state.generation});
    if(state.archive!==key)return;
    state.data=details;
    const matches=details.phases.flatMap(phase=>phase.matches).filter(m=>m.available);
    if(!matches.some(m=>m.id===state.match))selectMatch(matches.at(-1)?.id||"");
    options($("match"),[["","Select a match"],...matches.map(m=>[m.id,m.id+(m.complete?"":" · live")])],state.match);
    options($("generation"),Array.from({length:selection.config.generations},(_,i)=>[i+1,"Generation "+(i+1)]),state.generation);
    if(state.view==="lab")renderLab();
    if(state.view==="tournaments")renderReports();
    if(state.view==="arena"&&state.match) {
      await getFrame();
      if(!state.chartAt||performance.now()-state.chartAt>5000||state.chartMatch!==state.match) {
        const current=state.match;
        const res=await api("/api/chart",{id:key,match:current});
        if(state.match===current&&state.archive===key) {
          state.chart=res.points;state.chartMatch=current;state.chartAt=performance.now();chart();
        }
      }
    }
  } catch(e) {error(e.message);$("status").textContent="Disconnected";}
}

async function getFrame() {
  if(!state.match||state.frameBusy)return;
  const key=state.archive,match=state.match,wanted=state.target;
  state.frameBusy=true;
  try {
    const res=await api("/api/frame",{id:key,match,turn:wanted});
    if(key!==state.archive||match!==state.match||wanted!==state.target||!res.frame)return;
    state.latest=res.latest;
    if(res.frame.turn!==state.frame?.turn) {
      state.previous=state.frame;state.frame=res.frame;state.terrain=res.terrain;state.received=performance.now();renderFrame();
    }
    $("slider").max=res.latest;
    $("slider").value=res.frame.turn;
    $("turn").textContent=`Turn ${res.frame.turn} / ${res.latest}`;
    $("map-label").textContent="";
  } catch(e) {error(e.message);}
  finally {state.frameBusy=false;}
}
function currentMatch() {
  return state.data?.phases.flatMap(p=>p.matches).find(m=>m.id===state.match);
}
function renderFrame(){
  const f=state.frame;
  if(!f) {
    $("standings").textContent="Match standings appear here.";
    $("events").textContent="Events appear as play progresses.";
    $("inspect").textContent="Select a tile on the map.";
    return;
  }
  const names=currentMatch()?.roster||[];
  options($("seat"),names.map((n,i)=>[i,n]),state.seat);
  const rows=f.scores.map((s,i)=>({s,i})).sort((a,b)=>b.s.net_worth-a.s.net_worth);
  $("standings").replaceChildren(...rows.map(({s,i})=>{
    const node=row(names[i]||"Organization "+(i+1),credit(s.net_worth));
    const dot=el("i",undefined,"dot");dot.style.setProperty("--c",colors[i]);node.firstChild.prepend(dot);
    const fleet=f.workers.filter(w=>w.org===i).length;
    const info=el("div",`${credit(s.cash)} cash · ${credit(s.inventory)} inventory · ${fleet} workers`,"sub");
    node.firstChild.append(info);
    const summary=el("button","Inspect");
    summary.onclick=()=>{state.seat=i;state.tile=null;$("seat").value=i;inspect();};
    node.append(summary);
    if(f.organizations[i].suspended)node.firstChild.append(el("div","Operations suspended","sub"));
    return node;
  }));
  const ordinary=f.events.slice().reverse();
  const prior=state.chart.slice(0,f.turn).flatMap(p=>p.events).slice(-8).reverse();
  const items=ordinary.length?ordinary:prior;
  $("events").replaceChildren(...items.slice(0,10).map(e=>{
    const label=e.kind==="market"?`${e.side} ${e.quantity} ${e.resource}`:e.type||e.kind;
    return row(label,`T${e.turn}${e.org!=null?" · "+(names[e.org]||e.org):""}`);
  }));
  if(!items.length)$("events").textContent="No recorded events at this turn.";
  inspect();
}
function manhattan(a,b){return Math.abs(a[0]-b[0])+Math.abs(a[1]-b[1]);}
function inspect(){
  const p=state.tile,f=state.frame;
  if(!f)return;
  if(!p){
    const i=state.seat,o=f.organizations[i],score=f.scores[i],stats=o.stats;
    const costs=["operating_cost","movement_cost","repairs"].reduce((sum,k)=>sum+(stats[k]||0),0);
    const rows=[row(currentMatch()?.roster[i]||"Organization",o.suspended?"Suspended":"Active"),
      row("Cash",credit(score.cash)),row("Inventory value",credit(score.inventory)),
      row("Capital investment",credit(stats.investment||0)),row("Market revenue",credit(stats.revenue||0)),
      row("Operating costs",credit(costs)),row("Obligations",credit(score.obligations)),
      ...Object.keys(resourceColors).map(r=>row("Extracted "+r,credit(stats["extracted_"+r]||0)))];
    $("inspect").replaceChildren(...rows);return;
  }
  const [x,y]=p, matches=obj=>obj.pos&&manhattan(obj.pos,p)===0;
  const parts=[row(`Tile ${x}, ${y}`,state.terrain[y*f.size+x])];
  const deposit=f.deposits.find(matches);
  if(deposit)parts.push(row(deposit.kind,`${credit(deposit.amount)} / ${deposit.capacity}`));
  for(const w of f.workers.filter(matches)) {
    parts.push(row(`Worker ${w.id} · ${currentMatch()?.roster[w.org]||w.org}`,w.busy?`Moving · ${w.busy} turns`:"Available"));
    parts.push(el("small",Object.entries(w.stock).filter(([,q])=>q).map(([r,q])=>q+" "+r).join(", ")||"Empty cargo"));
  }
  for(const a of f.assets.filter(matches))parts.push(row(a.kind,a.work?`${a.work} labor left`:pct(a.health)+" health"));
  const market=f.markets.find(matches);
  if(market)for(const r in market.bid)parts.push(row(r,`${market.bid[r].toFixed(2)} bid / ${market.ask[r].toFixed(2)} ask`));
  for(const [i,o] of f.organizations.entries())if(manhattan(o.hq,p)===0)parts.push(row("Headquarters",currentMatch()?.roster[i]||i));
  $("inspect").replaceChildren(...parts);
}

const canvas=$("map"),g=canvas.getContext("2d");
function paint(now){
  requestAnimationFrame(paint);
  if(state.view!=="arena")return;
  const f=state.frame, width=canvas.width;
  g.fillStyle="#0a1417";g.fillRect(0,0,width,width);
  if(!f)return;
  const n=f.size,s=width/n,layer=$("layer").value;
  const terrain={plain:"#2b4440",rough:"#3c5148",blocked:"#18292e"};
  const positions=new Map();
  for(const w of f.workers){const key=w.pos.join();positions.set(key,(positions.get(key)||0)+1);}
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){
    const tile=state.terrain[y*n+x];
    g.fillStyle=terrain[tile]||"#162326";g.fillRect(x*s,y*s,s-1,s-1);
    const p=[x,y];
    if(layer==="risk"){
      const r=f.weather[Math.floor(y*4/n)*4+Math.floor(x*4/n)]+f.shocks.filter(a=>["storm","disruption"].includes(a.type)&&manhattan(a.pos,p)<=a.radius).reduce((a,b)=>a+b.strength,0);
      g.fillStyle=`rgba(255,128,78,${Math.max(0,Math.min(.8,r))})`;
    } else if(layer==="traffic"){
      g.fillStyle=`rgba(255,175,86,${Math.min(.75,(positions.get(p.join())||0)*.18)})`;
    } else if(layer==="visibility"){
      const range=f.organizations[state.seat];
      const rules=state.data?.experiment.config.game;
      const visible=(range&&manhattan(range.hq,p)<=(rules?.hq_vision||6))||f.workers.some(w=>w.org===state.seat&&manhattan(w.pos,p)<=(rules?.worker_vision||4)+(w.equipment.vision||0)+(w.scout_until>f.turn?3:0))||f.assets.some(a=>a.org===state.seat&&a.kind==="outpost"&&!a.work&&a.health>=.4&&manhattan(a.pos,p)<=5);
      g.fillStyle=visible?"#adeec43a":"#051011a8";
    } else if(layer==="prices"||layer==="economy") {
      const market=f.markets.reduce((a,b)=>manhattan(a.pos,p)<manhattan(b.pos,p)?a:b);
      const value=layer==="prices"?market.bid.crystals/45:(155-market.inventory.ore)/155;
      g.fillStyle=`rgba(107,212,191,${Math.max(0,Math.min(.65,value*.55))})`;
    } else continue;
    g.fillRect(x*s,y*s,s-1,s-1);
  }
  for(const d of f.deposits){
    if(!["resources","depletion","prices"].includes(layer))continue;
    const scale=layer==="depletion"?1-d.amount/d.capacity:d.amount/d.capacity;
    g.globalAlpha=.25+.75*scale;
    g.fillStyle=resourceColors[d.kind];g.beginPath();
    g.arc((d.pos[0]+.5)*s,(d.pos[1]+.5)*s,s*(.12+.24*scale),0,2*Math.PI);g.fill();g.globalAlpha=1;
  }
  for(const a of f.assets){
    const [x,y]=a.pos;g.strokeStyle=colors[a.org];g.lineWidth=layer==="assets"?3:1.8;
    if(a.work)g.setLineDash([3,2]);
    if(a.kind==="road"){
      g.beginPath();g.moveTo((x+.12)*s,(y+.5)*s);g.lineTo((x+.88)*s,(y+.5)*s);g.stroke();
    }else g.strokeRect((x+.14)*s,(y+.14)*s,.72*s,.72*s);
    g.setLineDash([]);
  }
  const marker=(pos,color,text)=>{
    const [x,y]=pos;g.fillStyle="#102126";g.fillRect((x+.1)*s,(y+.1)*s,.8*s,.8*s);
    g.strokeStyle=color;g.lineWidth=2;g.strokeRect((x+.1)*s,(y+.1)*s,.8*s,.8*s);
    g.font=`bold ${Math.max(6,s*.49)}px monospace`;g.textAlign="center";g.textBaseline="middle";
    g.fillStyle=color;g.fillText(text,(x+.5)*s,(y+.53)*s);
  };
  for(const [i,o] of f.organizations.entries())marker(o.hq,colors[i],"H");
  for(const m of f.markets)marker(m.pos,"#e9dd9d","M");
  const animation = state.previous&&Math.abs(state.previous.turn-f.turn)===1?Math.min(1,(now-state.received)/170):1;
  const previous=new Map(state.previous?.workers.map(w=>[w.id,w.pos])||[]);
  for(const w of f.workers){
    const p=previous.get(w.id)||w.pos;
    const x=p[0]+(w.pos[0]-p[0])*animation,y=p[1]+(w.pos[1]-p[1])*animation;
    const offset=positions.get(w.pos.join())>1 ? ((w.id%5)-2)*.11:0;
    g.fillStyle=colors[w.org];g.strokeStyle="#0c1717";g.lineWidth=2;
    g.beginPath();g.arc((x+.5+offset)*s,(y+.52-offset)*s,Math.max(2,s*.2),0,2*Math.PI);g.fill();g.stroke();
  }
  for(const e of f.events.filter(e=>e.pos&&["shock","contested","discovery","built"].includes(e.kind))){
    const t=Math.min(1,(now-state.received)/800);
    g.strokeStyle=`rgba(255,202,142,${1-t})`;g.lineWidth=3;g.beginPath();
    g.arc((e.pos[0]+.5)*s,(e.pos[1]+.5)*s,s*(.5+2*t),0,2*Math.PI);g.stroke();
  }
  if(state.tile){g.strokeStyle="#fff4c0";g.lineWidth=2;g.strokeRect(state.tile[0]*s,state.tile[1]*s,s,s);}
}
requestAnimationFrame(paint);

function chart(){
  const c=$("chart"),ctx=c.getContext("2d"),W=c.width,H=c.height,points=state.chart;
  ctx.fillStyle="#101d21";ctx.fillRect(0,0,W,H);
  if(!points.length)return;
  const selected=$("chart-mode").value;
  const metric=points[0][selected]?selected:"worth";
  const values=points.flatMap(p=>p[metric]),min=Math.min(...values),max=Math.max(...values);
  const x=t=>68+t/Math.max(1,points.at(-1).turn)*(W-90);
  const y=v=>H-30-(v-min)/Math.max(1,max-min)*(H-55);
  ctx.font="13px monospace";
  for(let i=0;i<=4;i++){
    const v=min+(max-min)*i/4,py=y(v);ctx.strokeStyle="#304147";ctx.beginPath();ctx.moveTo(68,py);ctx.lineTo(W-20,py);ctx.stroke();
    ctx.fillStyle="#9ab3ab";ctx.fillText(credit(v),7,py+4);
  }
  for(const p of points.filter(p=>p.events.length)) {
    ctx.fillStyle="#ffc27d55";ctx.fillRect(x(p.turn)-1,H-21,2,7);
  }
  for(let i=0;i<points[0][metric].length;i++){
    ctx.strokeStyle=colors[i];ctx.lineWidth=2;ctx.beginPath();
    points.forEach((p,j)=>{const coords=[x(p.turn),y(p[metric][i])];if(j)ctx.lineTo(...coords);else ctx.moveTo(...coords);});ctx.stroke();
  }
}
function renderLab(){
  const agents=state.data?.agents||[];
  $("researchers").replaceChildren(...agents.map(a=>{
    const article=el("article",undefined,"panel"),header=el("header",undefined,"panel-head"),body=el("div",undefined,"stack");
    header.append(el("h2",a.name),el("small",a.status.status||"Pending"));
    body.append(row("Generation spend / remaining",money(a.budget.used)+" / "+money(a.budget.remaining)),
      row("Global booked",money(a.budget.global_used)),
      row("Generation booked / remaining",money(a.budget.generation_used)+" / "+money(a.budget.generation_remaining)),
      row("Requests / workspace",a.budget.requests+" / "+credit(a.workspace_bytes/1024)+" KiB"),
      row("CPU / memory allocation",a.limits.cpus+" cores / "+a.limits.memory_mb+" MiB"));
    const t=a.telemetry;
    if(t?.requests) {
      body.append(row("Input / output tokens",credit(t.input)+" / "+credit(t.output)),
        row("Reasoning / cached input",credit(t.reasoning)+" / "+credit(t.cached)),
        row("Cache writes / hit rate",credit(t.cache_writes)+" / "+(t.input?pct(t.cached/t.input):"—")),
        row("Last context",credit(t.last_input||0)+" input tokens · "+credit(t.context_bytes/1024)+" KiB"),
        row("Settled estimate / held",money(a.budget.settled)+" / "+money(a.budget.reserved_or_ambiguous)));
    }
    if(a.status.tool&&a.status.status==="running tool")body.append(row("Active tool",a.status.tool));
    for(const experiment of (a.experiments||[])){
      const details=el("details");details.append(el("summary",experiment.artifact),el("p",experiment.summary,"sub"));
      const open=el("button","Open result");open.onclick=()=>source(a.name,null,experiment.artifact);details.append(open);body.append(details);
    }
    if(a.compute?.cpu_usec)body.append(row("Measured CPU / memory",
      (a.compute.cpu_usec/1e6).toFixed(2)+" s / "+credit(a.compute.memory_bytes/1048576)+" MiB"));
    if(a.workspace_bytes){
      const browse=el("button","Browse workspace artifacts");
      browse.onclick=()=>source(a.name,null);body.append(browse);
    }
    if(a.status.started)body.append(row("Session elapsed",credit(a.status.updated-a.status.started)+" s"));
    for(const note of a.notes)body.append(el("p",note.text,"sub"));
    if(a.tools.length) {
      const details=el("details");details.append(el("summary","Tool activity"),el("pre",
        a.tools.map(t=>t.name+" "+(t.args||"")+"\n"+JSON.stringify(t.result).slice(0,1400)).join("\n\n")));
      body.append(details);
    }
    if(a.versions.length){
      const group=el("div",undefined,"controls");
      for(const hash of a.versions) {
        const button=el("button",(a.approved?.hash===hash?"Submitted ":"Candidate ")+hash.slice(0,10));
        button.onclick=()=>source(a.name,hash,"strategy.py");group.append(button);
      }
      body.append(group);
    }
    if(a.feedback.matches?.length){
      const details=el("details");details.append(el("summary","Tournament feedback"),el("pre",
        a.feedback.matches.map(m=>`${m.match} · ${m.family} · rank ${m.own.rank} · ${credit(m.own.net_worth)} cr`).join("\n")));
      body.append(details);
    }
    article.append(header,body);return article;
  }));
}
async function source(agent,hash,file){
  try {
    const result=await api(hash?"/api/source":"/api/workspace",
      {id:state.archive,generation:state.generation,agent,...(hash?{hash}:{}),...(file?{file}:{})});
    $("source-panel").hidden=false;
    options($("source-file"),result.files.map(name=>[name,name]),result.file);
    $("source-file").onchange=()=>source(agent,hash,$("source-file").value);
    $("source-code").textContent=result.source;
  } catch(e){error(e.message);}
}
function table(headers,rows){
  const wrap=el("div",undefined,"table-wrap"),t=el("table"),head=el("thead"),body=el("tbody"),tr=el("tr");
  tr.append(...headers.map(h=>el("th",h)));head.append(tr);
  body.append(...rows.map(content=>{const r=el("tr");r.append(...content.map(v=>el("td",v)));return r;}));t.append(head,body);wrap.append(t);return wrap;
}
function renderReports(){
  const phases=state.data?.phases||[];
  $("reports").replaceChildren(...phases.map(p=>{
    const article=el("article",undefined,"panel"),head=el("header",undefined,"panel-head"),body=el("div",undefined,"stack"),r=p.report;
    head.append(el("h2",p.id),el("small",r?`${r.matches} matches · ${r.seeds} independent scenarios`:"In progress"));
    if(r){
      body.append(table(["Strategy","Mean net worth","Median","Rank","First","Lower tail","95% CI","Errors"],
        r.ranking.map(x=>[x.name,credit(x.mean),credit(x.median),x.rank.toFixed(2),pct(x.first),credit(x.lower_tail),
          x.confidence?.map(credit).join(" to ")||"—",x.execution_errors])));
      const more=el("details");more.append(el("summary","Scenario, pairwise, and operating metrics"),el("pre",JSON.stringify(r,null,2)));body.append(more);
    }else body.append(el("p",p.failure?.error||`${p.matches.filter(m=>m.complete).length} / ${p.matches.length} matches complete`));
    article.append(head,body);return article;
  }));
  if(!phases.length)$("reports").append(el("p","Tournament reports appear after matches finish.","empty"));
}
function navigate(view){
  state.view=view;
  document.querySelectorAll(".view").forEach(v=>v.hidden=v.id!==view);
  document.querySelectorAll("nav button").forEach(b=>b.classList.toggle("selected",b.dataset.view===view));
  $("heading").textContent=titles[view];
  refresh();
}
function seek(turn){state.target=turn;getFrame();}
async function mutation(route,body){
  if(state.busy)return;
  state.busy=true;error("");
  try {
    const res=await api(route,null,body);
    if(res.smoke) state.followPaid=true;
    if(res.id){state.archive=res.id;selectMatch("");navigate("arena");}
  }catch(e){error(e.message);}
  finally{state.busy=false;refresh();}
}
document.querySelectorAll("nav button").forEach(b=>b.onclick=()=>navigate(b.dataset.view));
$("archive").onchange=()=>{state.archive=$("archive").value;state.generation=1;selectMatch("");refresh();};
$("match").onchange=()=>{selectMatch($("match").value);getFrame();};
$("seat").onchange=()=>{state.seat=Number($("seat").value);state.tile=null;inspect();};
$("generation").onchange=()=>{state.generation=Number($("generation").value);$("source-panel").hidden=true;refresh();};
$("back").onclick=()=>seek(Math.max(0,(state.frame?.turn||0)-1));
$("next").onclick=()=>seek(Math.min(state.latest,(state.frame?.turn||0)+1));
$("live").onclick=()=>seek(-1);
$("slider").oninput=()=>seek(Number($("slider").value));
$("chart-mode").onchange=chart;
$("chart").onclick=e=>{
  const b=e.target.getBoundingClientRect(),p=((e.clientX-b.left)/b.width*1200-68)/1110;
  seek(Math.round(Math.max(0,Math.min(1,p))*state.latest));
};
canvas.onclick=e=>{
  if(!state.frame)return;
  const b=canvas.getBoundingClientRect(),n=state.frame.size;
  state.tile=[Math.floor((e.clientX-b.left)/b.width*n),Math.floor((e.clientY-b.top)/b.height*n)];inspect();
};
$("play").onclick=()=>{
  state.playing=!state.playing;$("play").textContent=state.playing?"Pause":"Play";
  if(state.playing&&state.frame?.turn===state.latest)seek(0);
};
let lastTick=0;
setInterval(()=>{
  if(!state.playing||state.frameBusy||performance.now()-lastTick<1000/Number($("speed").value))return;
  lastTick=performance.now();
  if((state.frame?.turn||0)>=state.latest){state.playing=false;$("play").textContent="Play";}
  else seek((state.frame?.turn||0)+1);
},32);
$("configuration").onsubmit=e=>{
  e.preventDefault();
  try {
    const config=JSON.parse($("configuration-json").value);
    config.game.players=Number($("agents").value);
    config.rotations=Math.min(config.rotations,config.game.players);
    Object.assign(config,{model:$("model").value,generations:Number($("generations").value),
      agent_budget:Number($("agent-budget").value),global_budget:Number($("global-budget").value)});
    mutation("/api/launch",{mode:e.submitter.dataset.mode,config,authorization:$("authorization").value});
  }catch(err){error(err.message);}
};
$("fixture").onclick=()=>{
  const fixture=structuredClone(state.defaults);
  Object.assign(fixture,{generations:2,feedback_seeds:1,final_seeds:1,rotations:1,match_parallel:1,research_seconds:180});
  Object.assign(fixture.game,{turns:40,size:16,clusters:22});
  configSetup(fixture,state.models);
};
$("run-controls").onclick=e=>{if(e.target.dataset.action)mutation("/api/control",{action:e.target.dataset.action});};
$("recover").onclick=()=>mutation("/api/launch",{resume:state.archive,authorization:$("authorization").value});
$("comparison").onsubmit=e=>{
  e.preventDefault();
  mutation("/api/comparison",{id:state.archive,roster:$("roster").value.split(",").map(v=>v.trim()),seeds:Number($("compare-seeds").value)});
};
refresh();
setInterval(refresh,1700);
