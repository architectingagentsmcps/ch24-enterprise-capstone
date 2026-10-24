import assert from "node:assert/strict";
import {mkdirSync,readFileSync,writeFileSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {join} from "node:path";
import {chromium} from "playwright";
const root=fileURLToPath(new URL("../../",import.meta.url));
const chapter=JSON.parse(readFileSync(join(root,"chapter.json"),"utf8"));
const base=`http://127.0.0.1:${chapter.port}`,out=join(root,"docs/evidence"),images=join(root,"screenshots"),checks=[];
mkdirSync(out,{recursive:true});mkdirSync(images,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||undefined});
try{
  const context=await browser.newContext({viewport:{width:1440,height:1000},reducedMotion:"reduce"});
  const page=await context.newPage(),errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  const button=name=>page.getByRole("button",{name,exact:true});
  async function screenshot(name){
    await page.evaluate(async()=>{await document.fonts.ready;await new Promise(requestAnimationFrame);await new Promise(requestAnimationFrame);});
    await page.screenshot({path:join(images,name+".png"),fullPage:true,animations:"disabled"});
  }
  await page.goto(base);await page.getByRole("heading",{name:chapter.title,exact:true}).waitFor();
  await screenshot("overview-desktop");checks.push("chapter-specific overview");
  await button("Chapter lab").click();
  async function login(label,identity){
    await page.getByLabel("Issued capability",{exact:true}).fill(process.env[label+"_TOKEN"]);
    await button("Resolve issued identity").click();
    await page.getByText("Acting as: "+identity,{exact:true}).waitFor();
  }
  async function waitJob(key,token){
    for(let i=0;i<120;i++){
      const response=await fetch(`${base}/api/${chapter.number===24?"coach/":""}jobs/${key}`,
        {headers:token?{Authorization:`Bearer ${token}`}:{}}),value=await response.json();
      if(!["running","pending"].includes(value.status))return value;
      await new Promise(resolve=>setTimeout(resolve,250));
    }
    throw Error("Actual job did not finish");
  }
  if(chapter.number===22){
    await page.getByRole("checkbox",{name:/Explicitly preview/}).check();
    for(const candidate of ["reference","wrong-fact"]){
      await page.getByLabel("Evaluation candidate",{exact:true}).selectOption(candidate);
      await button("Run versioned evaluation").click();
      await page.getByRole("heading",{name:"Evaluation: "+candidate,exact:true}).waitFor({timeout:90000});
    }
    await page.getByText(/Automated gate: blocked.*Critical failures: 1.*91.7%/).waitFor();
    assert.equal(await page.locator("li").filter({hasText:"FAIL: fact-vlan"}).count(),1);
    const downloaded=page.waitForEvent("download");
    await button("Download retained evaluation").first().click();assert.equal((await downloaded).suggestedFilename(),"evaluation-1.json");
    await screenshot("critical-regression-desktop");
    checks.push("actual versioned reference/mutant rows, critical gate and downloadable report");
  }else{
    if(chapter.number===24)await login("LEARNER_BLUE","maya · blue · learner");
    await page.getByRole("checkbox",{name:/Explicitly preview/}).check();
    if(chapter.number===23)await page.getByLabel("Operations fixture",{exact:true}).selectOption("pause");
    const outgoing=page.waitForRequest(r=>r.url().endsWith(chapter.number===24?"/coach/jobs":"/api/jobs")&&r.method()==="POST");
    await button("Start durable study pack").click();
    const key=(await outgoing).postDataJSON().request_id;
    await page.getByRole("heading",{name:"Durable job: running",exact:true}).waitFor();
    if(chapter.number===23){
      await button("Request actual cancellation").click();
      const result=await waitJob(key);assert.equal(result.status,"cancelled");
      await button("Refresh actual job and trace").first().click();
      await page.getByRole("heading",{name:"Durable job: cancelled",exact:true}).waitFor();
      await screenshot("actual-cancellation-desktop");
      await page.getByLabel("Operations fixture",{exact:true}).selectOption("base");
      const sent=page.waitForRequest(r=>r.url().endsWith("/api/jobs")&&r.method()==="POST");
      await button("Start durable study pack").click();
      const normal=(await sent).postDataJSON().request_id;assert.equal((await waitJob(normal)).status,"completed");
      await button("Refresh actual job and trace").first().click();
      await page.getByRole("heading",{name:"Durable job: completed",exact:true}).waitFor();
      await page.getByText("course-mcp",{exact:true}).waitFor();
      checks.push("actual engine cancellation, terminal observation and native cross-service trace");
    }else{
      assert.equal((await waitJob(key,process.env.LEARNER_BLUE_TOKEN)).status,"completed");
      await button("Refresh actual job and trace").first().click();
      await page.getByRole("heading",{name:"Durable job: completed",exact:true}).waitFor();
      for(const [focus,title] of [["lesson","One idea to explain back"],["subnet","Check the subnet boundaries"],
        ["practice","Work through the original practice"]]){
        await page.getByLabel("Coaching focus",{exact:true}).selectOption(focus);
        await button("Build verified coaching brief").click();
        await page.getByRole("heading",{name:title,exact:true}).waitFor();
        await page.getByText(`Actual LangGraph path: prepare → ${focus} → verify`,{exact:true}).waitFor();
        if(focus==="subnet")await page.locator("pre").filter({hasText:"Usable hosts: 62"}).waitFor();
      }
      await page.getByText("Inspect exact evidence and provenance",{exact:true}).click();
      const briefDownload=page.waitForEvent("download");
      await button("Download verified coaching brief").click();
      assert.equal((await briefDownload).suggestedFilename(),"verified-coaching-brief.json");
      await screenshot("verified-coaching-desktop");
      await page.setViewportSize({width:390,height:844});await screenshot("verified-coaching-mobile");
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      await page.setViewportSize({width:1440,height:1000});
      checks.push("actual LangChain/LangGraph lesson/subnet/practice paths, exact provenance and downloadable brief; mobile without overflow");
      await button("Create my practice attempt").click();
      await page.getByText("Attempt revision: 0 · score: ungraded",{exact:true}).waitFor();
      await button("Request exact grade approval").click();
      await page.getByRole("heading",{name:"Approval: pending",exact:true}).waitFor();
      await button("Approve exact action").click();
      await page.getByRole("alert").filter({hasText:"ROLE_DENIED"}).waitFor();
      await screenshot("approval-role-denial-desktop");
      await login("LEARNER_GREEN","lee · green · learner");
      assert.equal(await page.getByRole("heading",{name:"Work through the original practice",exact:true}).count(),0);
      assert.ok(await button("Build verified coaching brief").isDisabled());
      await button("Refresh actual job and trace").first().click();
      await page.getByRole("alert").filter({hasText:"JOB_SCOPE_DENIED"}).waitFor();
      await login("INSTRUCTOR_BLUE","instructor · blue · instructor");
      await button("Read scoped approval").click();
      await page.getByRole("heading",{name:"Approval: pending",exact:true}).waitFor();
      await button("Approve exact action").click();
      await page.getByRole("heading",{name:"Approval: approved",exact:true}).waitFor();
      await button("Apply approved grade").click();
      await page.getByRole("heading",{name:"Approval: applied",exact:true}).waitFor();
      await button("Read scoped attempt").click();
      await page.getByText("Attempt revision: 1 · score: 1",{exact:true}).waitFor();
      await button("Run versioned evaluation").click();
      await page.getByRole("heading",{name:"Release: blocked",exact:true}).waitFor({timeout:90000});
      await button("Read my scoped audit").click();
      await page.getByText("Scoped audit records",{exact:true}).waitFor();
      checks.push("actual scoped learner pack, role/cross-tenant denial and atomic instructor-approved grade");
      checks.push("actual scoped audit and blocked release despite an automated evaluation pass");
    }
  }
  await screenshot("chapter-lab-desktop");
  await page.setViewportSize({width:390,height:844});await screenshot("chapter-lab-mobile");
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await page.setViewportSize({width:1440,height:1000});
  await button("Compare policies").click();await button("Compare all three").click();
  await page.locator(".status.completed").first().waitFor();assert.equal(await page.locator(".status.completed").count(),3);
  checks.push("shared real native-MCP baseline preserved; responsive lab has no body overflow");
  await button("APIs").click();
  const schema=await (await fetch(`${base}/api/openapi.json`)).json();
  const count=Object.values(schema.paths).reduce((n,p)=>n+Object.keys(p).filter(m=>["get","post","put","patch","delete"].includes(m)).length,0);
  await page.locator(".api-list article").first().waitFor();assert.equal(await page.locator(".api-list article").count(),count);
  const swagger=await context.newPage();await swagger.goto(`${base}/api/docs`);
  await swagger.locator(".swagger-ui .opblock").first().waitFor();await swagger.close();
  checks.push("actual API inventory and working self-hosted Swagger");
  await button("Knowledge Base").click();await button("Concept Preview").click();
  await page.locator(".flashcard").first().click();assert.equal(await page.locator(".flashcard").first().getAttribute("aria-pressed"),"true");
  await screenshot("concept-preview-desktop");await button("Code Explained").click();
  await page.getByText("chapter_features.py",{exact:true}).waitFor();checks.push("specific illustrated concepts and actual code");
  await button("Check My Understanding").click();
  for(const [i,q] of chapter.questions.entries())await page.locator("fieldset").nth(i).getByRole("radio").nth(q.correct).check();
  await button("Check my answers").click();await page.getByText(/7\s*\/\s*7.*formative practice/).waitFor();
  checks.push("seven original formative questions graded");assert.deepEqual(errors,[]);
  writeFileSync(join(out,"browser.json"),JSON.stringify({status:"passed",chapter:chapter.number,checks,page_errors:errors},null,2)+"\n");
  console.log(JSON.stringify({status:"passed",chapter:chapter.number,checks:checks.length}));
}finally{await browser.close();}
