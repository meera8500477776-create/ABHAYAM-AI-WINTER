// AudioWorklet runs locally, capturing two-second windows without storing them.
// Script is fetched from the same-origin localhost server.
class AbhayamWindowProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.windowLength = Math.floor(sampleRate * 2);
    this.samples = new Float32Array(this.windowLength);
    this.offset = 0;
    this.active = true;
    this.port.onmessage = event => {
      if (event.data === "stop") {
        this.active = false;
        this.samples.fill(0);
        this.offset = 0;
      }
    };
  }
  process(inputs, outputs) {
    // Never route captured microphone sound to speakers.
    for (const output of outputs) for (const channel of output) channel.fill(0);
    if (!this.active) return false;
    const channel = inputs[0]?.[0];
    if (!channel) return true;
    for (let i = 0; i < channel.length; i++) {
      this.samples[this.offset++] = channel[i];
      if (this.offset === this.windowLength) {
        this.port.postMessage({
          type: "window", sampleRate, samples: this.samples
        }, [this.samples.buffer]);
        this.samples = new Float32Array(this.windowLength);
        this.offset = 0;
      }
    }
    return true;
  }
}
registerProcessor("abhayam-window", AbhayamWindowProcessor);
