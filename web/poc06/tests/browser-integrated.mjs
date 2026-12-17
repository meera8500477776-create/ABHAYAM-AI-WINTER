/** Full real Chromium flow through authenticated local SQLite mode.
 * No microphone, no real-model downloads, no cloud calls or real user data.
 */
import {spawn} from "node:child_process";
import {mkdtempSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import assert from "node:assert/strict";
import {chromium} from "playwright";
import AxeBuilder from "@axe-core/playwright";

const PORT=18782;
const URL="http://127.0.0.1:"+PORT;
const PASSWORD="Phase35-Local-Test-Password!2026";
const tempDir=mkdtempSync(join(tmpdir(),"abhayam-e2e-"));
const databasePath=join(tempDir,"alerts.sqlite3");
const server=spawn("python",["-m","backend.phase2.api","--db",databasePath,"--port",String(PORT)],{
  stdio:["ignore","pipe","pipe"],
  env:{...process.env,ABHAYAM_LOCAL_PASSWORD:PASSWORD,PYTHONUNBUFFERED:"1"}
});
let browser;
async function waitReady(){
  for(let i=0;i<70;i++){
    if(server.exitCode!==null)throw new Error("SQLite server exited before startup");
    try {const r=await fetch(URL+"/health");if(r.ok)return;}catch{}
    await new Promise(resolve=>setTimeout(resolve,150));
  }
  throw new Error("Local SQLite dashboard did not start");
}
try{
  await waitReady();
  browser=await chromium.launch({headless:true});
  const context=await browser.newContext({viewport:{width:1280,height:800}});
  const page=await context.newPage();
  const errors=[];
  page.on("pageerror",error=>errors.push(error.message));
  await page.goto(URL,{waitUntil:"domcontentloaded"});
  await page.locator("#experience-mode").getByText("Local storage demo",{exact:true}).waitFor();
  await page.locator("#auth-status").getByText("Sign in to use local saved history.",{exact:true}).waitFor();
  assert.equal(await page.locator("#save-history").isDisabled(),true);
  assert.equal(await page.locator("#mic-start").isDisabled(),true);
  assert.equal(await page.locator("#classify-btn").isDisabled(),true);
  const scan=await new AxeBuilder({page}).withTags(["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa"]).analyze();
  if(scan.violations.length)console.error(JSON.stringify(scan.violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)}))));
  assert.equal(scan.violations.length,0,"Authenticated-data dashboard has axe findings");
  await page.locator("#login-password").fill(PASSWORD);
  await page.getByRole("button",{name:"Sign in"}).click();
  await page.locator("#auth-status").getByText("Signed in to local alert storage.").waitFor();
  assert.equal(await page.locator("#save-history").isDisabled(),false);
  assert.equal(await page.locator("#mic-start").isDisabled(),true);
  await page.locator("#save-history").check();
  await page.getByRole("button",{name:/Simulate.*Doorbell/i}).click();
  await page.getByText("Alert stored locally (without audio).").waitFor();
  await page.locator("#clear").click();
  assert.match(await page.locator("#history-count").innerText(),/0 events/);
  await page.locator("#restore-alerts").click();
  await page.getByText("Restored 1 saved alerts. This replaces the current in-memory history.").waitFor();
  assert.match(await page.locator("#history-count").innerText(),/1 events/);
  await page.locator("#acknowledge").click();
  await page.getByText("No unacknowledged alerts",{exact:true}).waitFor();
  await page.locator("#save-preferences").check();
  await page.locator("#contrast").check();
  await page.getByText("Accessibility preferences saved locally.").waitFor();
  await page.locator("#auth-logout").click();
  await page.getByText("Signed out. Local saving is disabled.").waitFor();
  assert.equal(await page.locator("#save-history").isDisabled(),true);
  assert.equal(await page.locator("#delete-saved").isDisabled(),true);
  await page.locator("#login-password").fill(PASSWORD);
  await page.getByRole("button",{name:"Sign in"}).click();
  await page.locator("#auth-status").getByText("Signed in to local alert storage.").waitFor();
  await page.locator("#delete-saved").click();
  await page.getByText(/Deleted 1 saved alert/).waitFor();
  await page.locator("#save-history").check();
  await page.locator("#restore-alerts").click();
  await page.getByText("Restored 0 saved alerts.").waitFor();
  assert.equal(errors.length,0,JSON.stringify(errors));
  console.log("Phase 3.5 browser: authenticated SQLite mode, privacy/consent, save/restore/ack/delete, signout and axe passed.");
} finally {
  if(browser)await browser.close();
  server.kill("SIGTERM");
  rmSync(tempDir,{recursive:true,force:true});
}
