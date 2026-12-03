// Merge scored yields before constructing any UI or caching map labels.
export function applyScores(doc, nation, cities, states) {
  if (doc?.version !== 1) return;
  function merge(target, rows) {
    if (!target || !rows) return;
    for (const [key, row] of Object.entries(rows)) {
      if (!doc.metrics[key] || !Number.isFinite(row.score)) continue;
      (target.yields ??= {})[key] = row.score;
      (target.scoreDetails ??= {})[key] = row;
      if (Number.isInteger(row.rank)) (target.ranks ??= {})[key] = row.rank;
    }
  }
  for (const def of nation.yields) {
    const metric = doc.metrics[def.key];
    if (!metric) continue;
    Object.assign(def, metric, {
      unit: "points", basis: def.key + "_points", industries: [],
      rankedStates: Object.keys(doc.states).length,
    });
  }
  merge(nation.nation, doc.nation);
  for (const city of cities) merge(city, doc.cities[city.id]);
  for (const state of states || []) if (state) merge(state, doc.states[state.fips]);
}
