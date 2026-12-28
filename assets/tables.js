const controls = document.querySelector('.controls');
const query = document.querySelector('#query');
const mode = document.querySelector('#mode');
const category = document.querySelector('#category');
const classificationFilters = document.querySelector('.classification-filters');
const classificationToggles = [...document.querySelectorAll('.classification-filters input[type="checkbox"]')];
const count = document.querySelector('#count');
const empty = document.querySelector('.empty');
const emptyMessage = document.querySelector('#empty-message');
const headings = document.querySelector('.column-labels');
const list = document.querySelector('.entries');
let tables = [];

function classificationGroup(value) {
  if (value === 'Personal') return 'personal';
  if (value === 'Self-made Chart Only') return 'self-made';
  if (value === 'General') return 'general';
  if (value === 'Chart Event') return 'chart-event';
  if (value === 'BMS Event') return 'bms-event';
  return 'others';
}

function safeHttpUrl(value) {
  try {
    const url = new URL(value, window.location.href);
    if (url.protocol !== 'https:' && url.protocol !== 'http:') return null;
    return value.startsWith('/') && !value.startsWith('//') ? `${url.pathname}${url.search}${url.hash}` : url.href;
  } catch { return null; }
}
function addText(parent, tag, className, value) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.textContent = value;
  parent.append(node);
  return node;
}
function renderTable(table) {
  const row = document.createElement('li');
  row.className = 'entry';
  const displayName = table.displayName || `${table.symbol ? `[${table.symbol}] ` : ''}${table.name}${table.easyName ? ` (${table.easyName})` : ''}`;
  row.dataset.name = `${displayName} ${table.name} ${table.easyName || ''}`.toLocaleLowerCase();
  row.dataset.mode = table.mode;
  row.dataset.category = table.category;
  row.dataset.classification = classificationGroup(table.classification);
  const name = document.createElement('div'); name.className = 'entry-name';
  addText(name, 'h3', '', displayName);
  row.append(name);
  const preservation = document.createElement('div');
  addText(preservation, 'span', `mode ${table.mode}`, table.mode === 'archive' ? 'Archive' : 'Mirror');
  addText(preservation, 'span', 'cadence', table.supersededBy ? 'Legacy source' : table.mode === 'archive' ? 'One-time snapshot' : 'Weekly refresh');
  row.append(preservation);
  const status = document.createElement('div');
  const stale = table.status === 'available' && table.sourceStatus && table.sourceStatus !== 'available';
  const statusLabel = stale ? 'Last good snapshot' : table.status === 'available' ? (table.mode === 'archive' ? 'Archived snapshot' : 'Mirrored') : table.status === 'restricted' ? 'Source restricted' : table.status === 'unavailable' ? 'Source unavailable' : 'Original source';
  addText(status, 'span', `entry-status status-${table.status}`, statusLabel);
  if (table.lastError && (table.status !== 'available' || stale)) addText(status, 'span', 'cadence', table.lastError);
  if (table.classification) addText(status, 'span', 'cadence', table.classification);
  row.append(status);
  const action = document.createElement('div'); action.className = 'entry-action';
  function addLink(value,label) {
    const url=safeHttpUrl(value); if (!url) return false;
    const link=document.createElement('a'); link.className='button entry-link'; link.href=url; link.target='_blank'; link.rel='noopener noreferrer'; link.textContent=label; action.append(link); return true;
  }
  const localUrl=safeHttpUrl(table.useUrl);
  if (table.status === 'available' && localUrl?.startsWith('/tables/')) addLink(localUrl,table.mode === 'archive' ? 'Open Snapshot' : 'Open Mirror');
  if (!addLink(table.sourceUrl,'Open Source') && !action.children.length) action.textContent='Source link unavailable';
  row.append(action);
  return row;
}
function applyFilters() {
  const search = query.value.trim().toLocaleLowerCase();
  const shownClassifications = new Set(classificationToggles.filter(input => input.checked).map(input => input.value));
  let visible = 0;
  for (const row of list.children) {
    const matchesName = row.dataset.name.includes(search);
    const matchesMode = mode.value === 'all' || row.dataset.mode === mode.value;
    const matchesCategory = category.value === 'all' || row.dataset.category === category.value;
    const matchesClassification = shownClassifications.has(row.dataset.classification);
    row.hidden = !(matchesName && matchesMode && matchesCategory && matchesClassification);
    if (!row.hidden) visible++;
  }
  count.textContent = `${visible} of ${tables.length} tables`;
  headings.hidden = visible === 0;
  empty.hidden = visible !== 0;
  emptyMessage.textContent = shownClassifications.size === 0
    ? 'Select a classification to reveal tables.'
    : 'No tables match your filters.';
}
function setup(tablesData) {
  tables = tablesData;
  const categories = [...new Set(tables.map(t => t.category).filter(Boolean))].sort((a,b) => a.localeCompare(b));
  for (const value of categories) { const opt = document.createElement('option'); opt.value = value; opt.textContent = value; category.append(opt); }
  const fragment = document.createDocumentFragment();
  for (const table of tables) fragment.append(renderTable(table));
  list.replaceChildren(fragment);
  applyFilters(); controls.hidden = false; count.hidden = false;
  classificationFilters.hidden = false;
}
query.addEventListener('input', applyFilters);
mode.addEventListener('change', applyFilters);
category.addEventListener('change', applyFilters);
classificationToggles.forEach(input => input.addEventListener('change', applyFilters));
document.querySelector('#reset').addEventListener('click', () => {
  query.value = ''; mode.value = 'all'; category.value = 'all';
  classificationToggles.forEach(input => { input.checked = input.defaultChecked; });
  applyFilters(); query.focus();
});
fetch('/tables/catalog.json', {cache:'no-cache'})
  .then(response => { if (!response.ok) throw new Error(`Catalog request failed (${response.status})`); return response.json(); })
  .then(data => { if (data.schemaVersion !== 1 || !Array.isArray(data.tables)) throw new Error('Unsupported catalog format'); setup(data.tables); })
  .catch(error => { count.hidden = false; count.textContent = `Catalog could not be loaded: ${error.message}`; empty.hidden = false; headings.hidden = true; });
