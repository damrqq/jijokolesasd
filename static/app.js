// Tab navigation
document.querySelectorAll('.nav-item').forEach(btn => {
  btn.addEventListener('click', () => {
    const tab = btn.dataset.tab;
    document.querySelectorAll('.nav-item').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('tab-' + tab).classList.add('active');
    if (tab === 'listings') loadListings();
    if (tab === 'filters') loadFilters();
  });
});

// ── Monitor control ────────────────────────────────────────────────────────────
const toggleBtn = document.getElementById('toggleBtn');
const statusDot = document.getElementById('statusDot');
const statusText = document.getElementById('statusText');

async function refreshStatus() {
  const r = await fetch('/api/monitor/status');
  const d = await r.json();
  setStatus(d.running);
}

function setStatus(running) {
  statusDot.classList.toggle('running', running);
  statusText.textContent = running ? 'Работает' : 'Остановлен';
  toggleBtn.textContent = running ? 'Остановить' : 'Запустить';
  toggleBtn.classList.toggle('stop', running);
}

toggleBtn.addEventListener('click', async () => {
  const running = statusDot.classList.contains('running');
  await fetch('/api/monitor/' + (running ? 'stop' : 'start'), { method: 'POST' });
  setTimeout(refreshStatus, 300);
});

document.getElementById('manualCheckBtn').addEventListener('click', async () => {
  await fetch('/api/monitor/check', { method: 'POST' });
  logMsg('Запущена ручная проверка...', 'info');
});

// ── Log ────────────────────────────────────────────────────────────────────────
const logBox = document.getElementById('logBox');

async function refreshLog() {
  const r = await fetch('/api/log');
  const entries = await r.json();
  document.getElementById('logCount').textContent = entries.length;
  if (!entries.length) return;
  const atBottom = logBox.scrollHeight - logBox.scrollTop - logBox.clientHeight < 40;
  logBox.innerHTML = entries.map(e => `
    <div class="log-entry ${e.level || ''}">
      <span class="log-time">${e.time}</span>
      <span class="log-msg">${e.msg}</span>
    </div>
  `).join('');
  if (atBottom) logBox.scrollTop = logBox.scrollHeight;
}

function logMsg(msg, level = 'info') {
  const now = new Date();
  const time = now.toTimeString().slice(0, 8);
  const div = document.createElement('div');
  div.className = `log-entry ${level}`;
  div.innerHTML = `<span class="log-time">${time}</span><span class="log-msg">${msg}</span>`;
  if (logBox.querySelector('.log-empty')) logBox.innerHTML = '';
  logBox.appendChild(div);
  logBox.scrollTop = logBox.scrollHeight;
}

// ── Stats ──────────────────────────────────────────────────────────────────────
async function refreshStats() {
  const [cfgR, settR, lstR] = await Promise.all([
    fetch('/api/config'), fetch('/api/settings'), fetch('/api/listings')
  ]);
  const cfg = await cfgR.json();
  const sett = await settR.json();
  const lst = await lstR.json();

  const active = (cfg.filters || []).filter(f => f.enabled !== false).length;
  document.getElementById('statFilters').textContent = active;
  document.getElementById('statListings').textContent = lst.length;
  document.getElementById('statInterval').textContent = sett.interval + ' мин';
  document.getElementById('statBot').textContent = sett.token ? '✓ Настроен' : '✗ Нет токена';
}

// ── Filters ────────────────────────────────────────────────────────────────────
let currentConfig = { filters: [] };

async function loadFilters() {
  const r = await fetch('/api/config');
  currentConfig = await r.json();
  renderFilters();
}

