import test from "node:test";
import assert from "node:assert/strict";
import {HISTORY_FILTERS,filterHistory,describeHistoryFilter,describeAlertStatus} from "../history-filters.js";
const items=[
 {event:"fire_alarm",level:"critical",acknowledged:false},
 {event:"car_horn",level:"high",acknowledged:true},
 {event:"baby_cry",level:"medium",acknowledged:false},
 {event:"doorbell",level:"low",acknowledged:true}
];
test("filter list covers all priorities and unacknowledged",()=>assert.deepEqual(HISTORY_FILTERS,["all","unacknowledged","critical","high","medium","low"]));
test("all alerts leaves original data untouched",()=>{
 const list=filterHistory(items,"all");
 assert.deepEqual(list,items);
 assert.notEqual(list,items);
});
test("filter unacknowledged",()=>assert.deepEqual(filterHistory(items,"unacknowledged"),[items[0],items[2]]));
for(const level of ["critical","high","medium","low"]){
 test("filter "+level+" alerts",()=>assert.deepEqual(filterHistory(items,level),items.filter(x=>x.level===level)));
}
test("unknown filter rejected",()=>assert.throws(()=>filterHistory(items,"__proto__"),TypeError));
test("non-array history rejected",()=>assert.throws(()=>filterHistory(null),TypeError));
test("empty filter result readable",()=>assert.equal(describeHistoryFilter(4,0,"critical"),"0 of 4 critical priority events shown"));
test("unacknowledged summary readable",()=>assert.equal(describeHistoryFilter(4,2,"unacknowledged"),"2 of 4 unacknowledged events shown"));
test("invalid counts rejected",()=>assert.throws(()=>describeHistoryFilter(2,3,"all"),TypeError));
test("critical alerts take priority in summary",()=>assert.equal(describeAlertStatus(items),"1 unacknowledged critical alert"));
test("high alerts take priority when no critical",()=>assert.equal(describeAlertStatus([{level:"high",acknowledged:false}]),"1 unacknowledged high-priority alert"));
test("no unacknowledged alerts is explicit",()=>assert.equal(describeAlertStatus([{level:"low",acknowledged:true}]),"No unacknowledged alerts"));
test("unacknowledged normal events are counted",()=>assert.equal(describeAlertStatus([{level:"low",acknowledged:false},{level:"medium",acknowledged:false}]),"2 unacknowledged alerts"));
test("reject invalid status input",()=>assert.throws(()=>describeAlertStatus(null),TypeError));
