// Loaded only by the simulation-only POC-10 server.
const initialize = () => {
  const byId = id => document.getElementById(id);
  const heading = document.querySelector(".top .eyebrow");
  if (heading) heading.textContent = "WINTER HACKATHON • FINAL SIMULATION DEMO";
  const status = document.querySelector(".pill.offline");
  if (status) status.textContent = "Simulation only · No model loaded";
  const hint = document.querySelector(".disclaimer span:last-child");
  if (hint) hint.textContent = "Demonstration only: buttons show simulated sound alerts. This mode never captures microphone audio, performs AI inference, or makes emergency calls.";
  for(const id of ["save-history","save-preferences","restore-alerts","restore-preferences","delete-saved","auth-login","auth-logout","login-password"]) {
    const el=byId(id);if(el) el.disabled=true;
  }
  const storageStatus=byId("storage-status");
  if(storageStatus) storageStatus.textContent="Saving disabled in simulation-only mode. Use the Phase 2 local API server.";
  for (const id of ["mic-start", "mic-stop", "classify-btn", "wav-file"]) {
    const element = byId(id);
    if (element) element.disabled = true;
  }
  const micStatus = byId("mic-status");
  if (micStatus) micStatus.textContent = "Microphone disabled in simulation demo mode. Use the real local-model server for user-controlled audio testing.";
  const fileStatus = byId("file-status");
  if (fileStatus) fileStatus.textContent = "Audio classification disabled in simulation demo mode. The seven simulator buttons above remain available.";
  const connectionStatus = byId("connection-status");
  if (connectionStatus) connectionStatus.textContent = "Running in demo-only mode; no AI model required.";
  window.dispatchEvent(new CustomEvent("abhayam:mode",{detail:{mode:"simulation"}}));
  const statusCard = document.querySelector(".stats .stat strong");
  if (statusCard) statusCard.textContent = "Simulation only";
};
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initialize, {once: true});
} else {
  initialize();
}