function renderFilters() {
  const list = document.getElementById('filtersList');
  const filters = currentConfig.filters || [];
  if (!filters.length) {
    list.innerHTML = `<div class="empty-filters">
      <div style="font-size:36px;margin-bottom:12px">🔍</div>
      <p>Фильтров пока нет. Нажмите «Добавить фильтр».</p>
    </div>`;
    return;
  }
  list.innerHTML = filters.map((f, i) => {
    const tags = [];
    if (f.make) tags.push(f.make + (f.model ? ' ' + f.model : ''));
    if (f.year_from || f.year_to) tags.push((f.year_from || '?') + '–' + (f.year_to || '?'));
    if (f.price_from || f.price_to) {
      const fmt = n => n ? (n / 1000000).toFixed(1) + 'M ₸' : '—';
      tags.push(fmt(f.price_from) + ' → ' + fmt(f.price_to));
    }
    if (f.city) tags.push(cityLabel(f.city));

    const url = buildPreviewUrl(f);
    return `<div class="filter-card ${f.enabled === false ? 'disabled' : ''}">
      <div class="filter-status ${f.enabled !== false ? 'on' : 'off'}"></div>
      <div class="filter-info">
        <div class="filter-name">${f.name || 'Без названия'}</div>
        <div class="filter-tags">${tags.map(t => `<span class="tag">${t}</span>`).join('')}</div>
        <div class="filter-url"><a href="${url}" target="_blank">${url}</a></div>
      </div>
      <div class="filter-actions">
        <button class="btn-icon" onclick="toggleFilter(${i})" title="${f.enabled !== false ? 'Выключить' : 'Включить'}">
          <svg viewBox="0 0 24 24"><path d="${f.enabled !== false
            ? 'M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 14.5v-9l6 4.5-6 4.5z'
            : 'M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 14H9V8h2v8zm4 0h-2V8h2v8z'}"/></svg>
        </button>
        <button class="btn-icon" onclick="editFilter(${i})" title="Редактировать">
          <svg viewBox="0 0 24 24"><path d="M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04c.39-.39.39-1.02 0-1.41l-2.34-2.34c-.39-.39-1.02-.39-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z"/></svg>
        </button>
        <button class="btn-icon delete" onclick="deleteFilter(${i})" title="Удалить">
          <svg viewBox="0 0 24 24"><path d="M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z"/></svg>
        </button>
      </div>
    </div>`;
  }).join('');
}

function cityLabel(slug) {
  const map = { almaty:'Алматы', astana:'Астана', shymkent:'Шымкент', karaganda:'Караганда', aktobe:'Актобе', taraz:'Тараз', pavlodar:'Павлодар', oskemen:'Өскемен', semey:'Семей', atyrau:'Атырау' };
  return map[slug] || slug;
}

function buildPreviewUrl(f) {
  const base = 'https://kolesa.kz';
  const cityMap = { almaty:'almaty', astana:'astana', shymkent:'shymkent', karaganda:'karaganda', aktobe:'aktobe', taraz:'taraz', pavlodar:'pavlodar', oskemen:'ust-kamenogorsk', semey:'semey', atyrau:'atyrau' };
  const citySlug = f.city ? (cityMap[f.city] || f.city) : '';
  let path = '/auto/';
  if (f.make && f.model) path = `/auto/${f.make}/${f.model}/`;
  else if (f.make) path = `/auto/${f.make}/`;

  const params = [];
  if (f.year_from) params.push(`year[from]=${f.year_from}`);
  if (f.year_to) params.push(`year[to]=${f.year_to}`);
  if (f.price_from) params.push(`price[from]=${f.price_from}`);
  if (f.price_to) params.push(`price[to]=${f.price_to}`);

  const q = params.length ? '?' + params.join('&') : '';
  return citySlug ? `${base}/${citySlug}${path}${q}` : `${base}${path}${q}`;
}

async function toggleFilter(i) {
  currentConfig.filters[i].enabled = !(currentConfig.filters[i].enabled !== false);
  await fetch('/api/config', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(currentConfig) });
  renderFilters();
}

async function deleteFilter(i) {
  if (!confirm('Удалить фильтр «' + (currentConfig.filters[i].name || '') + '»?')) return;
  currentConfig.filters.splice(i, 1);
  await fetch('/api/config', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(currentConfig) });
  renderFilters();
}

function editFilter(i) {
  openModal(i);
}

document.getElementById('addFilterBtn').addEventListener('click', () => openModal(-1));

// ── Modal ──────────────────────────────────────────────────────────────────────
const modal = document.getElementById('filterModal');

function openModal(index) {
  document.getElementById('editIndex').value = index;
  const f = index >= 0 ? currentConfig.filters[index] : {};
  document.getElementById('modalTitle').textContent = index >= 0 ? 'Редактировать фильтр' : 'Новый фильтр';
  document.getElementById('fName').value = f.name || '';
  document.getElementById('fMake').value = f.make || '';
  document.getElementById('fModel').value = f.model || '';
  document.getElementById('fYearFrom').value = f.year_from || '';
  document.getElementById('fYearTo').value = f.year_to || '';
  document.getElementById('fPriceFrom').value = f.price_from || '';
  document.getElementById('fPriceTo').value = f.price_to || '';
  document.getElementById('fCity').value = f.city || '';
  document.getElementById('fEnabled').checked = f.enabled !== false;
  updatePreview();
  modal.classList.add('open');
}

['fMake','fModel','fYearFrom','fYearTo','fPriceFrom','fPriceTo','fCity'].forEach(id => {
  document.getElementById(id).addEventListener('input', updatePreview);
});
document.getElementById('fCity').addEventListener('change', updatePreview);

