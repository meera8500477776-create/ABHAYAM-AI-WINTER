import test from "node:test";
import assert from "node:assert/strict";
import {parseDetections, classifyFile, MAX_WAV_BYTES} from "../live.js";

const now=1700000000000;
test("local detections create model-labelled events",()=>{
  const out=parseDetections({mode:"local_model",detections:[{event:"doorbell",score:.92}]},now);
  assert.equal(out.length,1);
  assert.equal(out[0].source,"local_model");
  assert.equal(out[0].score,92);
});
test("empty model result is valid",()=>assert.deepEqual(parseDetections({mode:"local_model",detections:[]},now),[]));
test("low scored event does not emit",()=>assert.deepEqual(parseDetections({mode:"local_model",detections:[{event:"doorbell",score:.2}]},now),[]));
test("unknown events never reach dashboard",()=>assert.throws(()=>parseDetections({mode:"local_model",detections:[{event:"alien",score:.99}]},now),TypeError));
test("prototype pollution label is rejected",()=>assert.throws(()=>parseDetections({mode:"local_model",detections:[{event:"__proto__",score:.9}]},now),TypeError));
test("duplicates rejected",()=>assert.throws(()=>parseDetections({mode:"local_model",detections:[{event:"doorbell",score:.9},{event:"doorbell",score:.9}]},now),TypeError));
test("missing or malformed mode rejected",()=>assert.throws(()=>parseDetections({mode:"simulation",detections:[]}),TypeError));
test("invalid model score rejected",()=>assert.throws(()=>parseDetections({mode:"local_model",detections:[{event:"doorbell",score:1.9}]}),TypeError));
test("too many detection objects rejected",()=>assert.throws(()=>parseDetections({mode:"local_model",detections:Array(8).fill({})}),TypeError));
test("max WAV size is bounded",()=>assert.equal(MAX_WAV_BYTES,324096));
test("rejects non-WAV filename",async()=>await assert.rejects(classifyFile({name:"secret.mp3",size:100}),TypeError));
test("rejects oversized WAV",async()=>await assert.rejects(classifyFile({name:"test.wav",size:MAX_WAV_BYTES+1}),TypeError));
test("rejects incomplete file bytes",async()=>await assert.rejects(classifyFile({name:"test.wav",size:99,arrayBuffer:async()=>new ArrayBuffer(44)}),TypeError));
test("posts explicitly-selected WAV bytes to local API",async()=>{
  let called=false;
  const bytes=new Uint8Array(50);
  const file={name:"clip.wav",size:bytes.length,arrayBuffer:async()=>bytes.buffer};
  const request=async(url,opts)=>{
    called=true;
    assert.equal(url,"/api/classify");
    assert.equal(opts.method,"POST");
    assert.equal(opts.headers["Content-Type"],"audio/wav");
    assert.equal(opts.credentials,"same-origin");
    assert.equal(opts.body,bytes.buffer);
    return {ok:true,json:async()=>({mode:"local_model",detections:[{event:"car_horn",score:0.83}]})};
  };
  const out=await classifyFile(file,request,now);
  assert.ok(called);
  assert.equal(out[0].event,"car_horn");
  assert.equal(out[0].score,83);
});
test("server error is handled, not treated as a detection",async()=>{
  const file={name:"test.wav",size:50,arrayBuffer:async()=>new Uint8Array(50).buffer};
  await assert.rejects(classifyFile(file,async()=>({ok:false,status:422})),/HTTP 422/);
});
