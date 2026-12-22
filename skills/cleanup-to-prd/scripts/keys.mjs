#!/usr/bin/env node
// Before/after comparisons for cleanup-to-prd checks. Keys use source text, not
// line numbers, so moved code still matches. Identical texts in one file are
// numbered in order (#1, #2, ...): when one copy is removed, the loss can show
// up on a later copy, so judge each gone key by its text.
//
//   keys.mjs mutation <mutation.json>
//       One line per mutant: file|mutator|original|replacement#n<TAB>status.
//       Reads a mutation-testing-report-schema JSON (Stryker's json reporter).
//   keys.mjs coverage <coverage-final.json> <repo root>
//       One line per covered branch: file|type|branch text#n. Reads istanbul or
//       v8 JSON coverage. It reads the source files as they are now, so run it
//       straight after the coverage run, before the tree changes.
//   keys.mjs diff mutation <before.txt> <after.txt>
//       Lists mutants that were Killed or Timeout before and are neither after
//       (exit 1 if any), and mutants that are gone (their site was removed).
//   keys.mjs diff coverage <before.txt> <after.txt>
//       Lists branches covered before that are not covered after.
//   Every gone key must sit in code the change removed; the caller checks that.
import { readFileSync } from 'node:fs';
import { relative } from 'node:path';

const DETECTED = new Set(['Killed', 'Timeout']);

function slice(src, a, b, colBase) {
  const s = (l) => src[l - 1] ?? '';
  const from = a.column - colBase;
  const to = b.column == null ? undefined : b.column - colBase;
  if (a.line === b.line) return s(a.line).slice(from, to);
  return [s(a.line).slice(from), ...src.slice(a.line, b.line - 1), s(b.line).slice(0, to)].join('\n');
}

const flat = (t) => t.replace(/\s+/g, ' ').trim();

function numbered(entries) {
  const seen = new Map();
  return entries.map(([base, rest]) => {
    const n = (seen.get(base) ?? 0) + 1;
    seen.set(base, n);
    return `${base}#${n}${rest}`;
  });
}

function mutationKeys(file) {
  const report = JSON.parse(readFileSync(file, 'utf8'));
  const out = [];
  for (const [name, f] of Object.entries(report.files)) {
    const src = f.source.split('\n');
    const mutants = [...f.mutants].sort(
      (x, y) => x.location.start.line - y.location.start.line || x.location.start.column - y.location.start.column,
    );
    out.push(...numbered(mutants.map((m) => [
      `${name}|${m.mutatorName}|${flat(slice(src, m.location.start, m.location.end, 1))}|${flat(m.replacement ?? '')}`,
      `\t${m.status}`,
    ])));
  }
  return out.sort();
}

function coverageKeys(file, root) {
  const cov = JSON.parse(readFileSync(file, 'utf8'));
  const out = [];
  for (const [abs, d] of Object.entries(cov)) {
    const name = relative(root, d.path ?? abs);
    const src = readFileSync(d.path ?? abs, 'utf8').split('\n');
    const has = (l) => l && l.start && l.start.line != null && l.end && l.end.line != null;
    const text = (l) => (has(l) ? slice(src, l.start, l.end, 0) : '?');
    const entries = [];
    for (const [id, hits] of Object.entries(d.b ?? {})) {
      const m = d.branchMap[id];
      hits.forEach((n, i) => {
        if (n === 0) return;
        const l = m.locations?.[i];
        const t = has(l) ? text(l) : `${text(m.loc)} :branch ${i}`;
        entries.push([`${name}|${m.type}|${flat(t)}`, '']);
      });
    }
    out.push(...numbered(entries));
  }
  return out.sort();
}

function readKeys(file) {
  const map = new Map();
  for (const line of readFileSync(file, 'utf8').split('\n')) {
    if (!line) continue;
    const tab = line.lastIndexOf('\t');
    if (tab === -1) map.set(line, '');
    else map.set(line.slice(0, tab), line.slice(tab + 1));
  }
  return map;
}

function diff(kind, beforeFile, afterFile) {
  const before = readKeys(beforeFile);
  const after = readKeys(afterFile);
  const gone = [];
  const lost = [];
  for (const [key, status] of before) {
    if (kind === 'mutation' && !DETECTED.has(status)) continue;
    if (!after.has(key)) gone.push(key);
    else if (kind === 'mutation' && !DETECTED.has(after.get(key))) lost.push(`${key}\t${status} -> ${after.get(key)}`);
  }
  if (kind === 'mutation') {
    console.log(`killed before, not killed after: ${lost.length}`);
    lost.forEach((k) => console.log(`  ${k}`));
    console.log(`killed before, gone after (each must be in removed code): ${gone.length}`);
  } else {
    console.log(`covered before, gone after (each must be in removed code): ${gone.length}`);
  }
  gone.forEach((k) => console.log(`  ${k}`));
  if (lost.length || gone.length) console.log('note: identical texts are numbered #1, #2... in order; if removed code held a copy, the loss can show on another copy, so judge each listed key by its text');
  return lost.length ? 1 : 0;
}

const [cmd, ...args] = process.argv.slice(2);
const usage = 'usage: keys.mjs mutation <json> | coverage <json> <root> | diff mutation|coverage <before> <after>';
if (cmd === 'mutation' && args.length === 1) console.log(mutationKeys(args[0]).join('\n'));
else if (cmd === 'coverage' && args.length === 2) console.log(coverageKeys(args[0], args[1]).join('\n'));
else if (cmd === 'diff' && ['mutation', 'coverage'].includes(args[0]) && args.length === 3) process.exitCode = diff(...args);
else {
  console.error(usage);
  process.exitCode = 2;
}
