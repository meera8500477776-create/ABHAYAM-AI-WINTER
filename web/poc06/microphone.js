import {classifyFile} from "./live.js";

export const TARGET_SAMPLE_RATE = 16000;
export const WINDOW_SECONDS = 2;
export const MAX_NATIVE_SAMPLE_RATE = 192000;

/** Convert exactly two seconds of browser PCM into supported 16k WAV. */
export function resampleMono(samples, inputRate, outputRate=TARGET_SAMPLE_RATE) {
  if (!(samples instanceof Float32Array) || samples.length === 0) throw new TypeError("Invalid microphone samples");
  if (!Number.isInteger(inputRate) || inputRate < 8000 || inputRate > MAX_NATIVE_SAMPLE_RATE) throw new TypeError("Invalid microphone sample rate");
  if (outputRate !== TARGET_SAMPLE_RATE) throw new TypeError("Unsupported target sample rate");
  if (samples.length > inputRate * 3) throw new TypeError("Microphone window too long");
  const length = Math.round(samples.length * outputRate / inputRate);
  if (!length || length > outputRate*3) throw new TypeError("Invalid resampled length");
  const result = new Float32Array(length);
  const ratio = inputRate / outputRate;
  for (let i=0; i<length; i++) {
    const position = Math.min(samples.length-1,i*ratio);
    const left = Math.floor(position), right=Math.min(left+1,samples.length-1);
    const a=samples[left], b=samples[right];
    if (!Number.isFinite(a) || !Number.isFinite(b)) throw new TypeError("Invalid microphone sample");
    result[i] = a+(b-a)*(position-left);
  }
  return result;
}
export function encodeWav(samples, sampleRate=TARGET_SAMPLE_RATE) {
  if (!(samples instanceof Float32Array) || !samples.length || samples.length>TARGET_SAMPLE_RATE*10 || sampleRate!==TARGET_SAMPLE_RATE) throw new TypeError("Invalid PCM input");
  const bytes = new ArrayBuffer(44+samples.length*2);
  const view = new DataView(bytes);
  const str=(index,value)=>{for(let i=0;i<value.length;i++)view.setUint8(index+i,value.charCodeAt(i));};
  str(0,"RIFF"); view.setUint32(4,bytes.byteLength-8,true);str(8,"WAVE");
  str(12,"fmt ");view.setUint32(16,16,true);view.setUint16(20,1,true);
  view.setUint16(22,1,true);view.setUint32(24,sampleRate,true);
  view.setUint32(28,sampleRate*2,true);view.setUint16(32,2,true);view.setUint16(34,16,true);
  str(36,"data");view.setUint32(40,samples.length*2,true);
  for(let i=0;i<samples.length;i++) {
    if (!Number.isFinite(samples[i])) throw new TypeError("Nonfinite PCM sample");
    const x=Math.max(-1,Math.min(1,samples[i]));
    view.setInt16(44+i*2,Math.round(x<0?x*32768:x*32767),true);
  }
  return bytes;
}
export function makeWavFile(samples,rate) {
  const converted=resampleMono(samples,rate);
  const wav=encodeWav(converted);
  return {name:"microphone-window.wav",size:wav.byteLength,arrayBuffer:async()=>wav};
}

/** Explicit-start, always-stoppable mic session; one inference at a time. */
export class MicrophoneSession {
  constructor({mediaDevices,AudioContextClass,fetcher,onDetections=()=>{},onStatus=()=>{}}) {
    this.mediaDevices=mediaDevices;
    this.AudioContextClass=AudioContextClass;
    this.fetcher=fetcher;
    this.onDetections=onDetections;
    this.onStatus=onStatus;
    this.state="idle";
    this.generation=0;
    this.busy=false;
    this.pending=null;
    this.stream=null;
    this.context=null;
    this.source=null;
    this.node=null;
    this.mute=null;
    this.abort=null;
    this.windows=0;
  }
  async start() {
    if(this.state!=="idle") return false;
    if(!this.mediaDevices?.getUserMedia || !this.AudioContextClass) throw new Error("Microphone unavailable");
    const generation=++this.generation;
    this.state="starting";
    this.onStatus("Requesting microphone permission…");
    let stream=null,context=null,source=null,node=null,mute=null;
    try {
      stream=await this.mediaDevices.getUserMedia({
        audio:{channelCount:1, echoCancellation:false, noiseSuppression:false, autoGainControl:false},
        video:false
      });
      if(generation!==this.generation) {stream.getTracks().forEach(track=>track.stop());return false;}
      this.stream=stream;
      context=new this.AudioContextClass();
      this.context=context;
      if(!context.audioWorklet?.addModule) throw new Error("AudioWorklet unsupported");
      await context.audioWorklet.addModule("./mic-worklet.js");
      if(generation!==this.generation) return false;
      source=context.createMediaStreamSource(stream);
      node=new AudioWorkletNode(context,"abhayam-window");
      mute=context.createGain();mute.gain.value=0;
      source.connect(node);node.connect(mute);mute.connect(context.destination);
      this.source=source;this.node=node;this.mute=mute;
      node.port.onmessage=(event)=>{
        if(generation!==this.generation || this.state!=="active" || event.data?.type!=="window")return;
        void this.handleWindow(event.data.samples,event.data.sampleRate,generation);
      };
      for(const track of stream.getAudioTracks()) track.addEventListener?.("ended",()=>{if(generation===this.generation)this.stop();},{once:true});
      await context.resume();
      if(generation!==this.generation)return false;
      this.state="active";
      this.onStatus("Microphone active. Two-second windows analyzed locally. Stop at any time.");
      return true;
    } catch {
      if(generation===this.generation)await this.stop();
      throw new Error("Microphone could not start. Check device permissions and local model.");
    }
  }
  async handleWindow(samples,rate,generation=this.generation){
    if(this.state!=="active" || generation!==this.generation || this.busy)return;
    this.busy=true;
    const abort=new AbortController();
    this.abort=abort;
    try{
      const file=makeWavFile(samples,rate);
      const detections=await classifyFile(file,(url,opts)=>this.fetcher(url,{...opts,signal:abort.signal}));
      if(this.state==="active" && generation===this.generation){
        this.windows++;
        this.onDetections(detections);
        this.onStatus("Monitoring locally · "+this.windows+" windows processed");
      }
    }catch{
      if(this.state==="active" && generation===this.generation)this.onStatus("Local detector is temporarily unavailable. Check local connection; monitoring can be stopped at any time.");
    }finally{
      if(this.abort===abort)this.abort=null;
      this.busy=false;
    }
  }
  async stop(){
    ++this.generation;
    this.state="idle";
    this.abort?.abort();
    this.abort=null;
    this.node?.port?.postMessage("stop");
    this.node?.disconnect?.();
    this.source?.disconnect?.();
    this.mute?.disconnect?.();
    for(const track of this.stream?.getTracks?.()??[])track.stop();
    this.stream=null;
    const context=this.context;
    this.context=null;this.node=null;this.source=null;this.mute=null;
    if(context){try{await context.close();}catch{/* Release best-effort */}}
    this.onStatus("Microphone stopped. No recording retained by the dashboard.");
  }
}
