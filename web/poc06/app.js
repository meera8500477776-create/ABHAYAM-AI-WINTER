import {canUseAudio,audioAccessMessage} from "./feature-access.js";
import {normalizeProfile,vibrationPattern,previewEvent,describePresentation} from "./personalization.js";
import "./onboarding.js";
import {filterHistory,describeHistoryFilter,describeAlertStatus} from "./history-filters.js";
import {initializeAuth} from "./auth-ui.js";
import {saveAlert, loadAlerts, acknowledgeSaved, deleteSavedAlerts, saveSettings, loadSettings, STORAGE_MESSAGE} from "./persistence.js";
import {checkLocalService, friendlyConnectionError} from "./connection.js";
import {classifyFile} from "./live.js";
import {MicrophoneSession} from "./microphone.js";
import {EVENTS,createAlert,addAlert,acknowledge,countUnacknowledged,highestLevel} from "./alerts.js";

const $ = (id) => document.getElementById(id);
const nodes = {
  buttons:$("event-buttons"), preview:$("preview-content"), status:$("preview-status"),
  history:$("history-list"), historyCount:$("history-count"), unread:$("unread-count"),
  acknowledge:$("acknowledge"), clear:$("clear"), vibration:$("vibration"),
  contrast:$("contrast"), largeText:$("large-text"), haptic:$("haptic-note"),
  notice:$("announcement"), urgent:$("urgent-announcement")
};
let history = [];
let newestId = null;
let presentationProfile=normalizeProfile(null);
let verifiedMode="unavailable";
let userAuthenticated=false;

let storageHistoryEnabled=false;
let storageSettingsEnabled=false;
const pendingSaves=new Map();
function storageStatus(message) {
  $("storage-status").textContent=message;
}
async function maybeSaveAlert(item) {
  if(!storageHistoryEnabled || !item || item.storedId) return;
  const key=item.id;
  const job=saveAlert(item);
  pendingSaves.set(key,job);
  try {
    const stored=await job;
    history=history.map(row=>row.id===key?{...row,storedId:stored.storedId}:row);
    const current=history.find(row=>row.id===key);
    if(current?.acknowledged) await acknowledgeSaved(stored.storedId);
    if(current) update();
    storageStatus("Alert stored locally (without audio).");
  } catch {
    storageStatus(STORAGE_MESSAGE);
  } finally {
    pendingSaves.delete(key);
  }
}
function acknowledgeAlert(id) {
  const original=history.find(row=>row.id===id);
  history=acknowledge(history,id);
  update();
  announce("Alert acknowledged.");
  if(original?.storedId) {
    void acknowledgeSaved(original.storedId).catch(()=>storageStatus(STORAGE_MESSAGE));
  }
  // An in-flight save checks the acknowledged flag when it finishes.
}
function currentSettings() {
  return {
    high_contrast:nodes.contrast.checked,
    large_text:nodes.largeText.checked,
    vibration:nodes.vibration.checked
  };
}
function maybeSaveSettings() {
  if(!storageSettingsEnabled) return;
  void saveSettings(currentSettings()).then(()=>storageStatus("Accessibility preferences saved locally."))
    .catch(()=>storageStatus(STORAGE_MESSAGE));
}


