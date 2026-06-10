(function () {
  const $ = (id) => document.getElementById(id);

  const state = {
    prescriptionContent: '',
    rulesContent: '',
    scanResult: null,
    filter: 'all',
    highlightedHerbs: new Set(),
    highlightedViolationIdx: null,
    lastClickedHerbIdx: null,
  };

  function readFileAsText(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = () => reject(reader.error);
      reader.readAsText(file, 'utf-8');
    });
  }

  async function loadExample(fileType) {
    const resp = await fetch(`/api/example/${fileType}`);
    const data = await resp.json();
    if (!resp.ok) {
      showError(fileType, data && data.error ? data.error.message : '载入内置示例失败');
      return;
    }
    if (fileType === 'prescription') {
      state.prescriptionContent = data.content;
      $('textarea-prescription').value = data.content;
      $('prescription-meta').textContent = `已载入内置示例：${data.filename}`;
      hideError('prescription');
    } else {
      state.rulesContent = data.content;
      $('textarea-rules').value = data.content;
      $('rules-meta').textContent = `已载入内置示例：${data.filename}`;
      hideError('rules');
    }
  }

  function showError(fileType, message) {
    const box = fileType === 'prescription' ? $('error-prescription') : $('error-rules');
    box.innerHTML = `<div class="err-line">解析错误</div>${escapeHtml(message)}`;
    box.hidden = false;
  }

  function hideError(fileType) {
    const box = fileType === 'prescription' ? $('error-prescription') : $('error-rules');
    box.hidden = true;
    box.innerHTML = '';
  }

  function escapeHtml(s) {
    const div = document.createElement('div');
    div.textContent = s;
    return div.innerHTML;
  }

  async function handleFileSelect(evt, fileType) {
    const file = evt.target.files[0];
    if (!file) return;
    try {
      const content = await readFileAsText(file);
      if (fileType === 'prescription') {
        state.prescriptionContent = content;
        $('textarea-prescription').value = content;
        $('prescription-meta').textContent = `已选择：${file.name}（${file.size} 字节）`;
        hideError('prescription');
      } else {
        state.rulesContent = content;
        $('textarea-rules').value = content;
        $('rules-meta').textContent = `已选择：${file.name}（${file.size} 字节）`;
        hideError('rules');
      }
    } catch (e) {
      showError(fileType, `读取文件失败：${e.message}`);
    }
    evt.target.value = '';
  }

  function syncTextareaFromUI(fileType) {
    if (fileType === 'prescription') {
      state.prescriptionContent = $('textarea-prescription').value;
    } else {
      state.rulesContent = $('textarea-rules').value;
    }
  }

  async function doScan() {
    syncTextareaFromUI('prescription');
    syncTextareaFromUI('rules');
    hideError('prescription');
    hideError('rules');

    const resp = await fetch('/api/scan', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        prescription_content: state.prescriptionContent,
        rules_content: state.rulesContent,
      }),
    });
    const data = await resp.json();
    if (!resp.ok || !data.ok) {
      const err = data.error || { message: '扫描失败' };
      if (err.file_type) {
        showError(err.file_type, err.message);
      } else {
        showError('prescription', err.message);
      }
      state.scanResult = null;
      $('result-panel').hidden = true;
      $('summary-bar').hidden = true;
      $('btn-export').disabled = true;
      return;
    }
    state.scanResult = data.data;
    state.highlightedHerbs.clear();
    state.highlightedViolationIdx = null;
    state.lastClickedHerbIdx = null;
    state.filter = 'all';
    document.querySelector('input[name="violation-filter"][value="all"]').checked = true;

    renderAll();
    $('result-panel').hidden = false;
    $('summary-bar').hidden = false;
    $('btn-export').disabled = false;
  }

  function renderAll() {
    if (!state.scanResult) return;
    renderStats();
    renderHerbOverview();
    renderViolations();
    renderOnlyInPrescription();
    renderOnlyInRules();
  }

  function renderStats() {
    const r = state.scanResult;
    $('stat-prescription').textContent = r.prescription_total;
    $('stat-rules').textContent = r.rules_total;
    $('stat-violations').textContent = r.violations_total;
  }

  function getHerbStatus(item) {
    const r = state.scanResult;
    const inViolationSet = new Set(r.herbs_in_violations);
    const onlyInPrescriptionSet = new Set(r.only_in_prescription.map((h) => h.name));
    if (inViolationSet.has(item.name)) {
      return 'violation';
    }
    if (onlyInPrescriptionSet.has(item.name)) {
      return 'missing';
    }
    return 'safe';
  }

  function countHerbVisibleViolations(item) {
    const r = state.scanResult;
    const k = herbKey(item.serial, item.name);
    const vs = r.herb_violations_map[k] || [];
    return vs.filter(isViolationVisible).length;
  }

  function countHerbTotalViolations(item) {
    const r = state.scanResult;
    const k = herbKey(item.serial, item.name);
    const vs = r.herb_violations_map[k] || [];
    return vs.length;
  }

  function renderHerbOverview() {
    const r = state.scanResult;
    const body = $('body-herb-overview');
    const list = r.prescription;

    $('count-herb-overview').textContent = list.length;

    if (list.length === 0) {
      body.innerHTML = `<div class="empty-state">处方为空。</div>`;
      return;
    }

    let totalHidden = 0;
    const selectedHerbs = Array.from(state.highlightedHerbs);
    selectedHerbs.forEach((k) => {
      const parts = k.split('|');
      const serial = parts[0];
      const name = parts.slice(1).join('|');
      const item = list.find((h) => h.serial === serial && h.name === name);
      if (item) {
        const total = countHerbTotalViolations(item);
        const visible = countHerbVisibleViolations(item);
        totalHidden += total - visible;
      }
    });

    const tipBox = $('overview-filter-tip');
    if (state.filter !== 'all' && selectedHerbs.length > 0 && totalHidden > 0) {
      tipBox.hidden = false;
      tipBox.textContent = `当前筛选下不可见 ${totalHidden} 条相关禁忌`;
    } else {
      tipBox.hidden = true;
      tipBox.textContent = '';
    }

    body.innerHTML = `<div class="herb-badges">${list
      .map((item, idx) => {
        const k = herbKey(item.serial, item.name);
        const status = getHerbStatus(item);
        const selected = state.highlightedHerbs.has(k);
        const total = countHerbTotalViolations(item);
        const badgeCount = total > 0 ? `<span class="badge-count">${total}</span>` : '';
        return `<button type="button" class="herb-badge ${status}${selected ? ' selected' : ''}"
          data-herb-key="${escapeHtml(k)}" data-herb-idx="${idx}" title="${escapeHtml(item.name)}">
          <span class="herb-badge-serial">${escapeHtml(item.serial)}</span>
          <span class="herb-badge-name">${escapeHtml(item.name)}</span>
          ${badgeCount}
        </button>`;
      })
      .join('')}</div>`;

    body.querySelectorAll('button.herb-badge').forEach((btn) => {
      btn.addEventListener('click', (e) => {
        const k = btn.getAttribute('data-herb-key');
        const idx = parseInt(btn.getAttribute('data-herb-idx'), 10);
        toggleHerbHighlight(k, idx, e.shiftKey);
      });
    });
  }

  function herbKey(serial, name) {
    return `${serial}|${name}`;
  }

  function isViolationVisible(v) {
    if (state.filter === 'all') return true;
    return v.rule_type === state.filter;
  }

  function renderViolations() {
    const r = state.scanResult;
    const body = $('body-violations');
    const visible = r.violations.filter(isViolationVisible);

    $('count-violations').textContent = visible.length;

    if (visible.length === 0) {
      if (state.filter === 'all') {
        body.innerHTML = `<div class="empty-state">未发现配伍禁忌。</div>`;
      } else {
        body.innerHTML = `<div class="empty-state">该筛选下无记录。</div>`;
      }
      return;
    }

    let html = `<table class="violation-table">
      <thead>
        <tr>
          <th>序号A</th><th>饮片A</th>
          <th>序号B</th><th>饮片B</th>
          <th>禁忌类型</th>
        </tr>
      </thead>
      <tbody>`;

    r.violations.forEach((v, idx) => {
      if (!isViolationVisible(v)) return;
      const keyA = herbKey(v.serial_a, v.herb_a);
      const keyB = herbKey(v.serial_b, v.herb_b);
      const hl =
        state.highlightedViolationIdx === idx ||
        state.highlightedHerbs.has(keyA) ||
        state.highlightedHerbs.has(keyB);
      const tagCls = v.rule_type === '十八反' ? 'shibafan' : 'shijiuwei';
      html += `<tr class="${hl ? 'highlighted' : ''}" data-violation-idx="${idx}">
        <td>${escapeHtml(v.serial_a)}</td>
        <td>${escapeHtml(v.herb_a)}</td>
        <td>${escapeHtml(v.serial_b)}</td>
        <td>${escapeHtml(v.herb_b)}</td>
        <td><span class="tag ${tagCls}">${escapeHtml(v.rule_type)}</span></td>
      </tr>`;
    });
    html += '</tbody></table>';
    body.innerHTML = html;

    body.querySelectorAll('tr[data-violation-idx]').forEach((tr) => {
      tr.addEventListener('click', () => {
        const idx = parseInt(tr.getAttribute('data-violation-idx'), 10);
        toggleViolationHighlight(idx);
      });
    });

    renderRelatedHerbs();
  }

  function renderRelatedHerbs() {
    const box = $('related-herbs');
    const container = $('related-violations');
    if (state.highlightedHerbs.size === 0) {
      box.hidden = true;
      container.innerHTML = '';
      return;
    }
    const r = state.scanResult;
    const relatedSet = new Set();
    state.highlightedHerbs.forEach((k) => {
      const vs = r.herb_violations_map[k] || [];
      vs.forEach((v) => relatedSet.add(JSON.stringify(v)));
    });
    const related = Array.from(relatedSet).map((s) => JSON.parse(s));
    if (related.length === 0) {
      box.hidden = true;
      container.innerHTML = '';
      return;
    }
    box.hidden = false;
    container.innerHTML = related
      .map(
        (v) =>
          `<div class="rv-item">[${escapeHtml(v.serial_a)}] ${escapeHtml(v.herb_a)} × [${escapeHtml(
            v.serial_b
          )}] ${escapeHtml(v.herb_b)} — ${escapeHtml(v.rule_type)}</div>`
      )
      .join('');
  }

  function renderOnlyInPrescription() {
    const r = state.scanResult;
    const list = r.only_in_prescription;
    const body = $('body-only-prescription');
    $('count-only-prescription').textContent = list.length;

    if (list.length === 0) {
      body.innerHTML = `<div class="empty-state">处方中所有饮片均已在规则表中收录。</div>`;
      return;
    }

    const inViolationSet = new Set(r.herbs_in_violations);

    body.innerHTML = `<ul class="herb-list">${list
      .map((item) => {
        const k = herbKey(item.serial, item.name);
        const hl = state.highlightedHerbs.has(k);
        const inV = inViolationSet.has(item.name) ? ' in-violation' : '';
        return `<li class="${hl ? 'highlighted' : ''}${inV}" data-herb-key="${escapeHtml(k)}">
          <span class="herb-serial">${escapeHtml(item.serial)}</span>
          <span>${escapeHtml(item.name)}</span>
        </li>`;
      })
      .join('')}</ul>`;

    body.querySelectorAll('li[data-herb-key]').forEach((li) => {
      li.addEventListener('click', () => {
        toggleHerbHighlight(li.getAttribute('data-herb-key'));
      });
    });
  }

  function renderOnlyInRules() {
    const r = state.scanResult;
    const list = r.only_in_rules;
    const body = $('body-only-rules');
    $('count-only-rules').textContent = list.length;

    if (list.length === 0) {
      body.innerHTML = `<div class="empty-state">规则表中所有饮片均已在处方中出现。</div>`;
      return;
    }

    body.innerHTML = `<ul class="herb-list">${list
      .map((item) => {
        const k = herbKey('', item.name);
        const hl = state.highlightedHerbs.has(k);
        return `<li class="${hl ? 'highlighted' : ''}" data-herb-name="${escapeHtml(item.name)}">
          <span>${escapeHtml(item.name)}</span>
        </li>`;
      })
      .join('')}</ul>`;

    body.querySelectorAll('li[data-herb-name]').forEach((li) => {
      li.addEventListener('click', () => {
        const name = li.getAttribute('data-herb-name');
        const key = herbKey('', name);
        toggleHerbHighlight(key);
      });
    });
  }

  function toggleHerbHighlight(key, idx, shiftPressed) {
    if (idx === undefined) idx = null;
    if (shiftPressed === undefined) shiftPressed = false;
    const list = state.scanResult.prescription;

    if (shiftPressed && state.lastClickedHerbIdx !== null && idx !== null) {
      const start = Math.min(state.lastClickedHerbIdx, idx);
      const end = Math.max(state.lastClickedHerbIdx, idx);
      const rangeKeys = [];
      for (let i = start; i <= end; i++) {
        const item = list[i];
        if (item) {
          rangeKeys.push(herbKey(item.serial, item.name));
        }
      }
      const allInRange = rangeKeys.every((k) => state.highlightedHerbs.has(k));
      rangeKeys.forEach((k) => {
        if (allInRange) {
          state.highlightedHerbs.delete(k);
        } else {
          state.highlightedHerbs.add(k);
        }
      });
    } else {
      if (state.highlightedHerbs.has(key)) {
        state.highlightedHerbs.delete(key);
      } else {
        state.highlightedHerbs.add(key);
      }
      state.lastClickedHerbIdx = idx;
    }

    if (state.highlightedHerbs.size === 0) {
      state.highlightedViolationIdx = null;
    }
    renderHerbOverview();
    renderViolations();
    renderOnlyInPrescription();
    renderOnlyInRules();
  }

  function toggleViolationHighlight(idx) {
    if (state.highlightedViolationIdx === idx) {
      state.highlightedViolationIdx = null;
      state.highlightedHerbs.clear();
      state.lastClickedHerbIdx = null;
    } else {
      state.highlightedViolationIdx = idx;
      const v = state.scanResult.violations[idx];
      state.highlightedHerbs.clear();
      state.highlightedHerbs.add(herbKey(v.serial_a, v.herb_a));
      state.highlightedHerbs.add(herbKey(v.serial_b, v.herb_b));
      const list = state.scanResult.prescription;
      const foundIdx = list.findIndex(
        (h) => h.serial === v.serial_a && h.name === v.herb_a
      );
      state.lastClickedHerbIdx = foundIdx >= 0 ? foundIdx : null;
    }
    renderAll();
  }

  function applyFilter(value) {
    state.filter = value;
    renderHerbOverview();
    renderViolations();
  }

  async function exportReport() {
    syncTextareaFromUI('prescription');
    syncTextareaFromUI('rules');
    const resp = await fetch('/api/report', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        prescription_content: state.prescriptionContent,
        rules_content: state.rulesContent,
      }),
    });
    if (!resp.ok) {
      let msg = '导出失败';
      try {
        const d = await resp.json();
        if (d && d.error) msg = d.error.message;
      } catch (e) {}
      alert(msg);
      return;
    }
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    const cd = resp.headers.get('Content-Disposition') || '';
    const m = cd.match(/filename="?([^"]+)"?/);
    a.download = m ? m[1] : 'scan_report.txt';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  function bindEvents() {
    $('btn-load-example-prescription').addEventListener('click', () => loadExample('prescription'));
    $('btn-load-example-rules').addEventListener('click', () => loadExample('rules'));
    $('file-prescription').addEventListener('change', (e) => handleFileSelect(e, 'prescription'));
    $('file-rules').addEventListener('change', (e) => handleFileSelect(e, 'rules'));
    $('btn-scan').addEventListener('click', doScan);
    $('btn-export').addEventListener('click', exportReport);
    document.querySelectorAll('input[name="violation-filter"]').forEach((el) => {
      el.addEventListener('change', () => applyFilter(el.value));
    });
    $('textarea-prescription').addEventListener('input', () => {
      state.prescriptionContent = $('textarea-prescription').value;
      hideError('prescription');
    });
    $('textarea-rules').addEventListener('input', () => {
      state.rulesContent = $('textarea-rules').value;
      hideError('rules');
    });
  }

  document.addEventListener('DOMContentLoaded', bindEvents);
})();
