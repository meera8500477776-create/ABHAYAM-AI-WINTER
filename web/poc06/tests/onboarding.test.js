import test from "node:test";
import assert from "node:assert/strict";
import {MODES,describeMode,navDestination,initOnboarding} from "../onboarding.js";

test("exactly three real modes plus unavailable state",()=>{
 assert.deepEqual(Object.keys(MODES),["simulation","database","local_model","unavailable"]);
});
test("simulation never claims real audio or storage",()=>{
 const mode=describeMode("simulation");
 assert.equal(mode.supportsMicrophone,false);
 assert.equal(mode.supportsStorage,false);
 assert.match(mode.description,/No microphone/);
});
test("local database does not pretend to classify sounds",()=>{
 const mode=describeMode("database");
 assert.equal(mode.supportsStorage,true);
 assert.equal(mode.supportsMicrophone,false);
});
test("model mode requires explicit mic permission and storage consent",()=>{
 const mode=describeMode("local_model");
 assert.match(mode.description,/permission/);
 assert.match(mode.description,/separate consent/);
});
test("unknown mode fails closed",()=>assert.deepEqual(describeMode("__proto__"),MODES.unavailable));
test("empty and invalid navigation hashes go to dashboard",()=>{
 for(const hash of ["","#bad","javascript:evil","#../../internal",null])assert.equal(navDestination(hash),"#dashboard");
});
test("known navigation destinations are preserved",()=>{
 for(const hash of ["#dashboard","#simulator","#history","#settings","#getting-started","#local-account"]){
  assert.equal(navDestination(hash),hash);
 }
});
test("mode event updates visible user guidance without storing anything",()=>{
 const els={"experience-mode":{textContent:""},"experience-description":{textContent:""}};
 const listeners={};
 const root={
   getElementById:id=>els[id],
   querySelectorAll:()=>[],
 };
 const win={location:{hash:""},addEventListener:(name,fn)=>{listeners[name]=fn;}};
 initOnboarding(root,win);
 assert.equal(els["experience-mode"].textContent,"Mode not confirmed");
 listeners["abhayam:mode"]({detail:{mode:"simulation"}});
 assert.equal(els["experience-mode"].textContent,"Simulation only");
});
test("only active navigation has aria-current",()=>{
 const listeners={},attributes=[];
 const links=["#dashboard","#history"].map(hash=>{
  const attrs=new Map();
  return {getAttribute:()=>hash,setAttribute:(k,v)=>attrs.set(k,v),removeAttribute:k=>attrs.delete(k),
   classList:{toggle:()=>{}},addEventListener:()=>{},attrs};
 });
 const root={getElementById:()=>null,querySelectorAll:()=>links};
 const win={location:{hash:"#history"},addEventListener:(name,fn)=>{listeners[name]=fn;}};
 const result=initOnboarding(root,win);
 assert.equal(links[0].attrs.has("aria-current"),false);
 assert.equal(links[1].attrs.get("aria-current"),"location");
 win.location.hash="#dashboard";
 listeners.hashchange();
 assert.equal(links[0].attrs.get("aria-current"),"location");
 assert.equal(links[1].attrs.has("aria-current"),false);
});
