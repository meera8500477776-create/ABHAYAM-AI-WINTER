/** Phase 3.3: session-only accessible alert presentation preferences.
 * Pure functions, no browser storage, network requests, or silent audio capture.
 */
import {EVENTS,SEVERITIES} from "./alerts.js";

export const VIBRATION_STYLES=Object.freeze(["gentle","standard","strong"]);
export const VISUAL_STYLES=Object.freeze(["standard","bold"]);
export const DEFAULT_PROFILE=Object.freeze({vibrationStyle:"standard",visualStyle:"standard"});

export function normalizeProfile(value) {
  if(!value || typeof value!=="object") return {...DEFAULT_PROFILE};
  return {
    vibrationStyle:VIBRATION_STYLES.includes(value.vibrationStyle)?value.vibrationStyle:"standard",
    visualStyle:VISUAL_STYLES.includes(value.visualStyle)?value.visualStyle:"standard"
  };
}

export function vibrationPattern(event,style="standard") {
  if(!Object.hasOwn(EVENTS,event)) throw new TypeError("Unknown sound event");
  if(!VIBRATION_STYLES.includes(style)) throw new TypeError("Unknown vibration style");
  const base=EVENTS[event].vibration;
  // Cap every segment and the total to avoid unexpectedly prolonged vibration.
  const scale=style==="gentle"?.5:style==="strong"?1.3:1;
  const segments=base.map((ms,i)=>Math.min(700,Math.max(i%2?40:80,Math.round(ms*scale))));
  if(segments.reduce((sum,ms)=>sum+ms,0)>2500)throw new RangeError("Vibration pattern too long");
  return segments;
}

export function previewEvent(level) {
  if(!SEVERITIES.includes(level)) throw new TypeError("Unknown alert severity");
  return {
    critical:"fire_alarm",
    high:"car_horn",
    medium:"baby_cry",
    low:"doorbell"
  }[level];
}

export function describePresentation(alert,style="standard") {
  if(!alert || !Object.hasOwn(EVENTS,alert.event)) throw new TypeError("Unknown alert");
  if(!VISUAL_STYLES.includes(style)) throw new TypeError("Unknown presentation style");
  const level=EVENTS[alert.event].level;
  return {
    label:level.toUpperCase()+" PRIORITY",
    title:EVENTS[alert.event].title,
    detail:EVENTS[alert.event].detail,
    source:alert.source==="local_model"?"Local model result (uncalibrated)":"Simulated event",
    emphasis:style==="bold"?"extra-emphasis":"standard-emphasis",
    acknowledgement:alert.acknowledged?"Acknowledged":"Needs acknowledgement"
  };
}
