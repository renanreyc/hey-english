import { test } from 'node:test';
import assert from 'node:assert/strict';
import { pickStory } from '../static/featured-story.mjs';

test('picks from the pool without repeating the previous feature', () => {
  const stories = ['fox-and-the-grapes', 'porridge', 'alice'];
  assert.equal(pickStory(stories, 'porridge', () => 0), 'fox-and-the-grapes');
  assert.equal(pickStory(stories, 'porridge', () => 0.99), 'alice');
  assert.equal(pickStory(stories, 'removed', () => 0.5), 'porridge');
});

test('keeps the only story available and accepts an empty pool', () => {
  assert.equal(pickStory(['fox-and-the-grapes'], 'fox-and-the-grapes', () => 0.5), 'fox-and-the-grapes');
  assert.equal(pickStory([], undefined, () => 0.5), undefined);
});
