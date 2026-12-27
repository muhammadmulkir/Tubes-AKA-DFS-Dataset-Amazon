'use strict';

// Python, fungsi dari graph.py, dan daftar ketetanggaan disediakan oleh situs ini.
let engine;
async function readText(name) {
  const response = await fetch(name);
  if (!response.ok) throw new Error('Gagal membaca ' + name);
  return response.text();
}
async function prepare(stats) {
  importScripts('./runtime/pyodide.js');
  const [py, source, data] = await Promise.all([
    loadPyodide({indexURL:new URL('runtime/', self.location.href).href}),
    readText('functions.py'), readText('adjacency.json')
  ]);
  py.runPython(source);
  py.globals.set('data',data);
  const check = JSON.parse(py.runPython(`
import json, sys
from collections import defaultdict
adj = defaultdict(set, ((k, set(v)) for k, v in json.loads(data).items()))
del data
recursive = connected_components_recursive(adj)
iterative = connected_components_iterative(adj)
if canonical(recursive) != canonical(iterative):
    raise RuntimeError("Hasil kedua metode berbeda")
json.dumps({
    'vertices': len(adj),
    'edges': sum(map(len, adj.values())) // 2,
    'components': len(iterative),
    'largest': len(max(iterative, key=len)),
    'isolated': sum(not adj[n] for n in adj),
    'singletons': sum(len(c) == 1 for c in iterative)
})
`));
  if (Object.keys(check).some(key=>check[key]!==stats[key])) throw new Error('Graf tidak sesuai.');
  py.runPython('del recursive, iterative');
  return py;
}
self.onmessage = async event => {
  const {runs,stats} = event.data;
  try {
    if (!Number.isInteger(runs) || runs < 1 || runs > 1000) throw new RangeError();
    if (!engine) engine = await prepare(stats);
    self.postMessage({type:'start'});
    engine.globals.set('runs', runs);
    const result=JSON.parse(engine.runPython(`
rec_ms, itr_ms = benchmark(adj, runs)
json.dumps({'recursive':rec_ms, 'iterative':itr_ms, 'version':sys.version.split()[0]})
`));
    self.postMessage({type:'done',result});
  } catch(error) {
    console.error(error);
    self.postMessage({type:'failed'});
  }
};
