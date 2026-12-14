"use strict";
const $=id=>document.getElementById(id);
const money=v=>new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",maximumFractionDigits:0}).format(v);
function el(tag,v){const node=document.createElement(tag);node.textContent=v;return node;}
async function api(path){const r=await fetch(path);const data=await r.json();if(!r.ok)throw Error(data.error||"Request failed");return data;}
function metric(parent,name,v){const card=document.createElement("div");card.className="metric";card.append(el("span",name),el("strong",v));parent.append(card);}
function table(id,headers,rows){const t=$(id);t.replaceChildren();const head=document.createElement("thead"),hr=document.createElement("tr");headers.forEach(h=>hr.append(el("th",h)));head.append(hr);t.append(head);const body=document.createElement("tbody");rows.forEach(r=>{const row=document.createElement("tr");r.forEach(v=>row.append(el("td",v)));body.append(row);});t.append(body);}
let sequence=0;
async function refresh(){const request=++sequence;try{const q=new URLSearchParams({industry:$("industry").value,region:$("region").value});const d=await api("/api/dashboard?"+q);if(request!==sequence)return;$("status").textContent="Connected to live Pandas analytics · 2023–2025";
$("metrics").replaceChildren();for(const [n,v] of [["Revenue",money(d.revenue)],["Profit",money(d.profit)],["Margin",d.margin_pct+"%"],["Records",d.records]])metric($("metrics"),n,v);
$("trend").replaceChildren();const max=Math.max(1,...d.monthly.map(x=>x.revenue));for(const r of d.monthly){const col=document.createElement("div"),bar=document.createElement("div");col.className="col";bar.className="bar h"+Math.round(r.revenue/max*20);bar.title="Month "+r.period+": "+money(r.revenue);col.append(bar,el("span",r.period%6===0||r.period===1?r.period:""));$("trend").append(col);}
table("industryTable",["Industry","Revenue","Profit","Margin"],d.industries.map(r=>[r.industry,money(r.revenue),money(r.profit),r.margin_pct.toFixed(2)+"%"]));}
catch(e){if(request===sequence)$("status").textContent="Dashboard error: "+e.message;}}
async function init(){try{const [dims,p,m]=await Promise.all([api("/api/dimensions"),api("/api/pipeline"),api("/api/model")]);dims.industries.forEach(x=>$("industry").append(new Option(x,x)));dims.regions.forEach(x=>$("region").append(new Option(x,x)));$("quality").textContent=p.quality.raw+" raw • "+p.quality.accepted+" accepted • "+p.quality.rejected+" rejected • "+p.quality.yield_pct+"% yield";
table("stages",["Stage","Attempt","Status","Time (ms)"],p.stages.map(s=>[s.stage,s.attempt,s.status,s.ms]));$("runTime").textContent="Completed: "+p.completed_at;
$("selected").textContent="Selected model: "+m.metrics.selected+" (validation MAE)";
table("scores",["Model","Validation MAE","Holdout MAE","Holdout RMSE"],Object.keys(m.metrics.test).map(k=>[k,money(m.metrics.validation[k].mae),money(m.metrics.test[k].mae),money(m.metrics.test[k].rmse)]));
table("holdout",["Month","Actual","Ridge","Persistence"],m.holdout.map(r=>[r.period,money(r.actual),money(r.ridge),money(r.persistence)]));for(const r of m.future)metric($("forecast"),"Period "+r.period,money(r.forecast));await refresh();}
catch(e){$("status").textContent="Initialization error: "+e.message;}}
$("industry").addEventListener("change",refresh);$("region").addEventListener("change",refresh);$("reset").addEventListener("click",()=>{$("industry").value="All";$("region").value="All";refresh();});init();