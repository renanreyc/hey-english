import assert from 'node:assert/strict';
import test from 'node:test';
import { decode, encode, matches, remember, savedLemma } from '../static/vocabulary-store.mjs';

test('keeps a sense and highlights every form of its lemma', () => {
  const entries = new Map();
  remember(entries, 'see#1', { lemma: 'see', gloss: 'ver', surface: 'sees' });
  assert.equal(savedLemma(entries, 'see'), true);
  assert.equal(savedLemma(entries, 'fox'), false);
  const restored = decode(encode(entries));
  assert.equal(restored.get('see#1').gloss, 'ver');
});

test('searches the Portuguese gloss', () => {
  const entries = new Map([
    ['fox#1', { lemma: 'fox', gloss: 'raposa', surface: 'fox' }],
  ]);
  assert.equal(matches(entries, 'rapo').length, 1);
  assert.equal(matches(entries, 'ship').length, 0);
});

test('drops a stored row that has no sense', () => {
  assert.equal(decode('[{"word":"fox","meanings":["raposa"]}]').size, 0);
});
