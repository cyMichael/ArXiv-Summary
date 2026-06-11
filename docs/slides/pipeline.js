/* Pipeline animation orchestrator.
   Seven stages:
     0: all nodes dim, no arrows drawn
     1: node 1 (PICK) activates
     2: particle travels 1→2, node 2 (FETCH) activates
     3: particle travels 2→3, node 3 (SUMMARIZE) activates
     4: particle travels 3→4, node 4 (SYNTHESIZE) activates
     5: particle travels 4→5, node 5 (RENDER) activates
     6: particle travels 5→6, node 6 (ARCHIVE) activates

   Driven by:
   - reveal.js arrow keys (when this slide is current we hijack RIGHT/LEFT)
   - on-screen buttons
*/

(function () {
  const pipeline = document.getElementById('pipeline-anim');
  if (!pipeline) return;

  const nodes = pipeline.querySelectorAll('.node');
  const particles = pipeline.querySelectorAll('.particle');
  const prevBtn = document.getElementById('pipeline-prev');
  const nextBtn = document.getElementById('pipeline-next');
  const stageLabel = document.getElementById('pipeline-stage-label');

  let stage = 0;
  const MAX_STAGE = 6;

  function setActiveNodes(s) {
    nodes.forEach((n, i) => {
      n.setAttribute('data-active', i < s ? 'true' : 'false');
    });
  }

  function pulseNode(idx) {
    const n = nodes[idx];
    if (!n) return;
    n.classList.remove('pulse');
    // force reflow to restart animation
    void n.offsetWidth;
    n.classList.add('pulse');
  }

  function fireParticle(idx) {
    const p = particles[idx];
    if (!p) return;
    p.classList.add('firing');
    const motion = p.querySelector('animateMotion');
    if (motion && typeof motion.beginElement === 'function') {
      try { motion.beginElement(); }
      catch (_) { /* SMIL not supported, skip */ }
    }
  }

  function resetParticles() {
    particles.forEach(p => p.classList.remove('firing'));
  }

  function render() {
    pipeline.setAttribute('data-stage', String(stage));
    if (stageLabel) stageLabel.textContent = `stage ${stage} / ${MAX_STAGE}`;
    if (prevBtn) prevBtn.disabled = stage === 0;
    if (nextBtn) nextBtn.disabled = stage === MAX_STAGE;
    setActiveNodes(stage);
  }

  function advance() {
    if (stage >= MAX_STAGE) return false;
    const wasStage = stage;
    stage += 1;
    if (wasStage >= 1 && stage >= 2) {
      // particle from previous box to the newly active one
      const particleIdx = wasStage - 1;
      fireParticle(particleIdx);
      // pulse the destination after the travel time
      setTimeout(() => pulseNode(stage - 1), 880);
    } else if (wasStage === 0 && stage === 1) {
      // first activation has no particle, just pulse PICK
      setTimeout(() => pulseNode(0), 50);
    }
    render();
    return true;
  }

  function regress() {
    if (stage <= 0) return false;
    stage -= 1;
    resetParticles();
    render();
    return true;
  }

  if (prevBtn) prevBtn.addEventListener('click', regress);
  if (nextBtn) nextBtn.addEventListener('click', advance);

  // hook into reveal.js: hijack arrow keys when this slide is current
  function isPipelineSlide() {
    const current = document.querySelector('.reveal section.present');
    return current && current.querySelector('#pipeline-anim');
  }

  document.addEventListener('keydown', (e) => {
    if (!isPipelineSlide()) return;
    if (e.key === 'ArrowRight' || e.key === ' ') {
      if (stage < MAX_STAGE) { e.preventDefault(); e.stopPropagation(); advance(); }
    } else if (e.key === 'ArrowLeft') {
      if (stage > 0) { e.preventDefault(); e.stopPropagation(); regress(); }
    }
  }, true);  // capture phase so we beat reveal.js' own handler

  // when the pipeline slide is entered, auto-reset to stage 0
  if (typeof Reveal !== 'undefined') {
    Reveal.on('slidechanged', () => {
      if (isPipelineSlide()) {
        stage = 0;
        resetParticles();
        render();
      }
    });
  }

  render();
})();
