/** Friendly, non-technical connection feedback with no private exception data. */
export const LOCAL_CONNECTION_MESSAGE =
  "Cannot reach the local sound detector. Start the ABHAYAM local server, then try again. Simulation buttons still work.";

export function friendlyConnectionError(error) {
  if (error?.name === "AbortError") return "Audio request cancelled.";
  if (error?.name === "TimeoutError") return "Local sound detection took too long. Check the model and try again.";
  return LOCAL_CONNECTION_MESSAGE;
}

export async function checkLocalService(request=fetch) {
  let response;
  try {
    response=await request("/api/health", {method:"GET", credentials:"same-origin", cache:"no-store"});
  } catch (error) {
    return {ready:false, message:friendlyConnectionError(error)};
  }
  if (!response?.ok) return {ready:false,message:LOCAL_CONNECTION_MESSAGE};
  try {
    const data=await response.json();
    if (data?.status==="demo" && data?.mode==="simulation_only") {
      return {ready:false, message:"Simulation demo is running. Real AI sound detection is disabled; use the event simulator above."};
    }
    if (data?.status==="ready" && data?.mode==="local_model") {
      return {ready:true,message:"Local sound detector is ready on this computer."};
    }
  } catch {/* Hide invalid backend response details. */}
  return {ready:false,message:LOCAL_CONNECTION_MESSAGE};
}
