/** Browser-level accessibility smoke test. Uses actual Chromium + axe-core.
 * Starts the simulation-only local server; does not request microphone access.
 */
import {spawn} from "node:child_process";
import {chromium} from "playwright";
import AxeBuilder from "@axe-core/playwright";
import assert from "node:assert/strict";

const PORT=18781;
const ORIGIN="http://127.0.0.1:"+PORT;
const server=spawn("python",["-m","pocs.poc10_demo.server","--port",String(PORT)],{
  stdio:["ignore","pipe","pipe"],env:{...process.env,PYTHONUNBUFFERED:"1"}
});
let browser;
async function ready(){
  for(let i=0;i<60;i++){
    if(server.exitCode!==null)throw new Error("Demo server exited before startup");
    try{const response=await fetch(ORIGIN+"/api/health");if(response.ok)return;}catch{}
    await new Promise(resolve=>setTimeout(resolve,200));
  }
  throw new Error("Simulation server did not become ready");
}
try{
  await ready();
  browser=await chromium.launch({headless:true});
  const desktopContext=await browser.newContext({viewport:{width:1280,height:800}});
  const page=await desktopContext.newPage();
  await page.goto(ORIGIN,{waitUntil:"domcontentloaded",timeout:20000});
  await page.locator("#getting-started").waitFor({state:"visible",timeout:10000});
  await page.locator("#experience-mode").getByText("Simulation only",{exact:true}).waitFor({timeout:10000});
  assert.equal(await page.locator("#mic-start").isDisabled(),true);
  assert.equal(await page.locator("#save-history").isDisabled(),true);
  const audit=await new AxeBuilder({page})
    .withTags(["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa"])
    .analyze();
  if(audit.violations.length){
    console.error(JSON.stringify(audit.violations.map(v=>({
      id:v.id,impact:v.impact,description:v.description,
      nodes:v.nodes.map(n=>({target:n.target,summary:n.failureSummary}))
    })),null,2));
  }
  assert.equal(audit.violations.length,0,"Automated WCAG-tagged axe violations");

  await page.getByRole("link",{name:/Skip to main content/i}).focus();
  assert.equal(await page.evaluate(()=>document.activeElement?.getAttribute("href")),"#main");
  await page.getByRole("link",{name:/Getting started/i}).click();
  await page.locator('a[href="#getting-started"][aria-current="location"]').waitFor({state:"attached",timeout:4000});
  await page.getByRole("button",{name:/Simulate.*doorbell/i}).click();
  assert.match(await page.locator("#preview-content").innerText(),/doorbell/i);
  await page.locator("#history-filter").selectOption("unacknowledged");
  assert.match(await page.locator("#history-filter-status").innerText(),/1 of 1/);
  await page.locator("#visual-style").selectOption("bold");
  await page.locator("#preview-presentation").click();
  assert.match(await page.locator("#personalization-result").innerText(),/VISUAL SAMPLE ONLY/);

  const mobileContext=await browser.newContext({viewport:{width:320,height:700},deviceScaleFactor:1});
  const mobile=await mobileContext.newPage();
  await mobile.goto(ORIGIN,{waitUntil:"domcontentloaded",timeout:20000});
  const overflow=await mobile.evaluate(()=>document.documentElement.scrollWidth>window.innerWidth+1);
  assert.equal(overflow,false,"320px mobile view must not have horizontal page overflow");
  const mobileAxe=await new AxeBuilder({page:mobile}).withTags(["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa"]).analyze();
  if(mobileAxe.violations.length)console.error(JSON.stringify(mobileAxe.violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)})),null,2));
  assert.equal(mobileAxe.violations.length,0,"Mobile axe violations");
  console.log("Browser accessibility: desktop/mobile axe, keyboard navigation, simulated alert, filter, preview and reflow passed.");
} finally {
  if(browser)await browser.close();
  server.kill("SIGTERM");
}
