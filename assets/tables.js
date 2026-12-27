const controls = document.querySelector('.controls');
const query = document.querySelector('#query');
const mode = document.querySelector('#mode');
const count = document.querySelector('#count');
const empty = document.querySelector('.empty');
const headings = document.querySelector('.column-labels');
const rows = [...document.querySelectorAll('.entry')];

function applyFilters() {
  const search = query.value.trim().toLowerCase();
  let visible = 0;
  for (const row of rows) {
    const matchesName = row.dataset.name.toLowerCase().includes(search);
    const matchesMode = mode.value === 'all' || row.dataset.mode === mode.value;
    row.hidden = !(matchesName && matchesMode);
    if (!row.hidden) visible += 1;
  }
  count.textContent = `${visible} of ${rows.length} demo tables`;
  headings.hidden = visible === 0;
  empty.hidden = visible !== 0;
}

query.addEventListener('input', applyFilters);
mode.addEventListener('change', applyFilters);
document.querySelector('#reset').addEventListener('click', () => {
  query.value = '';
  mode.value = 'all';
  applyFilters();
  query.focus();
});
applyFilters();
controls.hidden = false;
count.hidden = false;
