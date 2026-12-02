const visit = document.currentScript.dataset.visit;
window.addEventListener('message', ({ origin, source, data }) => {
  const frame = document.querySelector('#player iframe');
  if (!frame || source !== frame.contentWindow || origin === 'null' || origin !== location.origin ||
      data?.type !== 'worked-slicer-measurements' || data.visit !== visit || !data.measurements) return;
  for (const entry of document.querySelectorAll('#reportEvidence [data-measurement]')) {
    const key = entry.dataset.measurement;
    if (Object.hasOwn(data.measurements, key) && typeof data.measurements[key] === 'string') {
      entry.textContent = data.measurements[key];
    }
  }
  const summary = document.querySelector('[data-impression-chapters]');
  if (summary && Array.isArray(data.unavailable)) {
    const blocked = summary.dataset.impressionChapters.split(' ').some(key =>
      !Object.hasOwn(data.measurements, key) || data.unavailable.includes(key));
    summary.hidden = blocked;
    document.querySelector('[data-impression-unavailable]').hidden = !blocked;
  }
});
