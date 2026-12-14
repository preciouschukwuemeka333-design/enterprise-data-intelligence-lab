"use strict";
const $=id=>document.getElementById(id), money=v=>new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",maximumFractionDigits:0}).format(v);
let examples={},last=null;
async function api(path,options){const r=await fetch(path,options);const data=await r.json();if(!r.ok)throw Error(data.error||"Request failed");return data;}
function text(tag,value){const e=document.createElement(tag);e.textContent=value;return e;}
function renderTable(result){const table=$("results");table.replaceChildren();const head=document.createElement("thead"),row=document.createElement("tr");for(const c of result.columns)row.append(text("th",c));head.append(row);table.append(head);const body=document.createElement("tbody");for(const values of result.rows){const r=document.createElement("tr");for(const v of values)r.append(text("td",v===null?"NULL":String(v)));body.append(r);}table.append(body);}
async function execute(){ $("run").disabled=true;$("download").disabled=true;$("queryStatus").textContent="Executing…";last=null;$("results").replaceChildren();
try{const result=await api("/api/query",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({sql:$("sql").value})});renderTable(result);last=result;$("download").disabled=false;$("queryStatus").textContent=result.rows.length+" rows"+(result.truncated?" (limited to 200)":"")+" · executed by SQLite";}
catch(e){$("queryStatus").textContent=e.message;}finally{$("run").disabled=false;}}
function exportResult(){if(!last)return;const quote=v=>{let s=v===null?"":String(v);if(typeof v==="string"&&/^[\s]*[=+\-@\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';};const csv=[last.columns,...last.rows].map(r=>r.map(quote).join(",")).join("\r\n");const url=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));const a=document.createElement("a");a.href=url;a.download="nexus-query.csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
$("run").addEventListener("click",execute);$("download").addEventListener("click",exportResult);$("example").addEventListener("change",()=>{$("sql").value=examples[$("example").value];});
async function init(){try{const [s,e]=await Promise.all([api("/api/summary"),api("/api/examples")]);examples=e;
$("status").textContent="Connected to real Python / SQLite warehouse";
for(const [n,v] of [["Revenue",money(s.revenue)],["Profit",money(s.profit)],["Margin",s.margin_pct+"%"],["Fact records",s.records]]){const card=document.createElement("div");card.className="metric";card.append(text("span",n),text("strong",v));$("metrics").append(card);}
const max=Math.max(...s.monthly.map(x=>x[1]),1);for(const [month,revenue] of s.monthly){const col=document.createElement("div"),bar=document.createElement("div");col.className="col";bar.className="bar";bar.classList.add("h"+Math.round(revenue/max*17));bar.title=money(revenue);col.append(bar,text("span",month));$("trend").append(col);}
$("quality").textContent=s.raw+" raw rows · "+s.accepted+" accepted · "+s.rejected+" quarantined · "+(100*s.accepted/s.raw).toFixed(2)+"% yield";
for(const name of Object.keys(e))$("example").append(new Option(name,name));$("sql").value=Object.values(e)[0];await execute();}
catch(err){$("status").textContent="Backend error: "+err.message;}}
init();