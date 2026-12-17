import test from "node:test";
import assert from "node:assert/strict";
import {STORAGE_MESSAGE,validateSavedItem,validateSavedSettings,saveAlert,loadAlerts,
  acknowledgeSaved,deleteSavedAlerts,saveSettings,loadSettings} from "../persistence.js";

const row={id:"123e4567-e89b-42d3-a456-426614174000",event:"doorbell",score:.92,
  source:"simulation",created_at:1700000000,acknowledged:false};
const mock=(data,status=200)=>async()=>({ok:status>=200&&status<300,status,
  json:async()=>data});
test("read a validated saved alert into accessible UI state",()=>{
 const result=validateSavedItem(row);
 assert.equal(result.id,"db-"+row.id);
 assert.equal(result.storedId,row.id);
 assert.equal(result.score,92);
 assert.equal(result.timestamp,1700000000000);
 assert.equal(result.acknowledged,false);
});
test("stored records cannot inject unknown event labels",()=>{
 assert.throws(()=>validateSavedItem({...row,event:"<script>"}),TypeError);
});
test("bad persisted score and time are rejected",()=>{
 assert.throws(()=>validateSavedItem({...row,score:NaN}),TypeError);
 assert.throws(()=>validateSavedItem({...row,created_at:-1}),TypeError);
});
test("preference response must contain booleans",()=>{
 assert.deepEqual(validateSavedSettings({high_contrast:true,large_text:false,vibration:false}),
   {high_contrast:true,large_text:false,vibration:false});
 assert.throws(()=>validateSavedSettings({high_contrast:1,large_text:false,vibration:false}));
});
test("writing a new alert sends only allowlisted metadata",async()=>{
 let captured;
 const request=async(url,opts)=>{captured={url,opts};return {ok:true,json:async()=>row};};
 const saved=await saveAlert({event:"doorbell",score:92,source:"simulation"},request);
 assert.equal(saved.storedId,row.id);
 assert.equal(captured.url,"/api/v1/alerts");
 assert.equal(captured.opts.method,"POST");
 assert.equal(captured.opts.credentials,"same-origin");
 assert.deepEqual(JSON.parse(captured.opts.body),{event:"doorbell",score:.92,source:"simulation"});
});
test("read history via explicit request",async()=>{
 const stored=await loadAlerts(mock({items:[row]}));
 assert.equal(stored.length,1);
 assert.equal(stored[0].source,"simulation");
});
test("invalid history response rejected",async()=>{
 await assert.rejects(loadAlerts(mock({items:[{...row,event:"unknown"}]})),TypeError);
});
test("acknowledgement sends PATCH for stored id",async()=>{
 let method;
 await acknowledgeSaved(row.id,async(_,opts)=>{method=opts.method;return {ok:true,json:async()=>row};});
 assert.equal(method,"PATCH");
});
test("invalid stored id cannot be sent to backend",async()=>{
 await assert.rejects(acknowledgeSaved("../secret"),TypeError);
});
test("explicit delete uses DELETE",async()=>{
 let url,method;
 await deleteSavedAlerts(async(u,o)=>{url=u;method=o.method;return {ok:true,json:async()=>({deleted:3})};});
 assert.equal(url,"/api/v1/alerts");assert.equal(method,"DELETE");
});
test("preferences are saved only when called",async()=>{
 let sent;
 await saveSettings({high_contrast:true,large_text:false,vibration:false},
   async(_,opts)=>{sent=JSON.parse(opts.body);return {ok:true,json:async()=>sent};});
 assert.deepEqual(sent,{high_contrast:true,large_text:false,vibration:false});
});
test("preferences may be restored",async()=>{
 const got=await loadSettings(mock({high_contrast:false,large_text:true,vibration:false}));
 assert.equal(got.large_text,true);
});
test("transport errors show friendly message without low-level error",async()=>{
 await assert.rejects(loadAlerts(async()=>{throw new Error("Failed to fetch: 127.0.0.1")}),
   error=>error.message===STORAGE_MESSAGE);
});
test("unsuccessful API responses do not expose internals",async()=>{
 await assert.rejects(deleteSavedAlerts(mock({stack:"secret"},500)),
   error=>error.message===STORAGE_MESSAGE);
});
