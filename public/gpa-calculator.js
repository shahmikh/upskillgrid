// GPA calculator on the unweighted 4.0 scale (plus and minus grades) with a percentage converter.
(function () {
  var root = document.getElementById('gpacalc');
  if (!root) return;
  var G = [['A+', 4.0], ['A', 4.0], ['A-', 3.7], ['B+', 3.3], ['B', 3.0], ['B-', 2.7], ['C+', 2.3], ['C', 2.0], ['C-', 1.7], ['D+', 1.3], ['D', 1.0], ['D-', 0.7], ['F', 0.0]];
  var P = [[97, 'A+'], [93, 'A'], [90, 'A-'], [87, 'B+'], [83, 'B'], [80, 'B-'], [77, 'C+'], [73, 'C'], [70, 'C-'], [67, 'D+'], [63, 'D'], [60, 'D-'], [0, 'F']];
  var list = root.querySelector('.gp-rows'), out = root.querySelector('.gp-total'), info = root.querySelector('.gp-break');
  function addRow(g, c) {
    var row = document.createElement('div');
    row.className = 'gp-row';
    row.innerHTML = '<select class="gp-g" aria-label="Letter grade">' + G.map(function (x) { return '<option value="' + x[1] + '"' + (x[0] === g ? ' selected' : '') + '>' + x[0] + ' (' + x[1].toFixed(1) + ')</option>'; }).join('') + '</select>' +
      '<label class="gp-c">Credits <input type="number" min="0" max="10" step="0.5" value="' + c + '"></label>' +
      '<button type="button" class="uc-del" aria-label="Remove this course">×</button>';
    row.querySelectorAll('select,input').forEach(function (e) { e.addEventListener('input', calc); });
    row.querySelector('.uc-del').addEventListener('click', function () { row.remove(); calc(); });
    list.appendChild(row);
  }
  function calc() {
    var qp = 0, cr = 0;
    list.querySelectorAll('.gp-row').forEach(function (r) {
      var p = +r.querySelector('.gp-g').value, c = +r.querySelector('input').value || 0;
      qp += p * c; cr += c;
    });
    out.textContent = cr ? (qp / cr).toFixed(2) : '-';
    info.textContent = cr ? (qp.toFixed(1) + ' quality points ÷ ' + cr + ' credits') : 'Add credit hours to see your GPA';
  }
  root.querySelector('.gp-add').addEventListener('click', function () { addRow('B', 3); calc(); });
  [['A', 4], ['B+', 3], ['A-', 3], ['B', 3]].forEach(function (x) { addRow(x[0], x[1]); });
  calc();
  var pin = root.querySelector('#gp-pct'), pout = root.querySelector('.gp-pct-out');
  function conv() {
    var v = parseFloat(pin.value);
    if (isNaN(v) || v < 0 || v > 100) { pout.textContent = 'Enter 0 to 100'; return; }
    var L = P.find(function (x) { return v >= x[0]; })[1];
    var pts = G.find(function (x) { return x[0] === L; })[1];
    pout.textContent = L + ' = ' + pts.toFixed(1);
  }
  pin.addEventListener('input', conv); conv();
})();
