export const storageKey = 'hey-english.words.v1';

export function decode(raw) {
  try {
    const entries = JSON.parse(raw ?? '[]');
    if (!Array.isArray(entries)) return new Map();
    const valid = new Map();
    for (const item of entries) {
      if (typeof item?.sense !== 'string' || !item.sense.includes('#')) continue;
      if (typeof item.lemma !== 'string' || typeof item.gloss !== 'string' || typeof item.surface !== 'string') continue;
      valid.set(item.sense, { lemma: item.lemma, gloss: item.gloss, surface: item.surface });
    }
    return valid;
  } catch {
    return new Map();
  }
}

export function encode(entries) {
  return JSON.stringify([...entries].map(([sense, value]) => ({ sense, ...value })));
}

export function remember(entries, sense, value) {
  entries.set(sense, value);
  return sense;
}

export function savedLemma(entries, lemma) {
  return [...entries.values()].some(value => value.lemma === lemma);
}

export function matches(entries, query) {
  const needle = query.normalize('NFC').trim().toLocaleLowerCase('pt-BR');
  return [...entries].filter(([sense, value]) =>
    sense.toLocaleLowerCase('en').includes(needle) ||
    value.surface.toLocaleLowerCase('en').includes(needle) ||
    value.gloss.toLocaleLowerCase('pt-BR').includes(needle)
  ).sort(([, a], [, b]) => a.surface.localeCompare(b.surface, 'en'));
}

export function vocabulary(storage) {
  let entries = new Map();
  let memoryOnly = false;
  function refresh() {
    if (memoryOnly) return entries;
    try {
      entries = decode(storage.getItem(storageKey));
    } catch {
      // Keep this page's current words if the browser blocks storage access.
    }
    return entries;
  }
  function change(update) {
    refresh();
    update(entries);
    try {
      storage.setItem(storageKey, encode(entries));
      memoryOnly = false;
      return true;
    } catch {
      memoryOnly = true;
      return false;
    }
  }
  refresh();
  return {
    get entries() { return entries; },
    refresh,
    save: (sense, value) => change(current => remember(current, sense, value)),
    remove: sense => change(current => current.delete(sense)),
  };
}
