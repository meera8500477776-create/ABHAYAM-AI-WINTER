import {friendlyConnectionError} from "./connection.js";
import {EVENTS, createAlert} from "./alerts.js";

export const MAX_WAV_BYTES = 324096;
export function parseDetections(payload, now = Date.now()) {
  if (!payload || payload.mode !== "local_model" || !Array.isArray(payload.detections) || payload.detections.length > 7) {
    throw new TypeError("Unexpected local inference response");
  }
  const results = [];
  const seen = new Set();
  for (const item of payload.detections) {
    if (!item || typeof item.event !== "string" || !Object.hasOwn(EVENTS, item.event) || seen.has(item.event)) {
      throw new TypeError("Invalid detector event");
    }
    seen.add(item.event);
    const alert = createAlert(item.event, item.score, now);
    if (alert) results.push({...alert, source: "local_model"});
  }
  return results;
}

export async function classifyFile(file, request = fetch, now = Date.now()) {
  if (!file || !/\.wav$/i.test(file.name || "")) throw new TypeError("Choose a .wav file");
  if (!Number.isFinite(file.size) || file.size < 44 || file.size > MAX_WAV_BYTES) {
    throw new TypeError("WAV recording must be 10 seconds or shorter (16 kHz mono PCM16)");
  }
  const bytes = await file.arrayBuffer();
  if (bytes.byteLength !== file.size) throw new TypeError("Incomplete WAV file");
  let response;
  try {
    response = await request("/api/classify", {
      method: "POST",
      headers: {"Content-Type": "audio/wav"},
      body: bytes,
      credentials: "same-origin",
      cache: "no-store",
    });
  } catch (error) {
    throw new Error(friendlyConnectionError(error));
  }
  if (!response.ok) throw new Error("Local classifier unavailable or file unsupported (HTTP " + response.status + ")");
  return parseDetections(await response.json(), now);
}
