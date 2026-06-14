// Shared API client + helpers
const API = {
  async get(path) {
    const r = await fetch('/api' + path, { credentials: 'include' });
    if (r.status === 401) { window.location.href = '/login.html'; return null; }
    return r.json();
  },
  async post(path, body) {
    const r = await fetch('/api' + path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), credentials: 'include' });
    if (r.status === 401) { window.location.href = '/login.html'; return null; }
    return r.json();
  },
  async patch(path, body) {
    const r = await fetch('/api' + path, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), credentials: 'include' });
    if (r.status === 401) { window.location.href = '/login.html'; return null; }
    return r.json();
  }
};

function statusBadge(s) {
  const map = {
    'Delivered': 'badge-delivered', 'Dispatch': 'badge-dispatch',
    'QC': 'badge-qc', 'QC Failed - Reorder': 'badge-qcfail',
    'Lab Processing': 'badge-lab', 'Order Placed': 'badge-placed', 'Stock Check': 'badge-stock'
  };
  return `<span class="badge ${map[s]||'badge-placed'}">${s}</span>`;
}

function riskBadge(p) {
  if (p >= 90) return `<span class="risk-badge risk-critical">🔴 ${p}%</span>`;
  if (p >= 70) return `<span class="risk-badge risk-high">🟠 ${p}%</span>`;
  if (p >= 40) return `<span class="risk-badge risk-med">🟡 ${p}%</span>`;
  return `<span class="risk-badge risk-low">🟢 ${p}%</span>`;
}

function slaBar(order) {
  if (order.status === 'Delivered') return '<span style="color:var(--teal);font-size:12px">✓ Delivered</span>';
  const now = Date.now();
  const created = new Date(order.created_at).getTime();
  const deadline = new Date(order.sla_deadline).getTime();
  const pct = Math.min(100, Math.round(((now - created) / (deadline - created)) * 100));
  const rem = Math.max(0, Math.round((deadline - now) / 3600000));
  const cls = pct >= 90 ? 'red' : pct >= 65 ? 'amber' : 'green';
  const label = rem === 0 ? '⚠ Breached' : rem < 24 ? `${rem}h left` : `${Math.ceil(rem/24)}d left`;
  return `<div class="sla-wrap"><div class="sla-bar-bg"><div class="sla-bar-fill ${cls}" style="width:${pct}%"></div></div><span class="sla-text ${cls}">${label}</span></div>`;
}

function timeAgo(dt) {
  const diff = Date.now() - new Date(dt).getTime();
  if (diff < 60000) return 'just now';
  if (diff < 3600000) return Math.round(diff/60000) + 'm ago';
  if (diff < 86400000) return Math.round(diff/3600000) + 'h ago';
  return Math.round(diff/86400000) + 'd ago';
}

function toast(msg, type = 'success') {
  const c = document.getElementById('toast-container') || (() => { const d = document.createElement('div'); d.id = 'toast-container'; document.body.appendChild(d); return d; })();
  const t = document.createElement('div');
  t.className = `toast ${type}`;
  t.innerHTML = `${type === 'success' ? '✅' : '❌'} ${msg}`;
  c.appendChild(t);
  setTimeout(() => t.remove(), 3500);
}

async function checkAuth() {
  const data = await fetch('/api/auth/me', { credentials: 'include' }).then(r => r.ok ? r.json() : null);
  if (!data) { window.location.href = '/login.html'; return null; }
  return data.user;
}

function setUserUI(user) {
  document.querySelectorAll('.user-name-display').forEach(el => el.textContent = user.full_name);
  document.querySelectorAll('.user-role-display').forEach(el => el.textContent = user.role);
  document.querySelectorAll('.user-avatar-display').forEach(el => el.textContent = user.full_name[0]);
}

async function logout() {
  await fetch('/api/auth/logout', { method: 'POST', credentials: 'include' });
  window.location.href = '/login.html';
}
