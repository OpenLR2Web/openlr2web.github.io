(() => {
  const status = document.querySelector('#chart-status');
  const controls = document.querySelector('.chart-controls');
  const query = document.querySelector('#chart-query');
  const sort = document.querySelector('#chart-sort');
  const counts = document.querySelector('#level-counts');
  const tableWrap = document.querySelector('.chart-table-wrap');
  const rowsNode = document.querySelector('#chart-rows');
  const pagination = document.querySelector('.pagination');
  const pageStatus = document.querySelector('#page-status');
  const previous = document.querySelector('#previous-page');
  const next = document.querySelector('#next-page');
  const pageSize = 100;
  const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: 'base' });
  let charts = [];
  let page = 0;

  function valueText(value) {
    if (typeof value === 'string') return value;
    if (typeof value === 'number' || typeof value === 'boolean') return String(value);
    return '';
  }
  function rowsFrom(data) {
    if (Array.isArray(data)) return data;
    for (const key of ['data', 'courses', 'course', 'items']) {
      if (data && Array.isArray(data[key])) return data[key];
    }
    throw new Error('The table data does not contain a chart list.');
  }
  function chartFrom(row, index) {
    const item = row && typeof row === 'object' && !Array.isArray(row) ? row : {};
    const title = valueText(item.title) || valueText(item.name) || `Untitled chart ${index + 1}`;
    return {
      title,
      artist: valueText(item.artist) || valueText(item.song_artist),
      level: valueText(item.level) || valueText(item.lv) || '—',
      md5: valueText(item.md5) || '—',
      search: `${title} ${valueText(item.artist)} ${valueText(item.song_artist)} ${valueText(item.level)} ${valueText(item.lv)} ${valueText(item.md5)}`.toLocaleLowerCase()
    };
  }
  function cell(row, value, className) {
    const node = document.createElement('td');
    if (className) node.className = className;
    node.textContent = value || '—';
    row.append(node);
  }
  function visibleCharts() {
    const term = query.value.trim().toLocaleLowerCase();
    const result = charts.filter(chart => chart.search.includes(term));
    const key = sort.value;
    result.sort((a, b) => collator.compare(a[key], b[key]) || collator.compare(a.title, b.title));
    return result;
  }
  function render() {
    const filtered = visibleCharts();
    const pageCount = Math.max(1, Math.ceil(filtered.length / pageSize));
    page = Math.min(page, pageCount - 1);
    const fragment = document.createDocumentFragment();
    for (const chart of filtered.slice(page * pageSize, (page + 1) * pageSize)) {
      const row = document.createElement('tr');
      cell(row, chart.title);
      cell(row, chart.artist);
      cell(row, chart.level, 'chart-level');
      cell(row, chart.md5, 'chart-md5');
      fragment.append(row);
    }
    rowsNode.replaceChildren(fragment);
    const start = filtered.length ? page * pageSize + 1 : 0;
    const end = Math.min((page + 1) * pageSize, filtered.length);
    status.textContent = `${filtered.length} of ${charts.length} charts`;
    pageStatus.textContent = `${start}–${end} of ${filtered.length}`;
    previous.disabled = page === 0;
    next.disabled = page >= pageCount - 1;
    pagination.hidden = filtered.length <= pageSize;
    tableWrap.hidden = filtered.length === 0;
    if (!filtered.length) status.textContent = charts.length ? 'No charts match your search.' : 'This snapshot contains no chart rows.';
  }
  function renderLevelCounts() {
    const levels = new Map();
    for (const chart of charts) levels.set(chart.level, (levels.get(chart.level) || 0) + 1);
    const ordered = [...levels].sort((a, b) => collator.compare(a[0], b[0]));
    counts.textContent = ordered.length ? `Levels: ${ordered.map(([level, amount]) => `${level} (${amount})`).join(' · ')}` : '';
    counts.hidden = ordered.length === 0;
  }
  query.addEventListener('input', () => { page = 0; render(); });
  sort.addEventListener('change', () => { page = 0; render(); });
  previous.addEventListener('click', () => { page--; render(); });
  next.addEventListener('click', () => { page++; render(); });

  async function load() {
    try {
      const meta = document.querySelector('meta[name="bmstable"]');
      if (!meta || !meta.content) throw new Error('The standard table header reference is missing.');
      const headerUrl = new URL(meta.content, window.location.href);
      if (headerUrl.origin !== window.location.origin || !headerUrl.pathname.startsWith('/tables/')) throw new Error('The table header must be hosted with this site.');
      const headerResponse = await fetch(headerUrl, { credentials: 'same-origin' });
      if (!headerResponse.ok) throw new Error(`Header request failed (${headerResponse.status}).`);
      const header = await headerResponse.json();
      const dataRef = typeof header.data_url === 'string' ? header.data_url : header.dataUrl;
      if (typeof dataRef !== 'string' || !dataRef) throw new Error('The standard table header has no data_url.');
      const dataUrl = new URL(dataRef, headerUrl);
      const tableFolder = headerUrl.pathname.slice(0, headerUrl.pathname.lastIndexOf('/') + 1);
      if (dataUrl.origin !== window.location.origin || !dataUrl.pathname.startsWith(tableFolder)) throw new Error('The table data must be hosted beside its local header.');
      const dataResponse = await fetch(dataUrl, { credentials: 'same-origin' });
      if (!dataResponse.ok) throw new Error(`Chart metadata request failed (${dataResponse.status}).`);
      charts = rowsFrom(await dataResponse.json()).map(chartFrom);
      controls.hidden = false;
      renderLevelCounts();
      render();
    } catch (error) {
      status.textContent = `Table metadata could not be loaded: ${error.message}`;
    }
  }
  load();
})();
