/**
 * AudioWorklet processor for capturing PCM audio chunks.
 * Receives Float32 audio from the main thread, converts to PCM16,
 * and sends chunks back via MessagePort.
 */
class PCMProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this._buffer = new Float32Array(0);
    this._chunkSize = 4096; // Send every 4096 samples (~256ms at 16kHz)
    this._isRunning = false;

    this.port.onmessage = (e) => {
      if (e.data.type === "start") {
        this._buffer = new Float32Array(0);
        this._isRunning = true;
      } else if (e.data.type === "stop") {
        this._isRunning = false;
        // Flush remaining buffer
        if (this._buffer.length > 0) {
          this._sendChunk(this._buffer);
          this._buffer = new Float32Array(0);
        }
      } else if (e.data.type === "chunkSize") {
        this._chunkSize = e.data.size;
      }
    };
  }

  _floatToPCM16(float32Array) {
    const int16 = new Int16Array(float32Array.length);
    for (let i = 0; i < float32Array.length; i++) {
      const s = Math.max(-1, Math.min(1, float32Array[i]));
      int16[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
    }
    return int16;
  }

  _sendChunk(float32Chunk) {
    const pcm16 = this._floatToPCM16(float32Chunk);
    // Transfer the underlying ArrayBuffer for zero-copy
    this.port.postMessage(
      { type: "chunk", pcm16: pcm16.buffer, samples: float32Chunk.length },
      [pcm16.buffer],
    );
  }

  process(inputs) {
    if (!this._isRunning) return true;

    const input = inputs[0];
    if (!input || !input[0]) return true;

    const channelData = input[0]; // mono
    if (channelData.length === 0) return true;

    // Append to buffer
    const newBuffer = new Float32Array(this._buffer.length + channelData.length);
    newBuffer.set(this._buffer, 0);
    newBuffer.set(channelData, this._buffer.length);
    this._buffer = newBuffer;

    // Send when buffer is large enough
    while (this._buffer.length >= this._chunkSize) {
      const chunk = this._buffer.slice(0, this._chunkSize);
      this._buffer = this._buffer.slice(this._chunkSize);
      this._sendChunk(chunk);
    }

    return true;
  }
}

registerProcessor("pcm-processor", PCMProcessor);
