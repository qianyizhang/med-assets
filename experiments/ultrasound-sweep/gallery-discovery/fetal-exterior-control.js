const fetalExteriorSweepIds = new Set([
  'pregnancy-fetus',
  'pregnancy-placenta',
  'pregnancy-mid-brain',
  'pregnancy-mid-heart',
  'pregnancy-mid-abdomen',
  'pregnancy-mid-spine-limbs',
  'pregnancy-late-biometry',
]);

function mountFetalExteriorControl(canvas, config, exterior, invalidate) {
  const embedded = new URLSearchParams(location.search).get('embed') === '1';
  if (embedded || !exterior || !fetalExteriorSweepIds.has(config.id)) return;

  const button = document.createElement('button');
  button.id = 'fetalExterior';
  button.type = 'button';
  button.className = 'viewButton';
  button.textContent = 'Hide fetal exterior';
  button.setAttribute('aria-controls', canvas.id);
  button.setAttribute('aria-pressed', 'false');
  // Keep the existing camera presets aligned at the far edge of the caption.
  button.style.marginInlineEnd = 'auto';

  function setHidden(hidden) {
    exterior.visible = !hidden;
    button.setAttribute('aria-pressed', String(hidden));
    invalidate();
  }
  function restoreOnReturn(event) {
    if (event.persisted) setHidden(false);
  }

  button.onclick = () => setHidden(button.getAttribute('aria-pressed') === 'false');
  document.querySelector('#cameraPresets').before(button);
  window.addEventListener('pageshow', restoreOnReturn);
  return () => {
    window.removeEventListener('pageshow', restoreOnReturn);
    button.remove();
  };
}
