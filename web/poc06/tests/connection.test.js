import test from "node:test";
import assert from "node:assert/strict";
import {checkLocalService,friendlyConnectionError,LOCAL_CONNECTION_MESSAGE} from "../connection.js";
import {classifyFile} from "../live.js";

test("offline browser failure is understandable and contains no technical stack",async()=>{
 const result=await checkLocalService(async()=>{throw new TypeError("Failed to fetch")});
 assert.equal(result.ready,false);
 assert.equal(result.message,LOCAL_CONNECTION_MESSAGE);
 assert.ok(!result.message.includes("fetch"));
});
test("local detector ready",async()=>{
 const r=await checkLocalService(async(url,opts)=>{
  assert.equal(url,"/api/health");assert.equal(opts.credentials,"same-origin");
  return {ok:true,json:async()=>({status:"ready",mode:"local_model"})};
 });
 assert.equal(r.ready,true);
 assert.match(r.message,/ready/);
});
test("invalid health response is a friendly unready state",async()=>{
 const r=await checkLocalService(async()=>({ok:true,json:async()=>({hello:"world"})}));
 assert.equal(r.ready,false);
});
test("invalid JSON health response handled safely",async()=>{
 const r=await checkLocalService(async()=>({ok:true,json:async()=>{throw new Error("private-stack")}}));
 assert.equal(r.ready,false);
 assert.ok(!r.message.includes("private-stack"));
});
test("HTTP outage results in friendly status",async()=>{
 const r=await checkLocalService(async()=>({ok:false,status:503}));
 assert.equal(r.message,LOCAL_CONNECTION_MESSAGE);
});
test("cancelled and timed-out requests have specific messages",()=>{
 assert.match(friendlyConnectionError({name:"AbortError"}),/cancelled/);
 assert.match(friendlyConnectionError({name:"TimeoutError"}),/too long/);
});
test("classification network exception never displays raw fetch error",async()=>{
 const file={name:"sample.wav",size:50,arrayBuffer:async()=>new Uint8Array(50).buffer};
 await assert.rejects(
   classifyFile(file,async()=>{throw new TypeError("Failed to fetch")}),
   err=>err.message===LOCAL_CONNECTION_MESSAGE
 );
});
test("classification transport exception does not leak private information",async()=>{
 const file={name:"sample.wav",size:50,arrayBuffer:async()=>new Uint8Array(50).buffer};
 await assert.rejects(
   classifyFile(file,async()=>{throw new Error("private-system-path")}),
   err=>!err.message.includes("private-system-path")
 );
});

test("simulation-only server is not mistaken for offline failure or real model readiness",async()=>{
 const result=await checkLocalService(async()=>({
   ok:true,
   json:async()=>({status:"demo",mode:"simulation_only"})
 }));
 assert.equal(result.ready,false);
 assert.match(result.message,/Simulation demo is running/);
 assert.match(result.message,/disabled/);
});
