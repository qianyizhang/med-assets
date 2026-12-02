import { registeredIvc } from './registered-measurements.js';

export function respiratoryPanel(host, context) {
  host.innerHTML = `<p class="mw-guide">Move through one six-second breath. The same registered IVC changes in the B-mode and 3D views.</p>
    <div class="mw-motion">
      <canvas class="mw-plot" width="760" height="224" aria-label="Registered transverse IVC width during one modeled breath"></canvas>
      <label class="mw-slider">Respiratory position <input data-breath type="range" min="0" max="6" step=".05" value="0" aria-label="Respiratory position"><span data-time></span></label>
      <label class="mw-slider">Inspiratory diameter <input data-minimum type="range" min="3" max="17" step="1" value="7" aria-label="Inspiratory diameter"><span data-diameter></span></label>
    </div><output class="mw-values"></output><p class="mw-explain"></p>`;
  const canvas = host.querySelector('canvas'), ink = canvas.getContext('2d');
  const seconds = host.querySelector('[data-breath]'), minimum = host.querySelector('[data-minimum]');
  const notation = host.querySelector('.mw-explain');
  let prior, samples;
  function display(state) {
    const time = Number(seconds.value), min = Number(minimum.value);
    const key = [state.tilt,min,context.geometryEpoch()].join('/');
    if (key !== prior) {
      prior = key;
      samples = Array.from({length:25}, (_,i) => registeredIvc({...state,phase:0,respiratorySeconds:i/4,ivcMinimumMm:min}));
    }
    const current = registeredIvc({...state,respiratorySeconds:time,ivcMinimumMm:min},context.evidence());
    host.querySelector('[data-time]').textContent = time.toFixed(2) + ' s';
    host.querySelector('[data-diameter]').textContent = min + ' mm';
    seconds.setAttribute('aria-valuetext', time.toFixed(2) + ' seconds');
    minimum.setAttribute('aria-valuetext', min + ' millimetres');
    ink.fillStyle = '#0e1a20';
    ink.fillRect(0,0,760,224);
    if (!current || samples.some(sample => !sample)) {
      host.querySelector('output').textContent = 'Two visible IVC boundaries are required.';
      notation.textContent = 'Reset the plane to reacquire the IVC upstream of the right atrium.';
      context.report({kind:'ivc',status:'unavailable',reason:'ivc-rims-missing',respiratorySeconds:time});
      return;
    }
    const x = t => 55 + 671 * t / 6, y = v => 174 - v * 6;
    ink.font = '15px system-ui';
    ink.fillStyle = '#c3d7d2';
    ink.fillText('IVC width · mm',18,24);
    ink.fillText('Expiration',55,207);
    ink.fillText('Inspiration',349,207);
    ink.fillText('6 s',700,207);
    for (const tick of [0,10,20]) {
      ink.fillText(String(tick),15,y(tick)+4);
      ink.strokeStyle='#344a50';
      ink.beginPath(); ink.moveTo(55,y(tick)); ink.lineTo(726,y(tick)); ink.stroke();
    }
    ink.beginPath();
    samples.forEach(({widthMm},i) => i ? ink.lineTo(x(i/4),y(widthMm)) : ink.moveTo(x(0),y(widthMm)));
    ink.strokeStyle='#a4e7d5'; ink.lineWidth=2.4; ink.stroke();
    ink.beginPath(); ink.moveTo(x(time),38); ink.lineTo(x(time),177); ink.strokeStyle='#f3cc8e'; ink.stroke();
    ink.beginPath(); ink.arc(x(time),y(current.widthMm),4,0,2*Math.PI); ink.fillStyle='#f3cc8e'; ink.fill();
    const maximum = samples[0].widthMm, inspiratory = samples[12].widthMm;
    const collapse = (maximum - inspiratory) / maximum * 100;
    const unavailable = [current,...samples].find(sample => sample.visibility.status !== 'clear');
    const readout = 'Expiration '+maximum.toFixed(1)+' mm · Inspiration '
      +inspiratory.toFixed(1)+' mm · Collapse '+collapse.toFixed(0)+'%';
    host.querySelector('output').textContent = (unavailable ? 'Geometric practice · ' : '') + readout;
    notation.textContent = unavailable ? 'Acquired width unavailable. Both inner rims need clear chest paths.'
      : current.mLine.status === 'qualified'
      ? 'Both inner boundaries cross the beam.'
      : 'Transverse section trace. The beam crosses the IVC obliquely, so M-mode is unavailable here.';
    context.report({kind:'ivc',status:unavailable ? 'practice' : 'qualified-section',phase:state.phase,respiratorySeconds:time,
      ivcMinimumMm:min,expirationMm:maximum,inspirationMm:inspiratory,collapsePct:collapse,
      widthMm:current.widthMm,tips:current.tips,anchor:current.anchor,direction:current.direction,mLine:current.mLine,
      acquired:{status:unavailable ? 'unavailable' : 'qualified',reason:unavailable?.visibility.reason,
        visibility:unavailable?.visibility ?? current.visibility}});
  }
  const refresh = () => {
    context.onRespiration(Number(seconds.value), Number(minimum.value),true);
    display(context.getState());
  };
  seconds.value = context.state.respiratorySeconds;
  minimum.value = context.state.ivcMinimumMm;
  seconds.oninput = minimum.oninput = refresh;
  refresh();
  return display;
}
