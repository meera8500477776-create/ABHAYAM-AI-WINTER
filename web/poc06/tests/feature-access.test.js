import test from "node:test";
import assert from "node:assert/strict";
import {canUseAudio,audioAccessMessage,MODES} from "../feature-access.js";
test("all demo/storage modes prohibit audio, even signed in",()=>{
 for(const mode of ["simulation","database","unavailable"]){
  assert.equal(canUseAudio(mode,false),false);
  assert.equal(canUseAudio(mode,true),false);
 }
});
test("only authenticated local-model mode permits explicitly started audio",()=>{
 assert.equal(canUseAudio("local_model",false),false);
 assert.equal(canUseAudio("local_model",true),true);
 assert.equal(canUseAudio("local_model",1),false);
});
test("unknown and inherited object modes fail closed",()=>{
 for(const mode of ["__proto__",null,"fake-model","cloud"]){
  assert.equal(canUseAudio(mode,true),false);
 }
});
test("mode messages require explicit sign-in",()=>{
 assert.match(audioAccessMessage("local_model",false),/Sign in/);
 assert.match(audioAccessMessage("local_model",true),/explicit action/);
 assert.match(audioAccessMessage("simulation",true),/separate local AI server/);
});
