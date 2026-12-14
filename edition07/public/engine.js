"use strict";
function shuffle(values,rng=Math.random){const out=values.slice();for(let i=out.length-1;i>0;i--){const j=Math.floor(rng()*(i+1));[out[i],out[j]]=[out[j],out[i]];}return out;}
function session(bank,track,mode,attempts={},rng=Math.random){
  let pool=bank.filter(q=>q.track===track);
  if(mode==="review")return shuffle(pool.filter(q=>attempts[q.id]?.last===false),rng);
  if(mode==="mock"){const by=new Map();for(const q of pool){if(!by.has(q.concept))by.set(q.concept,[]);by.get(q.concept).push(q);}
    return shuffle([...by.values()].flatMap(items=>shuffle(items,rng).slice(0,2)),rng);}
  return shuffle(pool,rng);
}
function score(qs,answers){const by={};let correct=0,answered=0;for(const q of qs){const v=answers[q.id],ok=v===q.answer;const row=by[q.domain]||(by[q.domain]={correct:0,total:0});row.total++;if(Number.isInteger(v))answered++;if(ok){row.correct++;correct++;}}return {correct,answered,total:qs.length,percent:qs.length?Math.round(100*correct/qs.length):0,domains:by};}
function record(state,qs,answers,track,mode,date){const result=score(qs,answers);for(const q of qs){if(!Number.isInteger(answers[q.id]))continue;const ok=answers[q.id]===q.answer,prior=state.attempts[q.id];state.attempts[q.id]={first:prior?prior.first:ok,last:ok,count:(prior?.count||0)+1};}
  state.sessions.push({track,mode,date,correct:result.correct,total:result.total,percent:result.percent,answered:result.answered});state.sessions=state.sessions.slice(-200);return result;}
function readiness(bank,units,state,track){const qs=bank.filter(q=>q.track===track),concepts=new Set(qs.map(q=>q.concept)),attempted=qs.filter(q=>state.attempts[q.id]),covered=new Set(attempted.map(q=>q.concept)).size;
  const first=attempted.filter(q=>state.attempts[q.id].first).length,firstPct=attempted.length?Math.round(100*first/attempted.length):0;
  const mocks=state.sessions.filter(s=>s.track===track&&s.mode==="mock"&&s.total===40).slice(-2),assigned=units.filter(u=>u.tracks.includes(track)),labs=assigned.filter(u=>state.labs[u.id]).length;
  return {attempted:attempted.length,total:qs.length,covered,concepts:concepts.size,firstPct,mocks:mocks.map(m=>m.percent),labs,labTotal:assigned.length,practiceTarget:covered===concepts.size&&attempted.length>=60&&firstPct>=80&&mocks.length===2&&mocks.every(m=>m.percent>=80)&&labs===assigned.length};
}
if(typeof module!=="undefined")module.exports={shuffle,session,score,record,readiness};else Object.assign(globalThis,{shuffle,session,score,record,readiness});
