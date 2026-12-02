/** Compute only complete ipsilateral measurements from this visit's saved gates. */
export function carotidRatios(visit, plans, signals) {
  const eligible = (id, side, segment) => {
    const row = signals[id];
    if (row?.visit !== visit || row.side !== side || row.status !== 'measured' || !segment(row.segment)) return null;
    const {psvCmS, edvCmS} = row.measurements ?? {};
    return Number.isFinite(psvCmS) && psvCmS > 0 && Number.isFinite(edvCmS) ? psvCmS : null;
  };
  return Object.fromEntries(Object.entries(plans).map(([side, {cca, ica}]) => {
    const denominator = eligible(cca, side, segment => segment === 'cca-dist');
    const peaks = ica.map(chapter => eligible(chapter, side, segment => segment?.startsWith('ica-')));
    if (denominator === null || !peaks.length || peaks.includes(null)) return [side, null];
    const maximum = Math.max(...peaks);
    return [side, {value: maximum / denominator, cca, strongestIca: ica[peaks.indexOf(maximum)]}];
  }));
}
