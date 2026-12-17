import test from "node:test";
import assert from "node:assert/strict";
import {EVENTS,SEVERITIES,MAX_HISTORY,createAlert,addAlert,acknowledge,countUnacknowledged,highestLevel,canEmit} from "../alerts.js";

const t0 = 1700000000000;
test("exactly seven supported simulator event types",()=>assert.equal(Object.keys(EVENTS).length,7));
for(const [event,metadata] of Object.entries(EVENTS)){
  test("valid alert: "+event,()=>{
    const result=createAlert(event,0.92,t0);
    assert.equal(result.event,event);
    assert.equal(result.score,92);
    assert.equal(result.level,metadata.level);
    assert.ok(result.title && result.detail);
    assert.ok(result.vibration.length>0);
    assert.equal(result.acknowledged,false);
  });
}
test("unsupported and prototype-injected event labels are rejected",()=>{
  for(const event of ["", "FIRE", "__proto__", "<script>alert(1)</script>", null]){
    assert.throws(()=>createAlert(event,0.9,t0), TypeError);
  }
});
test("invalid scores are always rejected",()=>{
  for(const score of [NaN,Infinity,-Infinity,-.1,1.1,true,null,"0.9"]){
    assert.throws(()=>createAlert("doorbell",score,t0), TypeError);
  }
});
test("confidence below threshold is ignored, threshold allowed",()=>{
  assert.equal(createAlert("doorbell",0.64,t0),null);
  assert.ok(createAlert("doorbell",0.65,t0));
});
test("alerts are safe plain serializable records",()=>{
  const result=createAlert("fire_alarm",0.92,t0);
  assert.ok(JSON.parse(JSON.stringify(result)).title.startsWith("Possible"));
  assert.equal(result.safetyNotice,undefined);
  assert.equal(result.audio,undefined);
});
test("low-priority duplicate within eight seconds is suppressed",()=>{
  let history=addAlert([],createAlert("doorbell",0.9,t0),t0);
  assert.equal(addAlert(history,createAlert("doorbell",0.9,t0+2000),t0+2000),history);
  history=addAlert(history,createAlert("doorbell",0.9,t0+8500),t0+8500);
  assert.equal(history.length,2);
});
test("medium-priority duplicate is suppressed",()=>{
  const history=addAlert([],createAlert("baby_cry",0.9,t0),t0);
  assert.equal(addAlert(history,createAlert("baby_cry",0.9,t0+500),t0+500),history);
});
test("distinct low-priority event does not share cooldown",()=>{
  const history=addAlert([],createAlert("doorbell",0.9,t0),t0);
  assert.equal(addAlert(history,createAlert("knock",0.9,t0+10),t0+10).length,2);
});
for(const event of ["fire_alarm","smoke_alarm","car_horn","emergency_siren"]){
  test("high/critical events always repeat: "+event,()=>{
    const history=addAlert([],createAlert(event,0.9,t0),t0);
    assert.equal(addAlert(history,createAlert(event,0.9,t0+1),t0+1).length,2);
  });
}
test("stale observations and excessive future times do not emit",()=>{
  assert.equal(canEmit(createAlert("doorbell",0.9,t0-30001),[],t0),false);
  assert.equal(canEmit(createAlert("doorbell",0.9,t0+1001),[],t0),false);
  assert.equal(canEmit(createAlert("doorbell",0.9,t0-29999),[],t0),true);
});
test("acknowledge updates one matching record, not others",()=>{
  const h1=addAlert([],createAlert("doorbell",0.9,t0),t0);
  const h2=addAlert(h1,createAlert("fire_alarm",0.9,t0+10),t0+10);
  const updated=acknowledge(h2,h1[0].id);
  assert.equal(updated.find(a=>a.id===h1[0].id).acknowledged,true);
  assert.equal(updated.find(a=>a.event==="fire_alarm").acknowledged,false);
  assert.equal(countUnacknowledged(updated),1);
  assert.equal(highestLevel(updated),"critical");
});
test("empty history has no highest unacknowledged severity",()=>assert.equal(highestLevel([]),null));
test("severity order is critical then high then medium then low",()=>assert.deepEqual(SEVERITIES,["critical","high","medium","low"]));
test("history retention never exceeds bounded limit",()=>{
  let history=[];
  for(let i=0;i<MAX_HISTORY+10;i++){
    history=addAlert(history,createAlert("fire_alarm",0.9,t0+i*1000),t0+i*1000);
  }
  assert.equal(history.length,MAX_HISTORY);
});
test("invalid timestamps rejected",()=>{
  for(const timestamp of [NaN,Infinity,-Infinity]){
    assert.throws(()=>createAlert("doorbell",0.9,timestamp));
  }
});
