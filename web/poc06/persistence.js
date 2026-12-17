import {EVENTS, createAlert} from "./alerts.js";

export const STORAGE_MESSAGE = "Local storage is unavailable. Your current session still works.";

async function api(path, {method="GET", body, request=fetch}={}) {
  let response;
  try {
    response=await request(path,{
      method,
      credentials:"same-origin",
      cache:"no-store",
      ...(body===undefined?{}:{headers:{"Content-Type":"application/json"},body:JSON.stringify(body)}),
    });
  } catch {
    throw new Error(STORAGE_MESSAGE);
  }
  if (!response?.ok) throw new Error(STORAGE_MESSAGE);
  try {return await response.json();}
  catch {throw new Error(STORAGE_MESSAGE);}
}

export function validateSavedItem(row) {
  if (!row || typeof row!=="object" || typeof row.id!=="string" ||
      !/^[0-9a-f]{8}-[0-9a-f-]{27,}$/.test(row.id) ||
      !Object.hasOwn(EVENTS,row.event) || !["simulation","local_model"].includes(row.source) ||
      typeof row.score!=="number" || !Number.isFinite(row.score) || row.score<0 || row.score>1 ||
      !Number.isSafeInteger(row.created_at) || row.created_at<0 ||
      typeof row.acknowledged!=="boolean") throw new TypeError("Invalid saved alert");
  const base=createAlert(row.event,row.score,row.created_at*1000);
  if (!base) throw new TypeError("Invalid saved score");
  return {...base,id:"db-"+row.id,storedId:row.id,source:row.source,acknowledged:row.acknowledged};
}

export function validateSavedSettings(value) {
  if(!value || typeof value!=="object") throw new TypeError("Invalid stored preferences");
  for(const key of ["high_contrast","large_text","vibration"]) {
    if(typeof value[key]!=="boolean") throw new TypeError("Invalid stored preferences");
  }
  return {high_contrast:value.high_contrast,large_text:value.large_text,vibration:value.vibration};
}

export async function saveAlert(alert,request=fetch) {
  if(!alert || !Object.hasOwn(EVENTS,alert.event)) throw new TypeError("Invalid alert");
  const source=alert.source==="local_model"?"local_model":"simulation";
  const score=alert.score/100;
  if(!Number.isFinite(score) || score<0 || score>1) throw new TypeError("Invalid alert score");
  const item=await api("/api/v1/alerts",{method:"POST",body:{event:alert.event,score,source},request});
  return validateSavedItem(item);
}

export async function loadAlerts(request=fetch) {
  const data=await api("/api/v1/alerts?limit=30",{request});
  if(!data || !Array.isArray(data.items) || data.items.length>30) throw new TypeError("Invalid saved history");
  return data.items.map(validateSavedItem);
}

export async function acknowledgeSaved(id,request=fetch) {
  if(!/^[a-f0-9-]{36}$/.test(id)) throw new TypeError("Invalid saved identifier");
  return api("/api/v1/alerts/"+encodeURIComponent(id)+"/ack",{method:"PATCH",request});
}

export async function deleteSavedAlerts(request=fetch) {
  return api("/api/v1/alerts",{method:"DELETE",request});
}

export async function saveSettings(settings,request=fetch) {
  return validateSavedSettings(await api("/api/v1/preferences",{
    method:"PUT",body:validateSavedSettings(settings),request
  }));
}

export async function loadSettings(request=fetch) {
  return validateSavedSettings(await api("/api/v1/preferences",{request}));
}
