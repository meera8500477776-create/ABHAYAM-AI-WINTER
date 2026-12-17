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
function maybeVibrate(pattern){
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
  const card=make("div","alert-display level-"+alert.level);
  const symbol=make("span","alert-symbol",alert.icon);symbol.setAttribute("aria-hidden","true");
  const content=make("div","alert-copy");
  content.append(make("strong",null,alert.title),make("p",null,alert.detail));
  content.append(make("small",null,alert.score+"% simulated score • "+alert.level.toUpperCase()+" • "+(alert.acknowledged?"Acknowledged":"Needs acknowledgement")));
  card.append(symbol,content);
  nodes.preview.append(card);
  nodes.status.textContent=alert.acknowledged?"Acknowledged":"Simulated "+alert.level+" event";
}
function update(){
  nodes.unread.textContent=countUnacknowledged(history)+" alerts";
  nodes.historyCount.textContent=history.length+" events";
  const newest=history[0]||null;
  previewAlert(newest);
  newestId=newest?.id||null;
  nodes.acknowledge.disabled=!newest||newest.acknowledged;
  nodes.history.replaceChildren();
  if(!history.length){
    nodes.history.append(make("li","empty-history","Your simulated alerts will appear here."));
    return;
  }
  for(const item of history){
    const li=make("li","history-item level-"+item.level);
    const icon=make("span","history-icon",item.icon);icon.setAttribute("aria-hidden","true");
    const copy=make("div","history-copy");
    copy.append(make("strong",null,item.title),make("small",null,new Date(item.timestamp).toLocaleTimeString(undefined,{hour:"2-digit",minute:"2-digit",second:"2-digit"})+" • "+(item.acknowledged?"Acknowledged":"New")+" • "+item.score+"% simulated"));
    li.append(icon,copy);
    if(!item.acknowledged) {
      const button=make("button","small-button","Acknowledge");
      button.type="button";
      button.addEventListener("click",()=>{history=acknowledge(history,item.id);update();announce("Alert acknowledged.");});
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
  maybeVibrate(candidate.vibration);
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
nodes.acknowledge.addEventListener("click",()=>{
  if(newestId){
    history=acknowledge(history,newestId);
    update();
    announce("Latest alert acknowledged.");
  }
});
nodes.clear.addEventListener("click",()=>{
  history=[];
  update();
  announce("Simulation history cleared.");
});
nodes.vibration.addEventListener("change",()=>{
  nodes.haptic.textContent=nodes.vibration.checked?"Vibration enabled where browser/device permits.":"Vibration is off.";
  if(!nodes.vibration.checked && typeof navigator.vibrate==="function")navigator.vibrate(0);
});
nodes.contrast.addEventListener("change",()=>document.body.classList.toggle("high-contrast",nodes.contrast.checked));
nodes.largeText.addEventListener("change",()=>document.body.classList.toggle("large-text",nodes.largeText.checked));
update();
