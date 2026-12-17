// Loaded only by the Phase 2 SQLite dashboard server. Sound recognition
// stays a separate optional integration, never faked by the database server.
function initialize() {
  const el=id=>document.getElementById(id);
  window.dispatchEvent(new CustomEvent("abhayam:mode",{detail:{mode:"database"}}));
  const pill=document.querySelector(".pill.offline");
  if(pill) pill.textContent="Local SQLite dashboard · Sound detector not connected";
  const stat=document.querySelector(".stats .stat strong");
  if(stat) stat.textContent="Simulation + saved history";
  const label=document.querySelector(".top .eyebrow");
  if(label) label.textContent="WINTER HACKATHON • PHASE 2.3";
  for(const id of ["mic-start","mic-stop","classify-btn","wav-file"]) {
    const node=el(id);
    if(node) node.disabled=true;
  }
  const mic=el("mic-status");
  if(mic) mic.textContent="Microphone is disabled on the Phase 2 database server; simulation alerts and opt-in storage work here.";
  const file=el("file-status");
  if(file) file.textContent="Real audio classification is not connected to this database server.";
}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",initialize,{once:true});
else initialize();
