'use strict';

const stages = [
  {frame: 1, still: 'locked', alt: 'Cargo cassette seated on the rover', text: 'Four side bolts engage bores in the cassette base. Two wear pads rest on the rails and carry the load.'},
  {frame: 22, still: 'released', alt: 'Cassette still seated with the side bolts retracted', text: 'The four bolts retract 63 mm into their actuator housings. The cassette stays on the rails while the bolts clear its base.'},
  {frame: 76, still: 'lifted', alt: 'Raised cassette exposing two rails, four guide pins, and the side locks', text: 'The exploded view raises the cassette 580 mm to expose the four guide pins. In service, a separate handling device would lift the load.'},
  {frame: 163, still: 'released', alt: 'Cassette seated again with the locking bolts retracted', text: 'The handling device would lower the cassette onto the guide pins. The pads meet the rail faces before the bolts extend.'},
  {frame: 180, still: 'locked', alt: 'Cassette returned to its locked travel configuration', text: 'The four bolts extend into the side bores. The proposed drive controller would confirm engagement before allowing travel.'}
];
const stageButtons = [...document.querySelectorAll('[data-step]')];
const orbit = document.getElementById('orbit');
const reset = document.getElementById('reset');
const poster = document.getElementById('poster');
const viewport = document.getElementById('viewport');
const status = document.getElementById('viewer-status');
const homeOrbit = '28deg 68deg 5.7m';
let selected = 0;
let viewer = null;
let ready = false;
let transition = 0;
let loadingTimer;

function setPose(animate) {
  if (!ready) return;
  cancelAnimationFrame(transition);
  // The animation loops at its exact end time. Sample just inside the final frame.
  const target = Math.min(stages[selected].frame / 30, viewer.duration - 0.0001);
  const initial = viewer.currentTime;
  if (!animate || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    viewer.currentTime = target;
    return;
  }
  const start = performance.now();
  const tick = now => {
    const t = Math.min((now - start) / 650, 1);
    viewer.currentTime = initial + (target - initial) * t * t * (3 - 2 * t);
    if (t < 1) transition = requestAnimationFrame(tick);
  };
  transition = requestAnimationFrame(tick);
}
function selectStage(index) {
  selected = index;
  const stage = stages[index];
  stageButtons.forEach((b, i) => b.setAttribute('aria-pressed', String(i === index)));
  poster.src = 'assets/' + stage.still + '.webp';
  poster.alt = stage.alt;
  document.getElementById('frame').textContent = 'FRAME ' + String(stage.frame).padStart(3,'0') + ' / 180';
  document.getElementById('step-copy').textContent = stage.text;
  setPose(true);
}
stageButtons.forEach((button, index) => button.addEventListener('click', () => selectStage(index)));

function showStill(message = '') {
  clearTimeout(loadingTimer);
  cancelAnimationFrame(transition);
  ready = false;
  viewer?.remove();
  viewer = null;
  orbit.disabled = false;
  orbit.textContent = 'Orbit in 3D';
  reset.hidden = true;
  poster.hidden = false;
  status.textContent = message;
  status.className = message ? 'viewer-error' : 'sr';
}
orbit.addEventListener('click', async () => {
  if (ready) { showStill(); return; }
  orbit.disabled = true;
  orbit.textContent = 'Loading 3D…';
  status.className = 'sr';
  status.textContent = 'Loading the animated rover model.';
  try {
    await import('./assets/model-viewer.min.js');
    viewer = document.createElement('model-viewer');
    viewer.setAttribute('alt','Interactive Kestrel R2 cargo rover. Drag to orbit and scroll or pinch to zoom.');
    viewer.setAttribute('camera-controls','');
    viewer.setAttribute('animation-name','Animation');
    viewer.setAttribute('touch-action','pan-y');
    viewer.setAttribute('camera-orbit',homeOrbit);
    viewer.setAttribute('camera-target','0m 0.94m 0m');
    viewer.setAttribute('field-of-view','29deg');
    viewer.setAttribute('min-camera-orbit','auto 5deg 1.2m');
    viewer.setAttribute('max-camera-orbit','auto 165deg 10m');
    viewer.setAttribute('shadow-intensity','.8');
    viewer.setAttribute('interaction-prompt','none');
    viewer.setAttribute('loading','eager');
    viewer.setAttribute('poster',poster.src);
    viewer.addEventListener('load', () => {
      clearTimeout(loadingTimer);
      ready = true;
      viewer.pause();
      setPose(false);
      poster.hidden = true;
      orbit.disabled = false;
      orbit.textContent = 'Show render';
      reset.hidden = false;
      status.textContent = '3D view ready. Drag to rotate, pinch or scroll to zoom.';
    }, {once:true});
    viewer.addEventListener('error', () => showStill('3D is unavailable. The rendered stages are still interactive.'), {once:true});
    loadingTimer = setTimeout(() => showStill('3D took too long to load. Try again or explore the rendered stages.'), 90000);
    viewer.src = 'assets/kestrel-r2.glb';
    viewport.insertBefore(viewer,viewport.querySelector('.viewer-actions'));
  } catch {
    showStill('3D is unavailable. You can explore every stage in the rendered view.');
  }
});
reset.addEventListener('click', () => {
  if (!ready) return;
  viewer.cameraOrbit = homeOrbit;
  viewer.cameraTarget = '0m 0.94m 0m';
  viewer.fieldOfView = '29deg';
  viewer.jumpCameraToGoal();
});
