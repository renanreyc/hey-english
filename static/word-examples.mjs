import { assetURL } from './asset-url.mjs';

const path = assetURL('examples', './word-examples.json');
let request;

export function loadWordExamples() {
  request ??= fetch(path).then(response => {
    if (!response.ok) throw new Error('Could not load word examples.');
    return response.json();
  }).catch(error => {
    request = undefined;
    throw error;
  });
  return request;
}

export function examplesFor(catalog, sense, surface) {
  const examples = Object.hasOwn(catalog.words, sense) ? catalog.words[sense] : [];
  return [...examples].sort((a, b) => Number(b[2] === surface) - Number(a[2] === surface));
}
