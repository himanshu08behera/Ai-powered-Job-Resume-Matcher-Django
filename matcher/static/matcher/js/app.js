/* Smart Resume AI - shared front-end behaviour */
(function () {
  'use strict';

  // ---- toast messages: auto-dismiss + close button
  document.querySelectorAll('.toasts .msg').forEach(function (m) {
    var close = function () { m.style.opacity = '0'; setTimeout(function () { m.remove(); }, 250); };
    var x = m.querySelector('.x'); if (x) x.onclick = close;
    setTimeout(close, m.classList.contains('error') ? 9000 : 5000);
  });
  window.toast = function (text, type) {
    var box = document.querySelector('.toasts');
    if (!box) { box = document.createElement('div'); box.className = 'toasts'; document.body.appendChild(box); }
    var m = document.createElement('div'); m.className = 'msg ' + (type || 'success'); m.setAttribute('role', 'status');
    var s = document.createElement('span'); s.textContent = text; m.appendChild(s);
    var b = document.createElement('button'); b.className = 'x'; b.type = 'button'; b.setAttribute('aria-label', 'Close'); b.textContent = '\u00d7';
    b.onclick = function () { m.remove(); }; m.appendChild(b); box.appendChild(m);
    setTimeout(function () { m.remove(); }, 4500);
  };

  // ---- mobile sidebar
  var sb = document.querySelector('.sidebar'), tg = document.getElementById('nav-toggle');
  if (sb && tg) {
    tg.onclick = function () { sb.classList.toggle('open'); };
    document.addEventListener('click', function (e) {
      if (sb.classList.contains('open') && !sb.contains(e.target) && e.target !== tg && !tg.contains(e.target)) sb.classList.remove('open');
    });
  }

  // ---- tab groups: <div class="tabs" data-group="x"> + <div class="pane" data-group="x" data-pane="id">
  document.querySelectorAll('.tabs[data-group]').forEach(function (bar) {
    var g = bar.dataset.group;
    bar.querySelectorAll('.tab').forEach(function (t) {
      t.setAttribute('role', 'button'); t.tabIndex = 0;
      var go = function () {
        bar.querySelectorAll('.tab').forEach(function (x) { x.classList.toggle('on', x === t); });
        document.querySelectorAll('.pane[data-group="' + g + '"]').forEach(function (p) { p.classList.toggle('on', p.dataset.pane === t.dataset.pane); });
      };
      t.onclick = go; t.onkeydown = function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } };
    });
  });

  // ---- drag & drop upload: <div class="dropzone"><input type=file>...<div class="fname"></div></div>
  document.querySelectorAll('.dropzone').forEach(function (dz) {
    var input = dz.querySelector('input[type=file]'), label = dz.querySelector('.fname');
    var show = function () { if (label) label.textContent = input.files.length ? '\u2713 ' + input.files[0].name : ''; };
    input.addEventListener('change', show);
    ['dragenter', 'dragover'].forEach(function (ev) { dz.addEventListener(ev, function () { dz.classList.add('drag'); }); });
    ['dragleave', 'drop'].forEach(function (ev) { dz.addEventListener(ev, function () { dz.classList.remove('drag'); }); });
  });

  // ---- loading overlay on slow forms: <form data-loading="Analyzing...">
  var ov = document.getElementById('overlay');
  document.querySelectorAll('form[data-loading]').forEach(function (f) {
    f.addEventListener('submit', function () {
      if (!f.checkValidity()) return;
      if (ov) { ov.querySelector('.ovtext').textContent = f.dataset.loading; ov.classList.add('show'); }
      f.querySelectorAll('button[type=submit]').forEach(function (b) { b.disabled = true; });
    });
  });
  window.addEventListener('pageshow', function (e) {
    if (!e.persisted) return;
    if (ov) ov.classList.remove('show');
    document.querySelectorAll('form[data-loading] button[type=submit]').forEach(function (b) { b.disabled = false; });
  });

  // ---- reveal on scroll
  var items = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && items.length) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); } });
    }, { threshold: .12 });
    items.forEach(function (i) { io.observe(i); });
  } else { items.forEach(function (i) { i.classList.add('in'); }); }
})();
