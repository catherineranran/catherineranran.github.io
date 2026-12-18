// Falling trees, tulips, snowflakes and sparkles. Purely decorative: the layer is
// aria-hidden, ignores the pointer, sits behind the content, and animates only
// transform and opacity. Under prefers-reduced-motion the CSS holds them still.
(function () {
  var layer = document.getElementById('decor');
  if (!layer) return;

  var seed = 20261225;
  function rnd() { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; }
  function between(a, b) { return a + (b - a) * rnd(); }

  var kinds = [
    // img, count, width range (px), height/width ratio, opacity range
    { img: '/Merry-Christmas-2026/tree.svg',  n: 10, w: [16, 28], r: 1.3, o: [0.55, 0.85] },
    { img: '/assets/floating-tulip.svg',      n: 8,  w: [14, 20], r: 2.0, o: [0.6, 0.9] },
    { img: '/Merry-Christmas-2026/snowflake.svg', n: 9, w: [8, 14], r: 1, o: [0.35, 0.7] },
    { img: '/Merry-Christmas-2026/sparkle.svg',   n: 5, w: [7, 12], r: 1, o: [0.4, 0.8] }
  ];
  var small = window.matchMedia('(max-width: 720px)').matches;

  var items = [];
  kinds.forEach(function (k) {
    var n = small ? Math.ceil(k.n * 0.6) : k.n;
    for (var i = 0; i < n; i++) items.push(k);
  });

  var frag = document.createDocumentFragment();
  items.forEach(function (k, i) {
    var w = between(k.w[0], k.w[1]);
    var dur = between(18, 34);
    var el = document.createElement('div');
    el.className = 'fall';
    el.style.cssText =
      '--x:' + ((i * 37 + between(0, 9)) % 100).toFixed(1) + '%;' +
      '--dur:' + dur.toFixed(1) + 's;' +
      '--delay:' + (-between(0, dur)).toFixed(1) + 's;' +
      '--rest:' + between(4, 108).toFixed(1) + 'vh;';
    var g = document.createElement('i');
    g.style.cssText =
      '--img:url(' + k.img + ');' +
      '--w:' + w.toFixed(1) + 'px;--h:' + (w * k.r).toFixed(1) + 'px;' +
      '--o:' + between(k.o[0], k.o[1]).toFixed(2) + ';' +
      '--sway:' + between(3.5, 7).toFixed(1) + 's;' +
      '--drift:' + between(8, 22).toFixed(0) + 'px;' +
      '--tilt:' + between(6, 18).toFixed(0) + 'deg;';
    el.appendChild(g);
    frag.appendChild(el);
  });
  layer.appendChild(frag);
})();
