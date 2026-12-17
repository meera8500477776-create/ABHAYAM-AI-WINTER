// Browser-side simulation. Matches POC-04 event labels; no microphone or cloud calls.
export const EVENTS = Object.freeze({
  fire_alarm: Object.freeze({title:"Possible fire alarm",detail:"Check your surroundings and follow local safety procedures.",level:"critical",icon:"🚨",vibration:[500,200,500,200,500]}),
  smoke_alarm: Object.freeze({title:"Possible smoke alarm",detail:"Check your surroundings and follow local safety procedures.",level:"critical",icon:"🚨",vibration:[500,200,500,200,500]}),
  emergency_siren: Object.freeze({title:"Possible emergency siren",detail:"Stay aware of your surroundings.",level:"high",icon:"🚑",vibration:[350,150,350]}),
  car_horn: Object.freeze({title:"Possible vehicle horn",detail:"Look around before moving.",level:"high",icon:"🚗",vibration:[300,150,300]}),
  doorbell: Object.freeze({title:"Possible doorbell",detail:"Someone may be at the door.",level:"low",icon:"🚪",vibration:[200]}),
  knock: Object.freeze({title:"Possible knock",detail:"Someone may be knocking.",level:"low",icon:"✊",vibration:[200]}),
  baby_cry: Object.freeze({title:"Possible baby crying",detail:"A baby may need attention.",level:"medium",icon:"👶",vibration:[250,100,250]})
});
export const MIN_SCORE=0.65;
export const COOLDOWN_MS=8000;
export const MAX_AGE_MS=30000;
export const MAX_HISTORY=30;
export const SEVERITIES=Object.freeze(["critical","high","medium","low"]);

export function createAlert(event, score, time=Date.now()) {
  if (!Object.hasOwn(EVENTS,event)) throw new TypeError("Unsupported event");
  if (typeof score!=="number" || !Number.isFinite(score) || score<0 || score>1) throw new TypeError("Invalid score");
  if (!Number.isFinite(time)) throw new TypeError("Invalid timestamp");
  if (score<MIN_SCORE) return null;
  const meta=EVENTS[event];
  return Object.freeze({id:null,event,title:meta.title,detail:meta.detail,level:meta.level,icon:meta.icon,
    vibration:[...meta.vibration],score:Math.round(score*100),timestamp:time,acknowledged:false});
}
export function canEmit(next,history,now=Date.now()) {
  if (!next) return false;
  if (!Number.isFinite(now)||next.timestamp>now+1000||next.timestamp<now-MAX_AGE_MS) return false;
  if (next.level==="critical"||next.level==="high") return true;
  return !history.some(previous=>previous.event===next.event && next.timestamp>=previous.timestamp
    && next.timestamp-previous.timestamp<COOLDOWN_MS);
}
export function addAlert(history,next,now=Date.now()) {
  if (!canEmit(next,history,now)) return history;
  const id=String(now)+"-"+String(history.length+1);
  return [{...next,id},...history].slice(0,MAX_HISTORY);
}
export function acknowledge(history,id) {
  return history.map(item=>item.id===id?{...item,acknowledged:true}:item);
}
export function countUnacknowledged(history) {
  return history.filter(item=>!item.acknowledged).length;
}
export function highestLevel(history) {
  const open=history.filter(item=>!item.acknowledged);
  return SEVERITIES.find(level=>open.some(item=>item.level===level))||null;
}
