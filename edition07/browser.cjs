const {chromium}=require("playwright");const assert=require("node:assert/strict");
(async()=>{const browser=await chromium.launch({headless:true});try{
 const page=await browser.newPage({viewport:{width:1440,height:900}}),errors=[];page.on("pageerror",e=>errors.push(e.message));
 await page.goto("http://127.0.0.1:8070",{waitUntil:"networkidle"});
 assert.equal(await page.locator("#toolCards .tile").count(),18);assert.equal(await page.locator("#chapters details").count(),16);await page.locator(".academy-nav a[href=\"#video\"]").click();assert.equal(new URL(page.url()).hash,"#video");await page.locator(".floating-home").click();assert.equal(new URL(page.url()).hash,"#home");assert.equal(await page.locator("#certs .tile").count(),4);assert.equal(await page.locator("#units details").count(),12);assert.equal(await page.locator("#interviews details").count(),26);
 await page.locator("#track").selectOption("PL-300");await page.locator("#mode").selectOption("study");await page.locator("#start").click();
 assert.match(await page.locator("#quiz").innerText(),/Question 1\/100/);
 const q=await page.locator("#quiz h3").innerText();const a=await page.evaluate(q=>NEXUS_BANK.find(x=>x.question===q).answer,q);
 await page.locator(".option").nth(a).click();assert.match(await page.locator("#quiz").innerText(),/Correct\./);
 await page.locator("#finish").click();assert.match(await page.locator("#quiz").innerText(),/1\/100 correct/);
 await page.locator("#units details").first().locator("summary").click();await page.locator('[data-lab="U01"]').check();
 await page.reload();assert.equal(await page.locator('[data-lab="U01"]').isChecked(),true);assert.match(await page.locator("#history").innerText(),/PL-300/);
 await page.locator("#mode").selectOption("mock");await page.locator("#start").click();assert.match(await page.locator("#quiz").innerText(),/Question 1\/40/);assert.match(await page.locator("#clock").innerText(),/Time remaining:/);
 await page.locator(".option").first().click();assert.equal(await page.locator("#quiz .ok").count(),0);await page.locator("#finish").click();assert.match(await page.locator("#quiz").innerText(),/\/40 correct/);
 await page.setViewportSize({width:390,height:844});await page.reload();assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true);
 assert.deepEqual(errors,[]);console.log("NEXUS07_BROWSER desktop/mobile rendering, study feedback, mock, grading, persistence, no page errors passed");
 }finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1);});