function make(tag, className, text) {
  const element=document.createElement(tag);
  if(className) element.className=className;
  if(text!==undefined) element.textContent=text;
  return element;
}
function announce(message,urgent=false){
  const node=urgent?nodes.urgent:nodes.notice;
  node.textContent="";
  // Separate DOM mutation keeps repeat notifications understandable to assistive tech.
  requestAnimationFrame(()=>{node.textContent=message;});
}
function maybeVibrate(pattern,event=null){
  if(event) pattern=vibrationPattern(event,presentationProfile.vibrationStyle);
  if(!nodes.vibration.checked) return;
  if(typeof navigator.vibrate!=="function") {
    nodes.haptic.textContent="This browser or device does not support vibration.";
    return;
  }
  try{
    const worked=navigator.vibrate(pattern);
    nodes.haptic.textContent=worked?"Vibration requested (device behavior not guaranteed).":"Vibration was not allowed by this browser.";
  }catch{
    nodes.haptic.textContent="Vibration is unavailable on this device.";
  }
}
function previewAlert(alert){
  nodes.preview.replaceChildren();
  if(!alert){
    const empty=make("div","empty");
    const icon=make("span",null,"✧");icon.setAttribute("aria-hidden","true");
    empty.append(icon,make("strong",null,"All quiet in the simulation"),make("p",null,"Choose an event above to see how an alert will appear."));
    nodes.preview.append(empty);
    nodes.status.textContent="Waiting for demo";
    return;
  }
  const presentation=describePresentation(alert,presentationProfile.visualStyle);
  const card=make("div","alert-display level-"+alert.level+" "+presentation.emphasis);
  card.setAttribute("aria-label",presentation.label+". "+presentation.title+". "+presentation.source+". "+presentation.acknowledgement+".");
  const symbol=make("span","alert-symbol",alert.icon);symbol.setAttribute("aria-hidden","true");
  const content=make("div","alert-copy");
  content.append(make("span","severity-label",presentation.label),make("strong",null,alert.title),make("p",null,alert.detail));
  content.append(make("small",null,alert.score+"% "+(alert.source==="local_model"?"model score (uncalibrated)":"simulated score")+" • "+alert.level.toUpperCase()+" • "+(alert.acknowledged?"Acknowledged":"Needs acknowledgement")));
  card.append(symbol,content);
  nodes.preview.append(card);
  nodes.status.textContent=alert.acknowledged?"Acknowledged":(alert.source==="local_model"?"Local model: ":"Simulated ")+alert.level+" event";
}
function update(){
  nodes.unread.textContent=countUnacknowledged(history)+" alerts";
  const summary=$("alert-summary");
  if(summary) summary.textContent=describeAlertStatus(history);
  nodes.historyCount.textContent=history.length+" events";
  const newest=history[0]||null;
  previewAlert(newest);
  newestId=newest?.id||null;
  nodes.acknowledge.disabled=!newest||newest.acknowledged;
  nodes.history.replaceChildren();
  const selection=$("history-filter").value;
  const visible=filterHistory(history,selection);
  $("history-filter-status").textContent=describeHistoryFilter(history.length,visible.length,selection);
  if(!visible.length){
    nodes.history.append(make("li","empty-history",history.length?"No alerts match the selected filter.":"No alerts in this session yet."));
    return;
  }
  for(const item of visible){
    const li=make("li","history-item level-"+item.level);
    const icon=make("span","history-icon",item.icon);icon.setAttribute("aria-hidden","true");
    const copy=make("div","history-copy");
    copy.append(make("span","history-priority",item.level.toUpperCase()+" PRIORITY"),make("strong",null,item.title),make("small",null,new Date(item.timestamp).toLocaleTimeString(undefined,{hour:"2-digit",minute:"2-digit",second:"2-digit"})+" • "+(item.acknowledged?"Acknowledged":"New")+" • "+item.score+"% "+(item.source==="local_model"?"model score":"simulated")));
    li.append(icon,copy);
    if(!item.acknowledged) {
      const button=make("button","small-button","Acknowledge");
      button.type="button";
      button.addEventListener("click",()=>acknowledgeAlert(item.id));
      li.append(button);
    }
    nodes.history.append(li);
  }
}
function simulate(event){
  const now=Date.now();
  const candidate=createAlert(event,0.92,now);
  const next=addAlert(history,candidate,now);
  if(next===history){
    announce("Similar low-priority alert recently shown. Try again shortly.");
    return;
  }
  history=next;
  update();
  void maybeSaveAlert(history[0]);
  maybeVibrate(candidate.vibration,candidate.event);
  announce("Simulation: "+candidate.title+". "+candidate.detail,candidate.level==="critical"||candidate.level==="high");
}
for(const [event,rule] of Object.entries(EVENTS)){
  const button=make("button","event-button");
  button.type="button";
  button.setAttribute("aria-label","Simulate "+rule.title);
  const symbol=make("span","event-emoji",rule.icon);symbol.setAttribute("aria-hidden","true");
  const title=make("strong",null,rule.title.replace(/^Possible /,""));
  const meta=make("small",null,rule.level.toUpperCase()+" · SIMULATE");
  button.append(symbol,title,meta);
  button.addEventListener("click",()=>simulate(event));
  nodes.buttons.append(button);
}
$("history-filter").addEventListener("change",update);
nodes.acknowledge.addEventListener("click",()=>{
  if(newestId){
    acknowledgeAlert(newestId);
  }
});
nodes.clear.addEventListener("click",()=>{
  history=[];
  update();
  announce("Session history cleared.");
});
nodes.vibration.addEventListener("change",()=>{
  maybeSaveSettings();
  nodes.haptic.textContent=nodes.vibration.checked?"Vibration enabled where browser/device permits.":"Vibration is off.";
  if(!nodes.vibration.checked && typeof navigator.vibrate==="function")navigator.vibrate(0);
});
nodes.contrast.addEventListener("change",()=>{document.body.classList.toggle("high-contrast",nodes.contrast.checked);maybeSaveSettings();});
nodes.largeText.addEventListener("change",()=>{document.body.classList.toggle("large-text",nodes.largeText.checked);maybeSaveSettings();});

