import { NOTE_NAMES } from './pitch';

const NOTE_OFFSET = {
  C: 0, 'C#': 1, Db: 1, D: 2, 'D#': 3, Eb: 3, E: 4,
  F: 5, 'F#': 6, Gb: 6, G: 7, 'G#': 8, Ab: 8, A: 9,
  'A#': 10, Bb: 10, B: 11,
};

export function noteNameToMidi(noteStr, fallback = 60) {
  if (!noteStr || typeof noteStr !== 'string') return fallback;
  const m = noteStr.trim().match(/^([A-Ga-g][#b]?)(-?\d)$/);
  if (!m) return fallback;
  const pitch = m[1].charAt(0).toUpperCase() + m[1].slice(1);
  const oct = parseInt(m[2], 10);
  const off = NOTE_OFFSET[pitch];
  if (off === undefined || Number.isNaN(oct)) return fallback;
  return (oct + 1) * 12 + off;
}

export function midiToNoteLabel(midi) {
  const rounded = Math.round(midi);
  const octave = Math.floor(rounded / 12) - 1;
  const name = NOTE_NAMES[((rounded % 12) + 12) % 12];
  return `${name}${octave}`;
}

/**
 * Determine a comfortable base MIDI note (root of scale) from the user's vocal profile.
 * Keeps exercises safely inside the singer's lower-middle tessitura (never straining).
 */
export function resolveComfortableRootMidi(profile) {
  const low = noteNameToMidi(profile?.lowest_note, 55); // default G3
  const high = noteNameToMidi(profile?.highest_note, 72); // default C5
  if (high - low < 5) return 60; // C4 safe default
  // Pick a root ~25-35% up from lowest note, clamped between C3 (48) and F4 (65)
  const root = Math.round(low + (high - low) * 0.28);
  return Math.max(48, Math.min(65, root));
}

/**
 * Build an interactive visual drill blueprint from any AI Curriculum task.
 */
export function buildDrillBlueprint(task, profile = null, transposeSemitones = 0) {
  const text = `${task?.focus || ''} ${task?.exercise || ''}`.toLowerCase();
  const baseRoot = resolveComfortableRootMidi(profile) + transposeSemitones;

  let type = 'scale_precision';
  let typeLabel = 'Presisi Tangga Nada';
  let resonanceZone = 'mask';
  let vowelGuide = 'Ma - Me - Mi';
  let defaultBpm = 76;
  let breathCycle = { inhale: 4, hold: 2, exhale: 6, rest: 2 };
  let pattern = [
    { semi: 0, solfege: 'Do', beats: 2, vowel: 'Ma' },
    { semi: 2, solfege: 'Re', beats: 2, vowel: 'Me' },
    { semi: 4, solfege: 'Mi', beats: 2, vowel: 'Mi' },
    { semi: 5, solfege: 'Fa', beats: 2, vowel: 'Mo' },
    { semi: 7, solfege: 'Sol', beats: 3, vowel: 'Mu' },
    { semi: 5, solfege: 'Fa', beats: 2, vowel: 'Mo' },
    { semi: 4, solfege: 'Mi', beats: 2, vowel: 'Mi' },
    { semi: 2, solfege: 'Re', beats: 2, vowel: 'Me' },
    { semi: 0, solfege: 'Do', beats: 3, vowel: 'Ma' },
  ];
  let tips = [
    { label: 'Postur & Rahang', text: 'Bahu rileks, rahang bawah jatuh alami tanpa menegangkan leher.' },
    { label: 'Fokus Intonasi', text: 'Jaga garis pitch suara Anda tetap berada di dalam blok hijau (±20 sen).' },
    { label: 'Aliran Napas', text: 'Gunakan dorongan diafragma konstan dari nada pertama hingga terakhir.' },
  ];

  if (text.includes('sovt') || text.includes('straw') || text.includes('lip trill') || text.includes('subglotal') || text.includes('napas') || text.includes('glottal')) {
    type = 'breathing_sovt';
    typeLabel = 'SOVT & Kontrol Napas';
    resonanceZone = 'chest';
    vowelGuide = 'Brrr / Hmmm';
    defaultBpm = 68;
    breathCycle = { inhale: 4, hold: 2, exhale: 8, rest: 2 };
    pattern = [
      { semi: 0, solfege: 'Do', beats: 3, vowel: 'Brrr' },
      { semi: 2, solfege: 'Re', beats: 2, vowel: 'Brrr' },
      { semi: 4, solfege: 'Mi', beats: 2, vowel: 'Brrr' },
      { semi: 7, solfege: 'Sol', beats: 4, vowel: 'Brrr' },
      { semi: 4, solfege: 'Mi', beats: 2, vowel: 'Brrr' },
      { semi: 2, solfege: 'Re', beats: 2, vowel: 'Brrr' },
      { semi: 0, solfege: 'Do', beats: 4, vowel: 'Hmm' },
    ];
    tips = [
      { label: 'Teknik SOVT / Lip Trill', text: 'Getarkan bibir dengan lembut atau tiup sedotan sambil mengeluarkan suara stabil.' },
      { label: 'Tekanan Diafragma', text: 'Ikuti lingkaran napas: tarik lewat hidung 4 detik, tahan 2 detik, fonasikan 8 detik.' },
      { label: 'Laring Netral', text: 'Pastikan jakun/laring tidak naik saat meluncur ke nada Sol.' },
    ];
  } else if (text.includes('arpeggio') || text.includes('pentaton') || text.includes('oktaf') || text.includes('kelincahan') || text.includes('glide')) {
    type = 'arpeggio_agility';
    typeLabel = 'Arpeggio & Transisi Register';
    resonanceZone = 'head';
    vowelGuide = 'Nee - Nay - Nah';
    defaultBpm = 84;
    breathCycle = { inhale: 3, hold: 1, exhale: 6, rest: 2 };
    pattern = [
      { semi: 0, solfege: 'Do', beats: 2, vowel: 'Nee' },
      { semi: 4, solfege: 'Mi', beats: 2, vowel: 'Nay' },
      { semi: 7, solfege: 'Sol', beats: 2, vowel: 'Nah' },
      { semi: 12, solfege: "Do'", beats: 3, vowel: 'Noo' },
      { semi: 7, solfege: 'Sol', beats: 2, vowel: 'Nah' },
      { semi: 4, solfege: 'Mi', beats: 2, vowel: 'Nay' },
      { semi: 0, solfege: 'Do', beats: 3, vowel: 'Nee' },
    ];
    tips = [
      { label: 'Lompatan Interval', text: 'Bayangkan nada tinggi berada di depan (mask), bukan didorong ke atas tenggorokan.' },
      { label: 'Transisi Passaggio', text: 'Ringankan volume sedikit saat memasuki nada Do tinggi agar tidak pecah.' },
      { label: 'Presisi Serangan', text: 'Bidik langsung pusat blok nada tanpa menyeret (scooping) dari bawah.' },
    ];
  } else if (text.includes('resonansi') || text.includes('formant') || text.includes('ah ke uh') || text.includes('pharyngeal') || text.includes('head voice')) {
    type = 'resonance_formant';
    typeLabel = 'Penempatan Resonansi & Formant';
    resonanceZone = 'mask';
    vowelGuide = 'Ah -> Oh -> Uh';
    defaultBpm = 64;
    breathCycle = { inhale: 4, hold: 2, exhale: 8, rest: 2 };
    pattern = [
      { semi: 0, solfege: 'Do', beats: 4, vowel: 'Ah' },
      { semi: 0, solfege: 'Do', beats: 4, vowel: 'Oh' },
      { semi: 4, solfege: 'Mi', beats: 4, vowel: 'Uh' },
      { semi: 7, solfege: 'Sol', beats: 4, vowel: 'Ah -> Uh' },
      { semi: 4, solfege: 'Mi', beats: 3, vowel: 'Oh' },
      { semi: 0, solfege: 'Do', beats: 4, vowel: 'Uh' },
    ];
    tips = [
      { label: 'Transisi Vokal Ah ke Uh', text: 'Pertahankan ruang belakang mulut terbuka lebar sambil membulatkan bibir perlahan.' },
      { label: 'Getaran Mask (300–1000 Hz)', text: 'Rasakan getaran ringan di tulang pipi dan pangkal hidung (bukan di tenggorokan).' },
      { label: 'Sustain Stabil', text: 'Tahan nada 4 ketuk penuh tanpa perubahan pitch saat mengganti bentuk huruf vokal.' },
    ];
  } else if (text.includes('vibrato')) {
    type = 'vibrato_control';
    typeLabel = 'Kontrol Vibrato 5.5 Hz';
    resonanceZone = 'head';
    vowelGuide = 'Aah (Sustain)';
    defaultBpm = 60;
    breathCycle = { inhale: 4, hold: 2, exhale: 8, rest: 2 };
    pattern = [
      { semi: 4, solfege: 'Mi', beats: 4, vowel: 'Straight' },
      { semi: 4, solfege: 'Mi', beats: 4, vowel: 'Vibrato' },
      { semi: 7, solfege: 'Sol', beats: 4, vowel: 'Straight' },
      { semi: 7, solfege: 'Sol', beats: 4, vowel: 'Vibrato' },
    ];
    tips = [
      { label: 'Mulai Straight Tone', text: '2 ketuk pertama tahan nada lurus sempurna sebelum membiarkan vibrato mengalir.' },
      { label: 'Kecepatan Alami 5–6 Hz', text: 'Jangan goyangkan rahang atau lidah; biarkan aliran napas yang mengayun pita suara.' },
      { label: 'Kedalaman Seimbang', text: 'Jaga ayunan vibrato tetap berada di dalam koridor hijau (±35 sen).' },
    ];
  }

  let cursorBeat = 0;
  const notes = pattern.map((step, index) => {
    const midi = baseRoot + step.semi;
    const item = {
      index,
      midi,
      note: midiToNoteLabel(midi),
      solfege: step.solfege,
      vowel: step.vowel,
      startBeat: cursorBeat,
      beats: step.beats,
    };
    cursorBeat += step.beats;
    return item;
  });

  const minMidi = Math.min(...notes.map((n) => n.midi)) - 2;
  const maxMidi = Math.max(...notes.map((n) => n.midi)) + 2;

  return {
    type,
    typeLabel,
    resonanceZone,
    vowelGuide,
    defaultBpm,
    breathCycle,
    totalBeats: cursorBeat,
    minMidi,
    maxMidi,
    notes,
    tips,
  };
}
