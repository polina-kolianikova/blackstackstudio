import { mountMobilePortfolio } from './portfolio-mobile.js?v=selection20261215';

const element = document.getElementById('projects');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const language = document.documentElement.lang || 'ru';
const initialHash = location.hash;
const fallback = [...element.childNodes];
let instance;
let generation = 0;
let visitorMoved = false;

for (const event of ['wheel', 'touchstart', 'keydown']) {
  addEventListener(event, () => { visitorMoved = true; }, { once: true, passive: true });
}

function restorePosters() {
  instance?.destroy();
  instance = null;
  element.replaceChildren(...fallback);
}

async function mount() {
  const run = ++generation;
  restorePosters();
  if (reduced.matches) {
    instance = mountMobilePortfolio(element, { language });
  } else {
    try {
      const { BSSpiral } = await import('../spiral/spiral.js?v=selection20261215');
      if (run !== generation) return;
      instance = BSSpiral.mount(element, { language });
    } catch {
      if (run !== generation) return;
      instance = mountMobilePortfolio(element, { language });
    }
  }

  await instance.ready;
  if (run !== generation) return;
  if (!element.dataset.active && !element.querySelector('.portfolio-mobile__card')) {
    restorePosters();
  } else {
    instance.setLanguage(language);
  }

  if (!visitorMoved && initialHash && initialHash !== '#hero' && location.hash === initialHash) {
    let id;
    try { id = decodeURIComponent(initialHash.slice(1)); } catch { return; }
    document.getElementById(id)?.scrollIntoView({ behavior: 'instant' });
  }
}

reduced.addEventListener('change', mount);
mount();