function updatePreview() {
  const f = getModalFilter();
  const url = buildPreviewUrl(f);
  document.getElementById('previewUrl').innerHTML = `🔗 <span>${url}</span>`;
}

function getModalFilter() {
  return {
    name: document.getElementById('fName').value,
    make: document.getElementById('fMake').value.trim().toLowerCase(),
    model: document.getElementById('fModel').value.trim().toLowerCase(),
    year_from: parseInt(document.getElementById('fYearFrom').value) || null,
    year_to: parseInt(document.getElementById('fYearTo').value) || null,
    price_from: parseInt(document.getElementById('fPriceFrom').value) || null,
    price_to: parseInt(document.getElementById('fPriceTo').value) || null,
    city: document.getElementById('fCity').value,
    enabled: document.getElementById('fEnabled').checked,
  };
}

function closeModal() { modal.classList.remove('open'); }
document.getElementById('modalClose').addEventListener('click', closeModal);
document.getElementById('cancelModal').addEventListener('click', closeModal);
modal.addEventListener('click', e => { if (e.target === modal) closeModal(); });

document.getElementById('saveFilter').addEventListener('click', async () => {
  const f = getModalFilter();
  if (!f.name) { alert('Введите название фильтра'); return; }
  const idx = parseInt(document.getElementById('editIndex').value);
  if (!currentConfig.filters) currentConfig.filters = [];
  if (idx >= 0) currentConfig.filters[idx] = f;
  else currentConfig.filters.push(f);
  await fetch('/api/config', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(currentConfig) });
  closeModal();
  renderFilters();
});

// ── Listings ───────────────────────────────────────────────────────────────────
async function loadListings() {
  const r = await fetch('/api/listings');
  const listings = await r.json();
  const grid = document.getElementById('listingsGrid');
  if (!listings.length) {
    grid.innerHTML = `<div class="empty-state"><div class="empty-icon">🚗</div><p>Объявлений пока нет.<br>Запустите мониторинг и дождитесь новых.</p></div>`;
    return;
  }
  grid.innerHTML = listings.map(l => `
    <div class="listing-card">
      ${l.image_url && l.image_url.startsWith('http')
        ? `<img class="listing-img" src="${l.image_url}" onerror="this.style.display='none'" alt="">`
        : `<div class="listing-img-placeholder">🚗</div>`}
      <div class="listing-body">
        <div class="listing-filter">${l.filter_name || ''}</div>
        <div class="listing-title">${l.title || 'Без названия'}</div>
        ${l.price ? `<div class="listing-price">${l.price}</div>` : ''}
        <div class="listing-meta">
          ${l.year ? `<span class="tag">📅 ${l.year}</span>` : ''}
          ${l.mileage ? `<span class="tag">🛣 ${l.mileage}</span>` : ''}
          ${l.city ? `<span class="tag">📍 ${l.city}</span>` : ''}
        </div>
        <div class="listing-time">🕐 ${l.found_at || ''}</div>
        <a class="listing-link" href="${l.url}" target="_blank">Открыть объявление →</a>
      </div>
    </div>
  `).join('');
}

document.getElementById('clearListingsBtn').addEventListener('click', async () => {
  if (!confirm('Очистить все найденные объявления?')) return;
  await fetch('/api/listings/clear', { method: 'POST' });
  loadListings();
});

// ── Settings ───────────────────────────────────────────────────────────────────
async function loadSettings() {
  const r = await fetch('/api/settings');
  const s = await r.json();
  document.getElementById('settingToken').value = s.token || '';
  document.getElementById('settingChatId').value = s.chat_id || '';
  document.getElementById('settingInterval').value = s.interval || 5;
}

document.getElementById('saveSettingsBtn').addEventListener('click', async () => {
  const data = {
    token: document.getElementById('settingToken').value,
    chat_id: document.getElementById('settingChatId').value,
    interval: parseInt(document.getElementById('settingInterval').value) || 5,
  };
  await fetch('/api/settings', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
  const msg = document.getElementById('saveMsg');
  msg.textContent = '✓ Настройки сохранены';
  setTimeout(() => msg.textContent = '', 3000);
  refreshStats();
});

// ── Init ───────────────────────────────────────────────────────────────────────
async function init() {
  await Promise.all([refreshStatus(), loadFilters(), loadSettings(), refreshStats(), refreshLog()]);
}

init();
setInterval(refreshStatus, 5000);
setInterval(refreshLog, 3000);
setInterval(refreshStats, 10000);
