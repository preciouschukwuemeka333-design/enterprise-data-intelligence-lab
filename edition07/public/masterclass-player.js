"use strict";
(()=>{const by=id=>document.getElementById(id),v=by("masterclassVideo"),list=by("videoChapters"),status=by("videoStatus"),speed=by("videoSpeed");if(!v||!list)return;
const m=globalThis.NEXUS_VIDEO;if(!m||!m.url||!Array.isArray(m.chapters)){status.textContent="Verified media not published yet.";return;}
const time=t=>Math.floor(t/60)+":"+String(Math.floor(t%60)).padStart(2,"0");
v.src=m.url;by("openMasterclass").href=m.url;by("openMasterclass").hidden=false;
const buttons=[];let selected=-1;
for(const [i,c] of m.chapters.entries()){const b=document.createElement("button");b.type="button";b.className="chapter-button";b.textContent=time(c.start)+"  "+c.title;b.addEventListener("click",()=>{v.currentTime=c.start;v.play().catch(()=>{status.textContent="Press Play to continue.";});});list.append(b);buttons.push(b);}
const update=()=>{const n=m.chapters.findIndex(c=>v.currentTime>=c.start&&v.currentTime<c.end);if(n!==selected){selected=n;buttons.forEach((b,i)=>{b.classList.toggle("active",i===n);if(i===n)b.setAttribute("aria-current","true");else b.removeAttribute("aria-current");});}by("nowChapter").textContent=n>=0?m.chapters[n].title:"Masterclass";};
v.addEventListener("timeupdate",update);v.addEventListener("seeked",update);v.addEventListener("loadedmetadata",()=>{status.textContent="Ready • "+time(v.duration)+" • 16 chapters • English captions embedded";update();});v.addEventListener("error",()=>{status.textContent="Unable to load the video. Try the direct video link or reload.";});speed.addEventListener("change",()=>v.playbackRate=Number(speed.value));update();
})();