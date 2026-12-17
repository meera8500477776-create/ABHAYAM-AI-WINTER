// Injected only by the Phase 2.5 authenticated + locally installed YAMNet server.
function initialize() {
  const el = id => document.getElementById(id);
  window.dispatchEvent(new CustomEvent("abhayam:mode",{detail:{mode:"local_model"}}));
  const pill = document.querySelector(".pill.offline");
  if(pill) pill.textContent="Local AI + SQLite · Model required";
  const label = document.querySelector(".top .eyebrow");
  if(label) label.textContent="WINTER HACKATHON • PHASE 2.5";
  const state = document.querySelector(".stats .stat strong");
  if(state) state.textContent="User-controlled detection";
  const mic = el("mic-status");
  if(mic) mic.textContent="Sign in, then choose Start microphone monitoring. The microphone remains off until you explicitly approve it.";
  const file = el("file-status");
  if(file) file.textContent="Sign in, select your own consented WAV recording, then choose Classify. Audio is not saved to SQLite.";
  const note = document.querySelector(".disclaimer span:last-child");
  if(note) note.textContent="Prototype only. Real model scores are uncalibrated and cannot be relied on for emergencies. Microphone and saving each require explicit user choices.";
}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",initialize,{once:true});
else initialize();
