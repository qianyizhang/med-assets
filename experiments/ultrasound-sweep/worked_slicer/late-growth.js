const REFERENCE = [[908, 1465, '3rd'], [1004, 1621, '10th'], [1210, 1953, '50th'], [1416, 2285, '90th']];

export function estimateGrowth(config, measure) {
  const hc = measure(config.hc), ac = measure(config.ac), fl = measure(config.fl);
  const values = [hc, ac, fl];
  const valid = values.every(value => Number.isFinite(value) && value > 0);
  let currentGrams = null;
  if (valid) {
    const [head, abdomen, femur] = values.map(value => value / 10);
    currentGrams = Math.round(10 ** (1.326 + .0107 * head + .0438 * abdomen + .158 * femur - .00326 * abdomen * femur));
  }
  return {priorGrams: config.priorGrams, currentGrams, inputsMm: {hc, ac, fl}};
}

export function showGrowth(context, raster, growth) {
  const left = raster.columns * .59, right = raster.columns - 8, top = 35, bottom = 155;
  const start = left + 15, end = right - 36;
  const y = value => bottom - (value - 800) * (bottom - top) / 1600;
  const {priorGrams, currentGrams, inputsMm} = growth;
  context.save();
  context.fillStyle = '#152129';
  context.fillRect(left - 5, 5, right - left + 10, bottom + 26);
  context.fillStyle = '#e2eaf0';
  context.font = '13px system-ui';
  context.fillText('Estimated fetal weight', left, 22);
  context.font = '10px system-ui';
  context.fillText('Hadlock 1991', left, top - 3);
  context.strokeStyle = '#577480';
  for (const [prior, current, name] of REFERENCE) {
    context.beginPath();
    context.moveTo(start, y(prior));
    context.lineTo(end, y(current));
    context.stroke();
    context.fillText(name, end + 5, y(current) + 4);
  }
  context.fillText('28 wk', start - 10, bottom + 14);
  context.fillText('32 wk', end - 10, bottom + 14);
  context.fillStyle = '#f7cf81';
  context.strokeStyle = '#f7cf81';
  if (currentGrams !== null) {
    context.beginPath();
    context.moveTo(start, y(priorGrams));
    context.lineTo(end, y(currentGrams));
    context.stroke();
  }
  for (const [x, weight] of [[start, priorGrams], [end, currentGrams]]) {
    if (weight === null) continue;
    context.beginPath();
    context.arc(x, y(weight), 3, 0, 2 * Math.PI);
    context.fill();
    const isCurrent = x === end;
    context.textAlign = isCurrent ? 'right' : 'left';
    context.fillText(`${weight} g`, x - (isCurrent ? 8 : 10), y(weight) - 7);
  }
  if (currentGrams === null) context.fillText('Current weight withheld', start + 24, 85);
  context.restore();
  const prior = `prior ${priorGrams} g at 28 wk`;
  return {available: currentGrams !== null, readout: currentGrams === null
    ? `Current EFW unavailable · ${prior}` : `EFW ${currentGrams} g at 32 wk · ${prior}`,
  evidence: {mode: 'Hadlock', status: currentGrams === null ? 'unavailable' : 'measured', priorGrams, currentGrams, inputsMm}};
}
