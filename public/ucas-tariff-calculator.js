// UCAS tariff points calculator: A Level, AS Level and IB HL/SL values from UCAS's tariff tables.
(function () {
  var root = document.getElementById('ucascalc');
  if (!root) return;
  var Q = {
    al: { name: 'A Level', grades: [['A*', 56], ['A', 48], ['B', 40], ['C', 32], ['D', 24], ['E', 16]] },
    as: { name: 'AS Level', grades: [['A', 20], ['B', 16], ['C', 12], ['D', 10], ['E', 6]] },
    hl: { name: 'IB Higher Level', grades: [['7', 56], ['6', 48], ['5', 32], ['4', 24], ['3', 12], ['2', 0], ['1', 0]] },
    sl: { name: 'IB Standard Level', grades: [['7', 28], ['6', 24], ['5', 16], ['4', 12], ['3', 6], ['2', 0], ['1', 0]] }
  };
  var list = root.querySelector('.uc-rows'), totalEl = root.querySelector('.uc-total'), breakEl = root.querySelector('.uc-break'), warnEl = root.querySelector('.uc-warn');
  function gradeOpts(q, sel) {
    return Q[q].grades.map(function (g) { return '<option value="' + g[1] + '"' + (g[0] === sel ? ' selected' : '') + '>' + g[0] + ' (' + g[1] + ' pts)</option>'; }).join('');
  }
  function addRow(q, g) {
    var row = document.createElement('div');
    row.className = 'uc-row';
    row.innerHTML = '<select class="uc-q" aria-label="Qualification">' + Object.keys(Q).map(function (k) { return '<option value="' + k + '"' + (k === q ? ' selected' : '') + '>' + Q[k].name + '</option>'; }).join('') + '</select>' +
      '<select class="uc-g" aria-label="Grade">' + gradeOpts(q, g) + '</select>' +
      '<button type="button" class="uc-del" aria-label="Remove this subject">×</button>';
    row.querySelector('.uc-q').addEventListener('change', function () { row.querySelector('.uc-g').innerHTML = gradeOpts(this.value, null); calc(); });
    row.querySelector('.uc-g').addEventListener('change', calc);
    row.querySelector('.uc-del').addEventListener('click', function () { row.remove(); calc(); });
    list.appendChild(row);
  }
  function calc() {
    var rows = list.querySelectorAll('.uc-row'), total = 0, parts = [];
    rows.forEach(function (r) {
      var q = r.querySelector('.uc-q').value, s = r.querySelector('.uc-g'), v = +s.value;
      total += v; parts.push(s.options[s.selectedIndex].text.split(' ')[0] + ' ' + (q === 'al' ? '' : Q[q].name.replace('IB ', '').replace(' Level', 'L').replace('Higher', 'H').replace('Standard', 'S') + ' ') + '= ' + v);
    });
    totalEl.textContent = rows.length ? total : '-';
    breakEl.textContent = parts.join(' · ');
    var has = {}; rows.forEach(function (r) { has[r.querySelector('.uc-q').value] = true; });
    warnEl.hidden = !(has.al && has.as);
  }
  root.querySelector('.uc-add').addEventListener('click', function () { addRow('al', 'B'); calc(); });
  [['al', 'A'], ['al', 'A'], ['al', 'B']].forEach(function (x) { addRow(x[0], x[1]); });
  calc();
})();
