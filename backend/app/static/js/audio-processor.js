class AudioCaptureProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.buffer = new Int16Array(8000); // 500ms at 16000Hz
    this.bufferIndex = 0;
  }

  process(inputs, outputs, parameters) {
    const input = inputs[0];
    if (input.length > 0) {
      const channelData = input[0]; // Mono
      
      // Simple downsampling/conversion to 16-bit PCM assuming sampleRate is 16kHz
      // If the browser audio context is e.g. 48kHz, this naive approach just 
      // takes every 3rd sample, but typically we initialize AudioContext at 16000.
      for (let i = 0; i < channelData.length; i++) {
        // float32 to int16
        let s = Math.max(-1, Math.min(1, channelData[i]));
        this.buffer[this.bufferIndex++] = s < 0 ? s * 0x8000 : s * 0x7FFF;

        if (this.bufferIndex >= this.buffer.length) {
          // Send 500ms chunk
          this.port.postMessage(this.buffer.buffer, [this.buffer.buffer]);
          
          // Re-allocate buffer
          this.buffer = new Int16Array(8000);
          this.bufferIndex = 0;
        }
      }
    }
    return true; // Keep processor alive
  }
}

registerProcessor('audio-capture-processor', AudioCaptureProcessor);
