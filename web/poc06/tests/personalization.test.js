import test from "node:test";
import assert from "node:assert/strict";
import {EVENTS} from "../alerts.js";
import {DEFAULT_PROFILE,normalizeProfile,VIBRATION_STYLES,VISUAL_STYLES,vibrationPattern,previewEvent,describePresentation} from "../personalization.js";

test("safe defaults never implicitly turn on vibration or cloud requests",()=>{
 assert.deepEqual(normalizeProfile(null),DEFAULT_PROFILE);
 assert.deepEqual(normalizeProfile({vibrationStyle:"unknown",visualStyle:"other"}),DEFAULT_PROFILE);
});
test("all three vibration styles are available",()=>assert.deepEqual(VIBRATION_STYLES,["gentle","standard","strong"]));
test("standard patterns match POC-06 alert engine",()=>{
 for(const event of Object.keys(EVENTS)) assert.deepEqual(vibrationPattern(event,"standard"),EVENTS[event].vibration);
});
for(const event of Object.keys(EVENTS)){
 test(event+" has bounded, varying vibration styles",()=>{
  const soft=vibrationPattern(event,"gentle");
  const strong=vibrationPattern(event,"strong");
  assert.equal(soft.length,strong.length);
  assert.ok(soft.every(x=>Number.isInteger(x)&&x>=40&&x<=700));
  assert.ok(strong.every(x=>Number.isInteger(x)&&x>=40&&x<=700));
  assert.ok(strong.reduce((a,b)=>a+b,0)<=2500);
  assert.ok(soft.reduce((a,b)=>a+b,0)<=2500);
  assert.ok(strong.reduce((a,b)=>a+b,0)>=soft.reduce((a,b)=>a+b,0));
 });
}
test("unsupported events and vibration profiles are refused",()=>{
 assert.throws(()=>vibrationPattern("__proto__"),TypeError);
 assert.throws(()=>vibrationPattern("doorbell","dangerous"),TypeError);
});
test("preview offers one safe example per severity",()=>{
 assert.equal(previewEvent("critical"),"fire_alarm");
 assert.equal(previewEvent("high"),"car_horn");
 assert.equal(previewEvent("medium"),"baby_cry");
 assert.equal(previewEvent("low"),"doorbell");
 assert.throws(()=>previewEvent("unknown"),TypeError);
});
test("severity text remains visible in every visual style",()=>{
 for(const style of VISUAL_STYLES){
  for(const [event,data] of Object.entries(EVENTS)){
   const info=describePresentation({event,source:"simulation",acknowledged:false},style);
   assert.equal(info.label,data.level.toUpperCase()+" PRIORITY");
   assert.equal(info.title,data.title);
   assert.equal(info.acknowledgement,"Needs acknowledgement");
   assert.match(info.source,/Simulated event/);
  }
 }
});
test("model results explicitly report uncalibrated status",()=>{
 const result=describePresentation({event:"doorbell",source:"local_model",acknowledged:true},"bold");
 assert.match(result.source,/uncalibrated/);
 assert.equal(result.acknowledgement,"Acknowledged");
 assert.equal(result.emphasis,"extra-emphasis");
});
test("bad visual profile never bypasses allowlist",()=>{
 assert.throws(()=>describePresentation({event:"doorbell"},"__proto__"),TypeError);
 assert.throws(()=>describePresentation({event:"unknown"}),TypeError);
});
