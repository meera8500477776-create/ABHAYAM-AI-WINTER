import test from "node:test";
import assert from "node:assert/strict";
import {authRequest,sessionStatus,signIn,signOut} from "../auth-ui.js";

test("login posts password only over same-origin request",async()=>{
  let seen;
  const request=async(url,options)=>{seen={url,options};return {ok:true,json:async()=>({authenticated:true})};};
  const outcome=await signIn("ExamplePassword!2026",request);
  assert.equal(outcome.authenticated,true);
  assert.equal(seen.url,"/api/v1/auth/login");
  assert.equal(seen.options.method,"POST");
  assert.equal(seen.options.credentials,"same-origin");
  assert.deepEqual(JSON.parse(seen.options.body),{password:"ExamplePassword!2026"});
});
test("status uses GET without sending password",async()=>{
  let details;
  const result=await sessionStatus(async(url,opts)=>{details={url,opts};return {ok:true,json:async()=>({authenticated:false})};});
  assert.equal(result.authenticated,false);
  assert.equal(details.opts.method,"GET");
  assert.equal(details.opts.body,undefined);
});
test("logout invokes POST without password body",async()=>{
  let details;
  await signOut(async(url,opts)=>{details={url,opts};return {ok:true,json:async()=>({authenticated:false})};});
  assert.equal(details.url,"/api/v1/auth/logout");
  assert.equal(details.opts.method,"POST");
  assert.equal(details.opts.body,undefined);
});
test("bad password never leaks in error string",async()=>{
  await assert.rejects(signIn("highly-sensitive",async()=>({ok:false,status:401})),
    error=>!error.message.includes("highly-sensitive"));
});
test("login service transport errors are user friendly",async()=>{
  await assert.rejects(signIn("secret",async()=>{throw new Error("Failed to fetch");}),
    error=>!error.message.includes("fetch"));
});
test("untrusted response doesn't report successful sign-in",async()=>{
  await assert.rejects(authRequest("/api/v1/auth/login",{password:"secret",request:async()=>({ok:true,json:async()=>{throw Error("private")}})}),
    error=>!error.message.includes("private"));
});
