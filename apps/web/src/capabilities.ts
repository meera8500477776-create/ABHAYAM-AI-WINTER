export type Capability={id:string;label:string;state:"planned"|"prototype"|"unverified"};
export type Status={
 application:string;phase:string;ai_connected:boolean;cloud_connected:boolean;
 capabilities:Capability[];
};

export const fallbackCapabilities:Capability[]=[
 {id:"F01",label:"Live captions",state:"planned"},
 {id:"F02",label:"Sound intelligence",state:"prototype"},
 {id:"F03",label:"Visual sound radar",state:"planned"},
 {id:"F04",label:"Agentic Bedrock brain",state:"planned"},
 {id:"F05",label:"Visual and haptic alerts",state:"prototype"},
];

export function isStatus(value:unknown):value is Status {
 if(!value||typeof value!=="object")return false;
 const obj=value as Record<string,unknown>;
 return typeof obj.application==="string" && typeof obj.phase==="string" &&
  obj.ai_connected===false && obj.cloud_connected===false &&
  Array.isArray(obj.capabilities) && obj.capabilities.length<=12 &&
  obj.capabilities.every((c:unknown)=>{
    if(!c||typeof c!=="object")return false;
    const item=c as Record<string,unknown>;
    return typeof item.id==="string" && /^F\d\d$/.test(item.id) &&
      typeof item.label==="string" && ["planned","prototype","unverified"].includes(String(item.state));
  });
}
