import {useEffect,useState} from "react";
import {fallbackCapabilities,isStatus,type Capability} from "./capabilities";

export default function App(){
  const [capabilities,setCapabilities]=useState<Capability[]>(fallbackCapabilities);
  const [connection,setConnection]=useState("Checking local API…");
  useEffect(()=>{
    const controller=new AbortController();
    fetch("/api/v1/status",{signal:controller.signal,credentials:"same-origin",cache:"no-store"})
      .then(async response=>{
        if(!response.ok)throw new Error("API unavailable");
        const payload:unknown=await response.json();
        if(!isStatus(payload))throw new Error("Unexpected API response");
        setCapabilities(payload.capabilities);
        setConnection("Local API connected · Cloud and AI not yet configured");
      })
      .catch(()=>{if(!controller.signal.aborted)setConnection("Offline preview · API not connected");});
    return()=>controller.abort();
  },[]);
  return <div className="min-h-screen bg-[#f4f8ff] text-[#142544]">
    <a href="#main" className="skip-link">Skip to main content</a>
    <header className="bg-[#101d38] text-white p-6 md:p-10">
      <div className="max-w-6xl mx-auto">
        <p className="uppercase tracking-[.2em] text-[#a9ddff] text-xs font-bold">AWS Winter Hackathon 2026</p>
        <h1 className="text-4xl md:text-6xl font-black mt-3">ABHAYAM <span className="text-[#91d9ff]">AI</span></h1>
        <p className="text-lg mt-3 max-w-3xl">Beyond Sound · An accessibility-first experience for winter celebrations.</p>
        <p className="mt-5 text-sm rounded-lg bg-[#243353] p-3 inline-block" role="status">{connection}</p>
      </div>
    </header>
    <main id="main" className="max-w-6xl mx-auto px-5 py-10" tabIndex={-1}>
      <h2 className="text-2xl md:text-3xl font-bold">Priority capabilities</h2>
      <p className="mt-2 mb-6 max-w-3xl">This is the new React + TypeScript foundation. The prototype features below are not yet connected to live AWS services or certified emergency detection.</p>
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
        {capabilities.map(item=><article key={item.id} className="rounded-2xl bg-white border-2 border-[#d5e5f3] p-6 shadow-sm">
          <p className="text-sm font-black text-[#315c8e]">{item.id}</p>
          <h3 className="text-xl font-bold mt-2">{item.label}</h3>
          <p className="mt-3 font-semibold">Status: {item.state==="prototype"?"Local prototype":item.state==="planned"?"Planned":"Not verified"}</p>
        </article>)}
      </div>
      <section className="mt-10 border-l-4 border-[#5773d4] bg-white p-6 rounded-lg" aria-label="Important limitation">
        <h2 className="text-xl font-bold">Designed for accessibility, not an emergency alarm</h2>
        <p className="mt-2">Real-time detection, multilingual captions, AWS processing, and physical vibration need further development and real-device testing.</p>
      </section>
    </main>
  </div>;
}
