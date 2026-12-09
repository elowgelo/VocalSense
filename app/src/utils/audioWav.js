// Browser WebAudio WAV & Waveform Utilities for VocalSense AI

export async function decodeBlobToAudioBuffer(blob) {
  if (!blob) throw new Error('Audio blob tidak tersedia.');
  const AudioCtx = window.AudioContext || window.webkitAudioContext;
  if (!AudioCtx) throw new Error('Web Audio API tidak didukung pada peramban ini.');
  const ctx = new AudioCtx();
  try {
    const arrayBuffer = await blob.arrayBuffer();
    const audioBuffer = await ctx.decodeAudioData(arrayBuffer);
    return audioBuffer;
  } finally {
    try {
      await ctx.close();
    } catch {}
  }
}

export function extractWaveformPeaks(audioBuffer, barsCount = 64) {
  if (!audioBuffer || audioBuffer.length === 0) {
    return Array.from({ length: barsCount }, () => 0);
  }
  const channel = audioBuffer.getChannelData(0);
  const totalSamples = channel.length;
  const blockSize = Math.max(1, Math.floor(totalSamples / barsCount));
  const peaks = [];

  for (let i = 0; i < barsCount; i++) {
    const start = i * blockSize;
    const end = i === barsCount - 1 ? totalSamples : Math.min(totalSamples, start + blockSize);
    let maxAmp = 0;
    for (let j = start; j < end; j++) {
      const val = Math.abs(channel[j]);
      if (val > maxAmp) maxAmp = val;
    }
    peaks.push(Math.min(1, Number(maxAmp.toFixed(4))));
  }
  return peaks;
}

export function sliceAudioBufferToWavBlob(audioBuffer, startSec = 0, endSec = null) {
  if (!audioBuffer) throw new Error('AudioBuffer tidak tersedia.');
  const sr = audioBuffer.sampleRate || 44100;
  const totalDur = audioBuffer.duration || (audioBuffer.length / sr);
  const clampedStart = Math.max(0, Math.min(totalDur, Number(startSec) || 0));
  const clampedEnd = endSec != null
    ? Math.max(clampedStart, Math.min(totalDur, Number(endSec)))
    : totalDur;

  const startSample = Math.floor(clampedStart * sr);
  const endSample = Math.max(startSample + 1, Math.floor(clampedEnd * sr));
  const frameCount = endSample - startSample;
  const numChannels = Math.min(2, audioBuffer.numberOfChannels || 1);

  const bytesPerSample = 2; // 16-bit PCM
  const blockAlign = numChannels * bytesPerSample;
  const dataSize = frameCount * blockAlign;
  const buffer = new ArrayBuffer(44 + dataSize);
  const view = new DataView(buffer);

  const writeString = (offset, str) => {
    for (let i = 0; i < str.length; i++) {
      view.setUint8(offset + i, str.charCodeAt(i));
    }
  };

  writeString(0, 'RIFF');
  view.setUint32(4, 36 + dataSize, true);
  writeString(8, 'WAVE');
  writeString(12, 'fmt ');
  view.setUint32(16, 16, true); // PCM chunk size
  view.setUint16(20, 1, true); // PCM format
  view.setUint16(22, numChannels, true);
  view.setUint32(24, sr, true);
  view.setUint32(28, sr * blockAlign, true);
  view.setUint16(32, blockAlign, true);
  view.setUint16(34, 16, true); // bits per sample
  writeString(36, 'data');
  view.setUint32(40, dataSize, true);

  const channels = [];
  for (let ch = 0; ch < numChannels; ch++) {
    channels.push(audioBuffer.getChannelData(ch));
  }

  let offset = 44;
  for (let i = 0; i < frameCount; i++) {
    const sampleIdx = startSample + i;
    for (let ch = 0; ch < numChannels; ch++) {
      const sample = Math.max(-1, Math.min(1, channels[ch][sampleIdx] || 0));
      view.setInt16(offset, sample < 0 ? sample * 0x8000 : sample * 0x7fff, true);
      offset += 2;
    }
  }

  return new Blob([buffer], { type: 'audio/wav' });
}
