/* Autoplay: dispatch synthetic ArrowRight keydown on an interval.
   Using a key event (not Reveal.next) so the pipeline slide's stage
   stepper picks it up naturally — same path as a human pressing →. */

(function () {
  const INTERVAL_MS = 5000;
  const btn = document.getElementById('autoplay-btn');
  if (!btn) return;

  let timer = null;

  function tick() {
    document.dispatchEvent(new KeyboardEvent('keydown', {
      key: 'ArrowRight',
      code: 'ArrowRight',
      keyCode: 39,
      which: 39,
      bubbles: true,
      cancelable: true,
    }));
  }

  function start() {
    if (timer) return;
    timer = setInterval(tick, INTERVAL_MS);
    btn.classList.add('playing');
    btn.textContent = '⏸';
    btn.setAttribute('aria-label', 'Pause autoplay');
  }

  function stop() {
    if (timer) { clearInterval(timer); timer = null; }
    btn.classList.remove('playing');
    btn.textContent = '▶';
    btn.setAttribute('aria-label', 'Start autoplay');
  }

  btn.addEventListener('click', () => {
    if (timer) stop(); else start();
  });

  if (typeof Reveal !== 'undefined') {
    Reveal.on('slidechanged', () => {
      if (typeof Reveal.isLastSlide === 'function' && Reveal.isLastSlide()) {
        stop();
      }
    });
  }
})();
