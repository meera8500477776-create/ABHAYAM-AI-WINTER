import {describe,it,expect} from "vitest";
import {fallbackCapabilities,isStatus} from "./capabilities";

describe("contract safety",()=>{
 it("keeps five priority capabilities visible",()=>{
   expect(fallbackCapabilities.map(c=>c.id)).toEqual(["F01","F02","F03","F04","F05"]);
 });
 it("accepts a truthful disconnected backend response",()=>{
   expect(isStatus({application:"ABHAYAM AI",phase:"architecture_realign",ai_connected:false,cloud_connected:false,capabilities:fallbackCapabilities})).toBe(true);
 });
 it("rejects an unsupported claim of active cloud or AI",()=>{
   expect(isStatus({application:"ABHAYAM AI",phase:"architecture_realign",ai_connected:true,cloud_connected:true,capabilities:fallbackCapabilities})).toBe(false);
 });
});
