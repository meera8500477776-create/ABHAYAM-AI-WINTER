import {EVENTS,SEVERITIES} from "./alerts.js";

export const HISTORY_FILTERS=Object.freeze(["all","unacknowledged",...SEVERITIES]);

export function filterHistory(items,filter="all") {
  if(!Array.isArray(items)) throw new TypeError("History must be an array");
  if(!HISTORY_FILTERS.includes(filter)) throw new TypeError("Unsupported history filter");
  if(filter==="all") return [...items];
  if(filter==="unacknowledged") return items.filter(item=>item.acknowledged===false);
  return items.filter(item=>item.level===filter);
}

export function describeHistoryFilter(total,shown,filter) {
  if(!Number.isSafeInteger(total)||total<0||!Number.isSafeInteger(shown)||shown<0||shown>total)
    throw new TypeError("Invalid alert counts");
  if(!HISTORY_FILTERS.includes(filter)) throw new TypeError("Unsupported history filter");
  const kind=filter==="all"?"all events":filter==="unacknowledged"?"unacknowledged events":filter+" priority events";
  return shown+" of "+total+" "+kind+" shown";
}

export function describeAlertStatus(history) {
  if(!Array.isArray(history)) throw new TypeError("History must be an array");
  const open=history.filter(item=>item.acknowledged===false);
  const critical=open.filter(item=>item.level==="critical").length;
  const high=open.filter(item=>item.level==="high").length;
  if(critical) return critical+" unacknowledged critical alert"+(critical===1?"":"s");
  if(high) return high+" unacknowledged high-priority alert"+(high===1?"":"s");
  return open.length?open.length+" unacknowledged alerts":"No unacknowledged alerts";
}
