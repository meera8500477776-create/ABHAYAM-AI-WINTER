import test from "node:test";
import assert from "node:assert/strict";
import {resampleMono,encodeWav,makeWavFile,MicrophoneSession} from "../microphone.js";

test("48 kHz browser window resamples to 16 kHz two-second audio",()=>{
  const data=new Float32Array(96000);
  data.fill(0.25);
  const result=resampleMono(data,48000);
  assert.equal(result.length,32000);
  assert.ok(Math.abs(result[0]-0.25)<0.00001);
});
test("44.1 kHz audio resamples to the exact required window",()=>{
  assert.equal(resampleMono(new Float32Array(88200),44100).length,32000);
});
test("WAV encoding has RIFF mono PCM16 16k header and bounded duration",()=>{
  const wav=encodeWav(new Float32Array(32000));
  const v=new DataView(wav);
  const chars=(start,len)=>Array.from({length:len},(_,i)=>String.fromCharCode(v.getUint8(start+i))).join("");
  assert.equal(chars(0,4),"RIFF");
  assert.equal(chars(8,4),"WAVE");
  assert.equal(v.getUint16(20,true),1);
  assert.equal(v.getUint16(22,true),1);
  assert.equal(v.getUint32(24,true),16000);
  assert.equal(v.getUint16(34,true),16);
  assert.equal(v.getUint32(40,true),64000);
  assert.equal(wav.byteLength,64044);
});
test("PCM values clamp rather than wrap",()=>{
  const wav=encodeWav(new Float32Array([-2,-1,0,1,2]));
  const v=new DataView(wav);
  assert.deepEqual(Array.from({length:5},(_,i)=>v.getInt16(44+i*2,true)),[-32768,-32768,0,32767,32767]);
});
test("generated mic file matches local API contract",async()=>{
  const file=makeWavFile(new Float32Array(96000),48000);
  assert.equal(file.name,"microphone-window.wav");
  assert.equal(file.size,64044);
  assert.equal((await file.arrayBuffer()).byteLength,file.size);
});
test("invalid source sample rates rejected",()=>{
  for(const rate of [0,NaN,44099.5,999999])assert.throws(()=>resampleMono(new Float32Array(100),rate),TypeError);
});
test("empty or invalid samples rejected",()=>{
  assert.throws(()=>resampleMono(new Float32Array(0),48000),TypeError);
  assert.throws(()=>resampleMono(new Float32Array([NaN]),48000),TypeError);
  assert.throws(()=>encodeWav(new Float32Array([Infinity])),TypeError);
});
test("oversized source windows rejected",()=>assert.throws(()=>resampleMono(new Float32Array(200000),48000),TypeError));
test("zero-length PCM and unsupported WAV target rejected",()=>{
  assert.throws(()=>encodeWav(new Float32Array([])),TypeError);
  assert.throws(()=>encodeWav(new Float32Array([0]),48000),TypeError);
});

function fixture(){
  const events=[];
  const track={stopped:0,stop(){this.stopped++;},addEventListener(){}};
  const stream={getTracks(){return [track]},getAudioTracks(){return [track]}};
  const media={getUserMedia:async()=>{events.push("permission");return stream;}};
  class Context {
    constructor(){
      this.sampleRate=48000;
      this.destination={};
      this.audioWorklet={addModule:async(path)=>{events.push(path);}};
      this.closed=false;
    }
    createMediaStreamSource(){return {connect(){},disconnect(){}};}
    createGain(){return {gain:{value:1},connect(){},disconnect(){}};}
    async resume(){events.push("resumed");}
    async close(){this.closed=true;events.push("closed");}
  }
  class Node{
    constructor(){this.port={onmessage:null,postMessage:(message)=>events.push(message)};}
    connect(){}
    disconnect(){events.push("disconnected");}
  }
  return {events,track,stream,media,Context,Node};
}

test("session asks permission only on explicit start and stops tracks",async()=>{
  const f=fixture();
  const previous=globalThis.AudioWorkletNode;
  globalThis.AudioWorkletNode=f.Node;
  try{
    const statuses=[];
    const mic=new MicrophoneSession({mediaDevices:f.media,AudioContextClass:f.Context,fetcher:async()=>{throw Error("no network")},onStatus:x=>statuses.push(x)});
    assert.equal(f.events.length,0);
    assert.equal(mic.state,"idle");
    assert.equal(await mic.start(),true);
    assert.equal(mic.state,"active");
    assert.ok(f.events.includes("permission"));
    await mic.stop();
    assert.equal(f.track.stopped,1);
    assert.equal(mic.state,"idle");
    assert.ok(f.events.includes("closed"));
    assert.ok(statuses.at(-1).includes("stopped"));
  }finally{globalThis.AudioWorkletNode=previous;}
});
test("inference callback is delivered only while active",async()=>{
  const f=fixture();
  const previous=globalThis.AudioWorkletNode;globalThis.AudioWorkletNode=f.Node;
  try{
    let callbackCount=0;
    const mic=new MicrophoneSession({
      mediaDevices:f.media,AudioContextClass:f.Context,
      fetcher:async()=>({ok:true,json:async()=>({mode:"local_model",detections:[{event:"doorbell",score:.91}]})}),
      onDetections:events=>{callbackCount+=events.length}
    });
    await mic.start();
    await mic.handleWindow(new Float32Array(96000),48000);
    assert.equal(callbackCount,1);
    assert.equal(mic.windows,1);
    await mic.stop();
    await mic.handleWindow(new Float32Array(96000),48000);
    assert.equal(callbackCount,1);
  }finally{globalThis.AudioWorkletNode=previous;}
});
test("stop while microphone permission is pending discards late stream",async()=>{
  const f=fixture();
  let resolve;
  f.media.getUserMedia=()=>new Promise(r=>{resolve=r;});
  const mic=new MicrophoneSession({mediaDevices:f.media,AudioContextClass:f.Context,fetcher:()=>{}});
  const pending=mic.start();
  await mic.stop();
  resolve(f.stream);
  assert.equal(await pending,false);
  assert.equal(f.track.stopped,1);
  assert.equal(mic.state,"idle");
});
test("missing mic APIs do not request permission",async()=>{
  const mic=new MicrophoneSession({mediaDevices:null,AudioContextClass:null,fetcher:()=>{}});
  await assert.rejects(mic.start(),/unavailable/);
  assert.equal(mic.state,"idle");
});
test("stop aborts in-flight inference and never emits late detections",async()=>{
  const f=fixture();const previous=globalThis.AudioWorkletNode;globalThis.AudioWorkletNode=f.Node;
  try{
    let release;
    const pending=new Promise(resolve=>{release=resolve});
    let delivered=0,signal;
    const mic=new MicrophoneSession({mediaDevices:f.media,AudioContextClass:f.Context,
      fetcher:async(_url,opts)=>{signal=opts.signal;await pending;return {ok:true,json:async()=>({mode:"local_model",detections:[{event:"doorbell",score:.9}]})};},
      onDetections:()=>delivered++});
    await mic.start();
    const work=mic.handleWindow(new Float32Array(96000),48000);
    await mic.stop();
    assert.equal(signal.aborted,true);
    release();
    await work;
    assert.equal(delivered,0);
  }finally{globalThis.AudioWorkletNode=previous;}
});
