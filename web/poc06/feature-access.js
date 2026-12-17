/** Explicit feature availability. A local model never authorizes microphone
 * capture unless the user is also signed in and chooses Start.
 */
export const MODES=Object.freeze(["simulation","database","local_model","unavailable"]);
export function canUseAudio(mode,authenticated) {
  return mode==="local_model" && authenticated===true;
}
export function audioAccessMessage(mode,authenticated) {
  if(mode!=="local_model")return "Audio classification requires the separate local AI server with an installed model.";
  if(!authenticated)return "Sign in to this local server before enabling the microphone or uploading audio.";
  return "Audio ready. Capture and uploads still require your explicit action.";
}
