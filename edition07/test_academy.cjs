const assert=require("node:assert/strict");
require("./public/bank.js");require("./public/curriculum.js");const {session,score,record,readiness}=require("./public/engine.js");
const B=NEXUS_BANK,U=NEXUS_UNITS,S=()=>({attempts:{},sessions:[],labs:{}});
let checks=0;function test(name,fn){fn();checks++;console.log("PASS "+name);}
test("400 unique IDs",()=>{assert.equal(B.length,400);assert.equal(new Set(B.map(q=>q.id)).size,400);});
test("400 unique prompts",()=>assert.equal(new Set(B.map(q=>q.question)).size,400));
test("80 concepts five variants",()=>{const m=new Map();for(const q of B)m.set(q.concept,(m.get(q.concept)||0)+1);assert.equal(m.size,80);assert.ok([...m.values()].every(n=>n===5));});
test("four tracks of 100",()=>{assert.equal(NEXUS_TRACKS.length,4);for(const t of NEXUS_TRACKS)assert.equal(B.filter(q=>q.track===t.code).length,100);});
test("valid options explanations and IDs",()=>{for(const q of B){assert.equal(q.options.length,4);assert.equal(new Set(q.options).size,4);assert.ok(Number.isInteger(q.answer)&&q.answer>=0&&q.answer<4&&q.explanation.length>20);}});
test("balanced mock across concepts",()=>{for(const t of NEXUS_TRACKS){const qs=session(B,t.code,"mock");assert.equal(qs.length,40);assert.equal(new Set(qs.map(q=>q.id)).size,40);assert.equal(new Set(qs.map(q=>q.concept)).size,20);}});
test("study track only",()=>assert.ok(session(B,"PL-300","study").every(q=>q.track==="PL-300")));
test("all correct and blank scoring",()=>{const q=session(B,"PL-300","mock");assert.equal(score(q,Object.fromEntries(q.map(x=>[x.id,x.answer]))).percent,100);assert.equal(score(q,{}).percent,0);});
test("review wrong",()=>{const s=S(),q=B[0];record(s,[q],{[q.id]:(q.answer+1)%4},q.track,"study","2026-12-14");assert.deepEqual(session(B,q.track,"review",s.attempts).map(x=>x.id),[q.id]);});
test("first attempt cannot be rewritten",()=>{const s=S(),q=B[0];record(s,[q],{[q.id]:(q.answer+1)%4},q.track,"study","d");record(s,[q],{[q.id]:q.answer},q.track,"review","d");assert.equal(s.attempts[q.id].first,false);assert.equal(s.attempts[q.id].last,true);});
test("empty readiness false",()=>assert.equal(readiness(B,U,S(),"PL-300").practiceTarget,false));
test("readiness gates",()=>{const s=S(),qs=B.filter(q=>q.track==="PL-300"),a=Object.fromEntries(qs.map(q=>[q.id,q.answer]));record(s,qs,a,"PL-300","study","d");const mock=session(B,"PL-300","mock");record(s,mock,a,"PL-300","mock","d");assert.equal(readiness(B,U,s,"PL-300").practiceTarget,false);record(s,mock,a,"PL-300","mock","d");assert.equal(readiness(B,U,s,"PL-300").practiceTarget,false);for(const u of U)s.labs[u.id]=true;assert.equal(readiness(B,U,s,"PL-300").practiceTarget,true);});
test("unanswered not counted as unique attempted",()=>{const s=S(),q=B[0];record(s,[q],{},q.track,"study","d");assert.equal(Object.keys(s.attempts).length,0);});
test("tutorial structure and source editions",()=>{assert.equal(U.length,12);for(const u of U){assert.ok(u.steps.length>=3&&u.code&&u.expected&&u.evidence);assert.ok(["01","02","03","04","05","06"].includes(u.edition));}});
test("interview prompts",()=>{assert.equal(NEXUS_INTERVIEW.length,26);assert.ok(NEXUS_INTERVIEW.every(q=>q.answer.length>40));});

require("./public/masterclass.js");
test("masterclass 16 complete chapters",()=>{assert.equal(NEXUS_MASTERCLASS.length,16);assert.ok(NEXUS_MASTERCLASS.every(c=>c.spoken.length>150&&c.visual.length>15));});
test("official tools directory 18 links",()=>{assert.equal(NEXUS_TOOLS.length,18);assert.ok(NEXUS_TOOLS.every(t=>new URL(t.url).protocol==="https:"));});
test("masterclass and tools DOM targets",()=>{const html=require("node:fs").readFileSync(__dirname+"/public/index.html","utf8");for(const id of ["home","software","video","toolCards","chapters","transcriptDownload"])assert.ok(html.includes('id="'+id+'"'));assert.ok(html.includes('src="masterclass-ui.js"'));});

require("./public/masterclass-media.js");
test("verified video timeline",()=>{assert.equal(NEXUS_VIDEO.chapters.length,16);assert.equal(NEXUS_VIDEO.captions,143);assert.equal(NEXUS_VIDEO.chapters[0].start,0);for(let i=1;i<16;i++)assert.equal(NEXUS_VIDEO.chapters[i-1].end,NEXUS_VIDEO.chapters[i].start);assert.ok(Math.abs(NEXUS_VIDEO.chapters[15].end-NEXUS_VIDEO.duration)<0.05);assert.equal(new URL(NEXUS_VIDEO.url).protocol,"https:");});
test("video player markup",()=>{const html=require("node:fs").readFileSync(__dirname+"/public/index.html","utf8");for(const id of ["masterclassVideo","videoStatus","videoSpeed","videoChapters","nowChapter","openMasterclass"])assert.ok(html.includes('id="'+id+'"'));assert.ok(html.includes('src="masterclass-media.js"')&&html.includes('src="masterclass-player.js"'));});
console.log("NEXUS07_TESTS "+checks+" groups passed");