function updatePresentationProfile() {
  presentationProfile=normalizeProfile({
    vibrationStyle:$("vibration-style").value,
    visualStyle:$("visual-style").value
  });
  document.body.classList.toggle("extra-emphasis",presentationProfile.visualStyle==="bold");
  update();
  $("personalization-result").textContent="Presentation changed for this session. Alert history and microphone remain unchanged.";
}
$("vibration-style").addEventListener("change",updatePresentationProfile);
$("visual-style").addEventListener("change",updatePresentationProfile);
$("preview-presentation").addEventListener("click",()=>{
  const event=previewEvent($("sample-priority").value);
  const sample=createAlert(event,0.92,Date.now());
  const info=describePresentation({...sample,source:"simulation"},presentationProfile.visualStyle);
  const output=$("personalization-result");
  output.replaceChildren();
  const wrapper=make("div","sample-alert level-"+sample.level+" "+info.emphasis);
  wrapper.append(make("strong",null,info.label+" · "+info.title),make("p",null,info.detail),
    make("small",null,"VISUAL SAMPLE ONLY · No sound recorded · No history saved"));
  output.append(wrapper);
});
$("preview-vibration").addEventListener("click",()=>{
  if(!nodes.vibration.checked){
    $("personalization-result").textContent="Enable vibration feedback first. No vibration was requested.";
    return;
  }
  const event=previewEvent($("sample-priority").value);
  const pattern=vibrationPattern(event,presentationProfile.vibrationStyle);
  maybeVibrate(pattern);
  $("personalization-result").textContent="Vibration preview requested for "+$("sample-priority").value+
    " priority, where browser and device support it. No sound was recorded.";
});

update();

const fileForm=$("file-form");
const fileInput=$("wav-file");
const fileStatus=$("file-status");
const classifyButton=$("classify-btn");
fileForm.addEventListener("submit",async(event)=>{
  event.preventDefault();
  if(!canUseAudio(verifiedMode,userAuthenticated)){
    fileStatus.textContent=audioAccessMessage(verifiedMode,userAuthenticated);
    return;
  }
  const file=fileInput.files?.[0];
  if(!file){fileStatus.textContent="Choose a WAV file first.";return;}
  classifyButton.disabled=true;
  fileStatus.textContent="Running local classification. No microphone is active.";
  try{
    const detected=await classifyFile(file);
    let added=0;
    for(const item of detected){
      const before=history;
      history=addAlert(history,item,Date.now());
      if(history!==before){
        added++;
        void maybeSaveAlert(history[0]);
        maybeVibrate(item.vibration,item.event);
      }
    }
    update();
    fileStatus.textContent=detected.length===0?"No tracked sound events exceeded the model-score threshold.":"Local model returned "+detected.length+" event(s); "+added+" alert(s) shown. Model scores are uncalibrated.";
    if(added) {
      const alert=history[0];
      announce("Local WAV model result: "+alert.title+". "+alert.detail,alert.level==="critical"||alert.level==="high");
    } else {
      announce(fileStatus.textContent);
    }
  } catch(error){
    // Do not display arbitrary backend exception text or file contents.
    fileStatus.textContent=error instanceof TypeError?error.message:friendlyConnectionError(error);
    announce(fileStatus.textContent);
  } finally {
    classifyButton.disabled=!canUseAudio(verifiedMode,userAuthenticated);
    fileInput.value="";
  }
});

const microphone=new MicrophoneSession({
  mediaDevices:navigator.mediaDevices,
  AudioContextClass:window.AudioContext||window.webkitAudioContext,
  fetcher:(...args)=>fetch(...args),
  onStatus:message=>{
    $("mic-status").textContent=message;
    $("mic-indicator").textContent=microphone.state==="active"?"Microphone active":"Microphone off";
    $("mic-start").disabled=microphone.state!=="idle" || !canUseAudio(verifiedMode,userAuthenticated);
    $("mic-stop").disabled=microphone.state==="idle";
  },
  onDetections:detected=>{
    let added=0;
    for(const item of detected){
      const before=history;
      history=addAlert(history,item,Date.now());
      if(history!==before){added++;void maybeSaveAlert(history[0]);maybeVibrate(item.vibration);}
    }
    update();
    if(added){
      const alert=history[0];
      announce("Local microphone model result: "+alert.title+". "+alert.detail,
        alert.level==="critical"||alert.level==="high");
    }
  }
});
$("mic-start").addEventListener("click",async()=>{
  if(!canUseAudio(verifiedMode,userAuthenticated)){
    $("mic-status").textContent=audioAccessMessage(verifiedMode,userAuthenticated);
    return;
  }
  $("mic-start").disabled=true;
  $("mic-stop").disabled=false;
  try{await microphone.start();}
  catch{
    $("mic-status").textContent="Microphone unavailable or permission declined. Check browser permissions and use Check local connection.";
    $("mic-start").disabled=false;
    $("mic-stop").disabled=true;
  }
});
$("mic-stop").addEventListener("click",async()=>{
  await microphone.stop();
  $("mic-start").disabled=!canUseAudio(verifiedMode,userAuthenticated);
  $("mic-stop").disabled=true;
  $("mic-indicator").textContent="Microphone off";
});
window.addEventListener("pagehide",()=>{void microphone.stop();});

