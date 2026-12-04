/* Resume Builder: form state -> live preview -> save / download. */
(function () {
  'use strict';
  var CFG = window.BUILDER;
  var R = JSON.parse(document.getElementById('initial').textContent);
  var rid = CFG.id, dirty = false;
  var formCol = document.getElementById('form-col'), paper = document.getElementById('paper');
  var tplSel = document.getElementById('r-template'), titleIn = document.getElementById('r-title');

  var SECTIONS = {
    experiences: { title: 'Experience', icon: 'briefcase', one: 'Experience',
      fields: [['position', 'Job title'], ['company', 'Company'], ['start_date', 'Start date'], ['end_date', 'End date']],
      text: [['description', 'Role overview']],
      lists: [['responsibilities', 'Responsibilities (one per line)'], ['achievements', 'Achievements (one per line)']] },
    projects: { title: 'Projects', icon: 'laptop-code', one: 'Project',
      fields: [['name', 'Project name'], ['technologies', 'Technologies used'], ['link', 'Link (optional)']],
      text: [['description', 'Project overview']],
      lists: [['responsibilities', 'What you did (one per line)'], ['achievements', 'Results (one per line)']] },
    education: { title: 'Education', icon: 'graduation-cap', one: 'Education',
      fields: [['school', 'School / College'], ['degree', 'Degree'], ['field', 'Field of study'], ['graduation_date', 'Graduation date'], ['gpa', 'GPA / CGPA']],
      text: [], lists: [['achievements', 'Achievements (one per line)']] }
  };
  var SKILLS = [['technical', 'Technical skills'], ['tools', 'Tools & technologies'], ['soft', 'Soft skills'], ['languages', 'Languages']];
  var PERSONAL = [['full_name', 'Full name', 'text'], ['email', 'Email', 'email'], ['phone', 'Phone', 'text'],
                  ['location', 'Location', 'text'], ['linkedin', 'LinkedIn', 'text'], ['portfolio', 'Portfolio / GitHub', 'text']];

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]; }); }
  function lines(v) { return (v || []).map(function (x) { return String(x).trim(); }).filter(Boolean); }
  function blank(sec) {
    var o = {}; SECTIONS[sec].fields.concat(SECTIONS[sec].text).forEach(function (f) { o[f[0]] = ''; });
    SECTIONS[sec].lists.forEach(function (f) { o[f[0]] = []; }); return o;
  }

  // ---------- build the form ----------
  function input(path, label, val, type, kind) {
    return '<div><label>' + esc(label) + '</label><input type="' + (type || 'text') + '" maxlength="300" data-path="' + path + '" value="' + esc(val) + '"></div>';
  }
  function area(path, label, val, kind, rows, ph) {
    return '<label>' + esc(label) + '</label><textarea rows="' + (rows || 3) + '" style="min-height:0" data-path="' + path + '"' + (kind ? ' data-kind="' + kind + '"' : '') +
      (ph ? ' placeholder="' + esc(ph) + '"' : '') + '>' + esc(val) + '</textarea>';
  }
  function entry(sec, i, item) {
    var S = SECTIONS[sec], h = '<div class="entry"><div class="eh"><span>' + S.one + ' ' + (i + 1) + '</span>' +
      '<button type="button" class="btn danger small" data-act="del" data-sec="' + sec + '" data-i="' + i + '"><i class="fas fa-trash"></i></button></div><div class="f2">';
    S.fields.forEach(function (f) { h += input(sec + '.' + i + '.' + f[0], f[1], item[f[0]]); });
    h += '</div>';
    S.text.forEach(function (f) { h += area(sec + '.' + i + '.' + f[0], f[1], item[f[0]], '', 2); });
    S.lists.forEach(function (f) { h += area(sec + '.' + i + '.' + f[0], f[1], (item[f[0]] || []).join('\n'), 'list', 3); });
    return h + '</div>';
  }
  function section(sec) {
    var S = SECTIONS[sec], h = '<div class="card sect"><h3><i class="fas fa-' + S.icon + '"></i> ' + S.title + '</h3>';
    if (!R[sec].length) h += '<p class="muted" style="margin:.3rem 0 .6rem;font-size:.88rem">Nothing added yet.</p>';
    R[sec].forEach(function (it, i) { h += entry(sec, i, it); });
    return h + '<button type="button" class="btn ghost small" data-act="add" data-sec="' + sec + '"><i class="fas fa-plus"></i> Add ' + S.one.toLowerCase() + '</button></div>';
  }
  function buildForm() {
    var h = '<div class="card sect"><h3><i class="fas fa-user"></i> Personal information</h3><div class="f2">';
    PERSONAL.forEach(function (f) { h += input('personal.' + f[0], f[1], R.personal[f[0]], f[2]); });
    h += '</div></div><div class="card sect"><h3><i class="fas fa-align-left"></i> Professional summary</h3>' +
      area('summary', 'Two or three lines about you', R.summary, '', 4, 'Computer Science graduate with hands-on experience in...') + '</div>';
    h += section('experiences') + section('projects') + section('education');
    h += '<div class="card sect"><h3><i class="fas fa-tools"></i> Skills</h3><div class="f2">';
    SKILLS.forEach(function (f) { h += '<div>' + area('skills.' + f[0], f[1], (R.skills[f[0]] || []).join(', '), 'skill', 2, 'Python, SQL, Django') + '</div>'; });
    formCol.innerHTML = h + '</div></div>';
  }

  // ---------- state updates ----------
  function setPath(path, value, kind) {
    var p = path.split('.'), o = R;
    for (var i = 0; i < p.length - 1; i++) o = o[p[i]];
    var last = p[p.length - 1];
    o[last] = kind === 'list' ? value.split('\n') : kind === 'skill' ? value.split(/[,\n]/) : value;
  }
  formCol.addEventListener('input', function (e) {
    var el = e.target; if (!el.dataset.path) return;
    setPath(el.dataset.path, el.value, el.dataset.kind); dirty = true; preview();
  });
  formCol.addEventListener('click', function (e) {
    var b = e.target.closest('[data-act]'); if (!b) return;
    var sec = b.dataset.sec;
    if (b.dataset.act === 'add') { if (R[sec].length >= 10) return window.toast('You can add up to 10 entries here.', 'warning'); R[sec].push(blank(sec)); }
    else R[sec].splice(+b.dataset.i, 1);
    dirty = true; buildForm(); preview();
  });
  tplSel.addEventListener('change', function () { R.template = tplSel.value; dirty = true; preview(); });
  titleIn.addEventListener('input', function () { dirty = true; });

  // ---------- live preview (all user text is escaped) ----------
  function ul(items) { items = lines(items); return items.length ? '<ul>' + items.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' : ''; }
  function preview() {
    var P = R.personal, h = '', contact = [P.email, P.phone, P.location, P.linkedin, P.portfolio].filter(Boolean).map(esc).join(' &nbsp;|&nbsp; ');
    var any = P.full_name || contact || R.summary || R.experiences.length || R.projects.length || R.education.length;
    paper.className = 'paper t-' + R.template + (any ? '' : ' empty');
    if (!any) { paper.innerHTML = '<div><i class="fas fa-file-alt" style="font-size:2rem"></i><p>Start typing on the left and your resume appears here.</p></div>'; return; }
    h += '<h1>' + esc(P.full_name || 'Your Name') + '</h1>' + (contact ? '<div class="ct">' + contact + '</div>' : '');
    if (R.summary.trim()) h += '<h2>Summary</h2><div>' + esc(R.summary) + '</div>';
    var sk = SKILLS.filter(function (f) { return lines(R.skills[f[0]]).length; });
    if (sk.length) h += '<h2>Skills</h2>' + sk.map(function (f) { return '<div><b>' + esc(f[1].replace(' & technologies', '')) + ':</b> ' + lines(R.skills[f[0]]).map(esc).join(', ') + '</div>'; }).join('');
    var ex = R.experiences.filter(function (e) { return e.position || e.company; });
    if (ex.length) h += '<h2>Experience</h2>' + ex.map(function (e) {
      var when = [e.start_date, e.end_date].filter(Boolean).join(' - ');
      return '<div class="ln"><b>' + esc(e.position || e.company) + '</b>' + (e.position && e.company ? ' - <em>' + esc(e.company) + '</em>' : '') + (when ? ' <small>(' + esc(when) + ')</small>' : '') + '</div>' +
        (e.description ? '<div>' + esc(e.description) + '</div>' : '') + ul((e.responsibilities || []).concat(e.achievements || []));
    }).join('');
    var pr = R.projects.filter(function (p) { return p.name; });
    if (pr.length) h += '<h2>Projects</h2>' + pr.map(function (p) {
      return '<div class="ln"><b>' + esc(p.name) + '</b>' + (p.technologies ? ' - <em>' + esc(p.technologies) + '</em>' : '') + (p.link ? ' <small>(' + esc(p.link) + ')</small>' : '') + '</div>' +
        (p.description ? '<div>' + esc(p.description) + '</div>' : '') + ul((p.responsibilities || []).concat(p.achievements || []));
    }).join('');
    var ed = R.education.filter(function (e) { return e.school || e.degree; });
    if (ed.length) h += '<h2>Education</h2>' + ed.map(function (e) {
      var deg = [e.degree, e.field].filter(Boolean).join(', '), extra = [e.graduation_date, e.gpa].filter(Boolean).join(' - ');
      return '<div class="ln"><b>' + esc(e.school || deg) + '</b>' + (e.school && deg ? ' - <em>' + esc(deg) + '</em>' : '') + (extra ? ' <small>(' + esc(extra) + ')</small>' : '') + '</div>' + ul(e.achievements);
    }).join('');
    paper.innerHTML = h;
  }

  // ---------- save / download ----------
  function csrf() { return document.querySelector('#dl-form [name=csrfmiddlewaretoken]').value; }
  document.getElementById('b-save').onclick = function () {
    var btn = this; btn.disabled = true;
    fetch(CFG.saveUrl, { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf() },
      body: JSON.stringify({ id: rid, title: titleIn.value, data: R }) })
      .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (x) {
        if (!x.ok) return window.toast(x.j.error || 'Could not save.', 'error');
        rid = x.j.id; dirty = false; if (!titleIn.value) titleIn.value = x.j.title;
        history.replaceState(null, '', x.j.url); window.toast('Resume saved.', 'success');
      })
      .catch(function () { window.toast('Network error. Please try again.', 'error'); })
      .then(function () { btn.disabled = false; });
  };
  document.querySelectorAll('[data-dl]').forEach(function (b) {
    b.onclick = function () {
      var f = document.getElementById('dl-form');
      f.action = CFG.dlUrl[b.dataset.dl]; document.getElementById('dl-data').value = JSON.stringify(R); f.submit();
      window.toast('Preparing your ' + b.dataset.dl.toUpperCase() + '...', 'success');
    };
  });
  document.getElementById('load-sample').onclick = function () { return !dirty || confirm('Replace what you have typed with the sample?'); };
  window.addEventListener('beforeunload', function (e) { if (dirty) { e.preventDefault(); e.returnValue = ''; } });

  tplSel.value = R.template; buildForm(); preview();
})();
