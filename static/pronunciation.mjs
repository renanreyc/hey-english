import { phrases, words } from './phonemes.mjs';

const VOWELS = {
  IY: ['íi', 'ii'],
  IH: ['í', 'i'],
  EY: ['êi', 'ei'],
  EH: ['é', 'e'],
  AE: ['éé', 'ee'],
  AA: ['á', 'a'],
  AO: ['ó', 'o'],
  OW: ['ôu', 'ou'],
  UH: ['ú', 'u'],
  UW: ['úu', 'uu'],
  AH: ['â', 'a'],
  ER: ['êr', 'er'],
  AY: ['ái', 'ai'],
  AW: ['áu', 'au'],
  OY: ['ói', 'oi'],
};
const CONSONANTS = {
  P: 'p', B: 'b', T: 't', D: 'd', K: 'k', G: 'g',
  CH: 'tch', JH: 'dj',
  F: 'f', V: 'v', TH: 'th', DH: 'dh',
  S: 's', Z: 'z', SH: 'x', ZH: 'j',
  HH: 'h', M: 'm', N: 'n', NG: 'ng',
  L: 'l', R: 'r', W: 'u', Y: 'i',
};
const STOPS = new Set(['P', 'T', 'K', 'B', 'D', 'G']);
const ONSETS = new Set([
  'P R', 'P L', 'B R', 'B L', 'T R', 'D R', 'K R', 'K L', 'G R', 'G L',
  'F R', 'F L', 'TH R', 'SH R', 'S P', 'S T', 'S K', 'S L', 'S W', 'S M', 'S N',
  'S P R', 'S P L', 'S T R', 'S K R', 'S K L',
]);

export function parsePhone(phone) {
  const stress = /\d$/.test(phone) ? Number(phone.at(-1)) : null;
  return [stress === null ? phone : phone.slice(0, -1), stress];
}

function onsetSplit(consonants) {
  for (let start = 0; start < consonants.length; start += 1) {
    const symbols = consonants.slice(start).map(([symbol]) => symbol);
    if (symbols.length === 1 || ONSETS.has(symbols.join(' '))) return start;
  }
  return consonants.length;
}

function syllabify(phones) {
  const syllables = [];
  let index = 0;
  while (index < phones.length) {
    const onset = [];
    while (index < phones.length && !VOWELS[phones[index][0]]) onset.push(phones[index++]);
    if (index >= phones.length) {
      syllables.at(-1).coda.push(...onset);
      break;
    }
    const nucleus = phones[index++];
    const following = [];
    let cursor = index;
    while (cursor < phones.length && !VOWELS[phones[cursor][0]]) following.push(phones[cursor++]);
    let coda;
    if (cursor >= phones.length) {
      coda = following;
      index = cursor;
    } else {
      const split = onsetSplit(following);
      coda = following.slice(0, split);
      index += split;
    }
    syllables.push({ onset, nucleus, coda });
  }
  return syllables;
}

function spellPhone(symbol, stress, codaStop) {
  if (VOWELS[symbol]) return VOWELS[symbol][stress ? 0 : 1];
  if (symbol === 'FLAP') return 'r';
  const letter = CONSONANTS[symbol];
  return codaStop && STOPS.has(symbol) ? letter + "'" : letter;
}

export function spell(phones, flap = true) {
  const parsed = phones.map(phone => Array.isArray(phone) ? phone : parsePhone(phone));
  const syllables = syllabify(parsed);
  if (flap) {
    syllables.forEach((syllable, position) => {
      const onset = syllable.onset;
      if (position === 0 || onset.length !== 1 || !['T', 'D'].includes(onset[0][0]) || syllable.nucleus[1] !== 0) return;
      const previous = syllables[position - 1].coda;
      if (previous.length && previous.map(([symbol]) => symbol).join(' ') !== 'R') return;
      onset[0] = ['FLAP', null];
    });
  }
  return syllables.flatMap(syllable => [
    ...syllable.onset.map(([symbol, stress]) => spellPhone(symbol, stress, false)),
    spellPhone(syllable.nucleus[0], syllable.nucleus[1], false),
    ...syllable.coda.map(([symbol, stress]) => spellPhone(symbol, stress, true)),
  ]).join('');
}

export function pronunciation(text) {
  const key = text.normalize('NFC').toLowerCase().replace(/[.,!?;:]/gu, ' ').replace(/\s+/gu, ' ').trim();
  if (Object.hasOwn(phrases, key)) {
    return { hint: phrases[key].map(part => spell(part)).filter(Boolean).join(' ') };
  }
  if (Object.hasOwn(words, key)) return { hint: spell(words[key]) };
  if (!key.includes(' ')) return { hint: '' };
  const parts = key.split(' ').map(word => Object.hasOwn(words, word) ? spell(words[word]) : '');
  return { hint: parts.every(Boolean) ? parts.join(' ') : '' };
}