$("check-connection").addEventListener("click",async()=>{
  const button=$("check-connection"), status=$("connection-status");
  button.disabled=true;
  status.textContent="Checking the local detector…";
  try {
    const result=await checkLocalService();
    status.textContent=result.message;
    announce(result.message);
  } finally {button.disabled=false;}
});


function syncAudioControls(){
  const allowed=canUseAudio(verifiedMode,userAuthenticated);
  $("mic-start").disabled=!allowed || microphone.state!=="idle";
  $("classify-btn").disabled=!allowed;
  $("wav-file").disabled=!allowed;
  if(!allowed && microphone.state!=="idle")void microphone.stop();
  if(!allowed){
    $("mic-status").textContent=audioAccessMessage(verifiedMode,userAuthenticated);
    $("file-status").textContent=audioAccessMessage(verifiedMode,userAuthenticated);
  }
}
window.addEventListener("abhayam:mode",event=>{
  verifiedMode=["simulation","database","local_model"].includes(event.detail?.mode)?event.detail.mode:"unavailable";
  syncAudioControls();
});
initializeAuth({onChange:(authenticated)=>{
  userAuthenticated=authenticated===true;
  syncAudioControls();
  if(!authenticated) {
    storageHistoryEnabled=false;
    storageSettingsEnabled=false;
    $("save-history").checked=false;
    $("save-preferences").checked=false;
    $("restore-alerts").disabled=true;
    $("restore-preferences").disabled=true;
  }
  for (const id of ["save-history","save-preferences","delete-saved"]) {
    $(id).disabled=!authenticated;
  }
  storageStatus(authenticated
    ?"Signed in. Choose what to save; saving is off by default."
    :"Sign in before using saved data. Unsaved simulator alerts still work.");
}});

$("save-history").addEventListener("change",()=>{
  storageHistoryEnabled=$("save-history").checked;
  $("restore-alerts").disabled=!storageHistoryEnabled;
  storageStatus(storageHistoryEnabled
    ?"Future alerts will be saved locally. Existing session alerts are not uploaded."
    :"Alert saving is off. Previously saved records remain until explicitly deleted.");
});
$("restore-alerts").addEventListener("click",async()=>{
  if(!storageHistoryEnabled) return;
  const button=$("restore-alerts");
  button.disabled=true;
  try {
    const saved=await loadAlerts();
    history=saved;
    update();
    storageStatus("Restored "+saved.length+" saved alerts. This replaces the current in-memory history.");
  } catch {storageStatus(STORAGE_MESSAGE);}
  finally {button.disabled=!storageHistoryEnabled;}
});
$("delete-saved").addEventListener("click",async()=>{
  const button=$("delete-saved");
  button.disabled=true;
  // Stop new saves and drain earlier ones before deleting persisted history.
  storageHistoryEnabled=false;
  $("save-history").checked=false;
  $("restore-alerts").disabled=true;
  try {
    await Promise.allSettled([...pendingSaves.values()]);
    const result=await deleteSavedAlerts();
    history=history.filter(item=>!item.storedId);
    update();
    storageStatus("Deleted "+result.deleted+" saved alert(s) from local SQLite. Unsaved session alerts remain.");
  } catch {storageStatus(STORAGE_MESSAGE);}
  finally {button.disabled=false;}
});
$("save-preferences").addEventListener("change",()=>{
  storageSettingsEnabled=$("save-preferences").checked;
  $("restore-preferences").disabled=!storageSettingsEnabled;
  storageStatus(storageSettingsEnabled
    ?"Future accessibility setting changes will be saved locally."
    :"Preference saving is off. Previously saved settings remain until changed.");
});
$("restore-preferences").addEventListener("click",async()=>{
  if(!storageSettingsEnabled) return;
  const button=$("restore-preferences");
  button.disabled=true;
  try {
    const saved=await loadSettings();
    nodes.contrast.checked=saved.high_contrast;
    nodes.largeText.checked=saved.large_text;
    nodes.vibration.checked=saved.vibration;
    document.body.classList.toggle("high-contrast",saved.high_contrast);
    document.body.classList.toggle("large-text",saved.large_text);
    nodes.haptic.textContent=saved.vibration?"Vibration enabled where supported.":"Vibration is off.";
    storageStatus("Saved accessibility preferences restored.");
  } catch {storageStatus(STORAGE_MESSAGE);}
  finally {button.disabled=!storageSettingsEnabled;}
});
