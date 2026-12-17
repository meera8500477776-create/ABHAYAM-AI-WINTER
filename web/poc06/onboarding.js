/** Phase 3.2: browser-only navigation and truthful mode guidance.
 * Does not store user identity, passwords, or preferences.
 */
export const MODES=Object.freeze({
  simulation:{label:"Simulation only",description:"Use sample buttons to explore alerts. No microphone or model classification is available.",supportsMicrophone:false,supportsStorage:false},
  database:{label:"Local storage demo",description:"Sample alerts can be saved after local sign-in and separate consent. Live sound detection is disabled.",supportsMicrophone:false,supportsStorage:true},
  local_model:{label:"Local AI monitoring",description:"A separately installed local sound model is connected. Microphone monitoring requires your permission; saved history needs separate consent.",supportsMicrophone:true,supportsStorage:true},
  unavailable:{label:"Mode not confirmed",description:"Check the connection before attempting live classification. Sample alerts are available.",supportsMicrophone:false,supportsStorage:false}
});
export function describeMode(mode) {
  return typeof mode==="string" && Object.hasOwn(MODES,mode)?MODES[mode]:MODES.unavailable;
}
export function navDestination(hash) {
  const allowed=new Set(["#dashboard","#simulator","#live-microphone","#local-file","#preview","#history","#settings","#local-account","#saved-data","#getting-started"]);
  return allowed.has(hash)?hash:"#dashboard";
}
export function initOnboarding(root=document,win=window) {
  const modeNode=root.getElementById("experience-mode");
  const heading=root.getElementById("experience-description");
  function refresh(mode) {
    const data=describeMode(mode);
    if(modeNode)modeNode.textContent=data.label;
    if(heading)heading.textContent=data.description;
  }
  // The server may load its mode-specific script after this module. A single
  // custom event provides truthful labels; no client guesses from hostname.
  win.addEventListener("abhayam:mode",event=>refresh(event.detail?.mode));
  refresh("unavailable");
  const links=Array.from(root.querySelectorAll('nav[aria-label="Main navigation"] a[href^="#"]'));
  function markCurrent() {
    const current=navDestination(win.location.hash);
    for(const link of links){
      const selected=link.getAttribute("href")===current;
      if(selected)link.setAttribute("aria-current","location");
      else link.removeAttribute("aria-current");
      link.classList.toggle("active",selected);
    }
  }
  win.addEventListener("hashchange",markCurrent);
  for(const link of links) link.addEventListener("click",()=>queueMicrotask(markCurrent));
  markCurrent();
  return {refresh,markCurrent};
}
if(typeof document!=="undefined" && typeof window!=="undefined"){
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",()=>initOnboarding(),{once:true});
  else initOnboarding();
}
