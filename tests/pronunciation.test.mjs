import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { phrases, words } from '../static/phonemes.mjs';
import { pronunciation, spell } from '../static/pronunciation.mjs';

const ARPABET = /^[A-Z]{1,2}\d?( [A-Z]{1,2}\d?)*$/;
const VOWEL_PHONES = new Set(['IY', 'IH', 'EY', 'EH', 'AE', 'AA', 'AO', 'OW', 'UH', 'UW', 'AH', 'ER', 'AY', 'AW', 'OY']);
const VOWEL_LETTERS = /[aeiouáéíóúâêô]$/u;

// The approved working legend. Each row is one golden case the learner already reviewed.
const review = readFileSync(new URL('../spikes/pronunciation/review.md', import.meta.url), 'utf8');
const approved = review.split('\n')
  .map(line => line.split('|').map(cell => cell.trim()))
  .filter(cells => cells.length >= 5 && ARPABET.test(cells[2]))
  .map(cells => ({ word: cells[1], phones: cells[2].split(' '), hint: cells[3] }));

test('the approved table has its hundred words', () => {
  assert.equal(approved.length, 100);
});

for (const { word, phones, hint } of approved) {
  test(`${word} is ${hint}`, () => {
    assert.equal(spell(phones), hint);
  });
}

test('writer and rider share the flap', () => {
  const writer = [['R', null], ['AY', 1], ['T', null], ['ER', 0]];
  const rider = [['R', null], ['AY', 1], ['D', null], ['ER', 0]];
  assert.equal(spell(writer), spell(rider));
  assert.equal(spell(writer), 'ráirer');
});

test('an isolated word uses its own reading', () => {
  assert.equal(pronunciation('house').hint, 'háus');
});

test('a phrase keeps the weak forms', () => {
  assert.equal(pronunciation('I can help').hint, 'ái kan hélp\'');
  assert.equal(pronunciation('He cannot reach them').hint, 'hii kéénat\' ríitch dham');
});

test('punctuation and case do not change the hint', () => {
  assert.equal(pronunciation('Good morning.').hint, pronunciation('good morning').hint);
});

test('an unknown word has no hint', () => {
  assert.equal(pronunciation('zzyzx').hint, '');
});

test('no word on the site grows a vowel after a final consonant', () => {
  const entries = [
    ...Object.entries(words).map(([text, phones]) => [text, phones]),
    ...Object.entries(phrases).flatMap(([text, groups]) => groups.map(group => [text, group])),
  ];
  assert.ok(entries.length > 40);
  for (const [text, phones] of entries) {
    const last = phones.at(-1).replace(/\d$/u, '');
    if (VOWEL_PHONES.has(last) || ['W', 'Y', 'HH'].includes(last)) continue;
    const hint = spell(phones).replace(/'$/u, '');
    assert.equal(VOWEL_LETTERS.test(hint), false, `${text}: ${hint}`);
  }
});
