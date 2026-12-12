/* Reflexos e respingos breves, ancorados aos objetos da bancada. */
(() => {
  'use strict';
  const scene = document.getElementById('bar-scene');
  const layer = scene.querySelector('.bench-effects');
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  const bursts = new Map();

  // Cada trajetória indica deslocamento lateral, altura, queda e tamanho em pixels.
  const effects = {
    ice: [
      {shape:'chip', delay:325, duration:480, paths:[[-29,-13,14,4.4],[-16,-24,13,3.2],[-6,-12,8,2.8],[10,-21,12,4.8],[23,-14,16,3.6],[31,-9,14,2.6]]},
      {shape:'glint', delay:380, duration:470, paths:[[-18,-13,-18,11],[18,-18,-25,8]]},
      {shape:'mist', delay:350, duration:690, paths:[[-14,-10,-20,24],[15,-8,-17,20]]}
    ],
    splash: [
      {shape:'drop', delay:0, duration:425, paths:[[-25,-12,10,3.6],[-15,-21,13,3.1],[-4,-15,9,2.3],[8,-20,14,3.6],[22,-13,12,3],[29,-6,15,2.2]]},
      {shape:'glint', delay:65, duration:390, paths:[[5,-6,-13,8]]}
    ],
    garnish: [
      {shape:'glint', delay:15, duration:610, paths:[[-24,-13,-23,11],[2,-22,-31,12],[21,-7,-18,9]]},
      {shape:'drop', delay:38, duration:480, paths:[[-20,-13,-8,2.6],[-8,-19,-11,2],[13,-12,-5,2.5],[26,-11,-8,2]]}
    ],
    measure: [
      {shape:'glint', delay:0, duration:520, paths:[[-19,-9,-16,9],[2,-13,-22,11],[16,-7,-14,7]]},
      {shape:'drop', delay:30, duration:400, paths:[[-13,-13,-9,2.3],[13,-12,-9,2.3]]}
    ],
    chill: [
      {shape:'mist', delay:0, duration:820, paths:[[-21,-9,-24,27],[7,-8,-26,31],[24,-4,-18,21]]},
      {shape:'glint', delay:75, duration:540, paths:[[-21,-7,-18,9],[19,-12,-19,8]]}
    ]
  };
  const garnishColors = {
    'lime-wedge':'#cddd82', leaf:'#bad69b', cherry:'#e78e99', strawberry:'#f2a0ad',
    'berry-foam':'#edb6cb', salt:'#eeeadd', 'bitter-drop':'#e4b17c'
  };

  function remove(burst) {
    clearTimeout(bursts.get(burst));
    bursts.delete(burst);
    burst.remove();
  }

  function clear() {
    for (const burst of bursts.keys()) remove(burst);
  }

  function play(target, kind, point, color, intensity = 1) {
    if (reducedMotion.matches || document.hidden || !point || !target?.isConnected) return;
    const sceneBox = scene.getBoundingClientRect();
    const objectBox = target.getBoundingClientRect();
    if (!sceneBox.width || !objectBox.width) return;

    const scale = Math.max(.62, Math.min(1.25, objectBox.width / 120)) * intensity;
    const burst = document.createElement('span');
    burst.className = 'bench-burst';
    burst.dataset.effect = kind;
    burst.style.left = point.x - sceneBox.left + 'px';
    burst.style.top = point.y - sceneBox.top + 'px';
    burst.style.setProperty('--spark-color', color);

    let lifetime = 0;
    for (const {shape, delay, duration, paths} of effects[kind]) {
      for (const [index, [x, lift, fall, size]] of paths.entries()) {
        const particle = document.createElement('i');
        const start = delay + index * 39;
        particle.className = 'bench-particle ' + shape;
        particle.style.cssText = `--spark-x:${x*scale}px;--spark-lift:${lift*scale}px;--spark-fall:${fall*scale}px;--spark-size:${size*scale}px;--spark-delay:${start}ms;--spark-duration:${duration}ms`;
        burst.append(particle);
        lifetime = Math.max(lifetime, start + duration);
      }
    }
    if (bursts.size >= 4) remove(bursts.keys().next().value);
    layer.append(burst);
    bursts.set(burst, setTimeout(() => remove(burst), lifetime + 50));
  }

  function svgPoint(element, x, y) {
    const matrix = element?.getScreenCTM();
    return matrix ? new DOMPoint(x, y).matrixTransform(matrix) : null;
  }

  function garnishPoint(glass, id) {
    const image = glass.querySelector(`[data-glass-garnish="${CSS.escape(id)}"] image`);
    const art = BAR_RASTER.garnishes[id];
    if (!image || !art) return BarGlassware.rimPoint(glass);
    const [left, top, right, bottom] = art.bounds;
    const x = image.x.baseVal.value + image.width.baseVal.value * (left + right) / (2 * art.width);
    const y = image.y.baseVal.value + image.height.baseVal.value * (top + bottom) / (2 * art.height);
    return svgPoint(image, x, y);
  }

  window.BarParticles = {
    ice(target, point, large) {
      play(target, 'ice', point, '#c1e7ef', large ? 1.12 : 1);
    },
    splash(target, color) {
      play(target, 'splash', BarGlassware.rimPoint(target), color);
    },
    garnish(glass, id) {
      play(glass, 'garnish', garnishPoint(glass, id), garnishColors[id] || '#f4d398');
    },
    measure(jigger) {
      const opening = jigger.querySelector('clipPath ellipse');
      if (!opening) return;
      const point = svgPoint(opening, opening.cx.baseVal.value, opening.cy.baseVal.value);
      play(jigger, 'measure', point, '#ffdc9a');
    },
    chill(glass) {
      play(glass, 'chill', BarGlassware.rimPoint(glass), '#cde9df');
    },
    clear
  };

  reducedMotion.addEventListener('change', clear);
  window.addEventListener('resize', clear);
})();
