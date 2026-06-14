let currentOrderId = null;
let allOrders = [];

async function loadAll() {
  const user = await checkAuth();
  if (!user) return;
  setUserUI(user);
  document.getElementById('lastUpdated').textContent = 'Updated: ' + new Date().toLocaleTimeString();
  loadStats();
  loadOrders();
  loadAlerts();
}

async function loadStats() {
  const data = await API.get('/orders/stats');
  if (!data) return;
  document.getElementById('statActive').textContent = data.active;
  document.getElementById('statBreached').textContent = data.breached;
  document.getElementById('statAtRisk').textContent = data.atRisk;
  document.getElementById('statDelivered').textContent = data.deliveredToday;
}

async function loadOrders() {
  const params = new URLSearchParams();
  const s = document.getElementById('fStatus').value;
  const l = document.getElementById('fLens').value;
  const st = document.getElementById('fStore').value;
  const p = document.getElementById('fPriority').value;
  const q = document.getElementById('fSearch').value;
  if (s) params.set('status', s);
  if (l) params.set('lens_type', l);
  if (st) params.set('store', st);
  if (p) params.set('priority', p);
  if (q) params.set('search', q);

  const data = await API.get('/orders?' + params.toString());
  if (!data) return;
  allOrders = data.orders;
  renderOrders(allOrders);
  document.getElementById('totalCount').textContent = `Showing ${data.orders.length} of ${data.total} orders`;
}

function renderOrders(orders) {
  const tbody = document.getElementById('ordersBody');
  if (!orders.length) {
    tbody.innerHTML = '<tr><td colspan="9"><div class="empty-state"><div class="icon">📋</div><p>No orders found</p></div></td></tr>';
    return;
  }
  tbody.innerHTML = orders.map(o => `
    <tr>
      <td><a href="order-detail.html?id=${o.id}" style="color:var(--blue);font-weight:600">${o.id}</a></td>
      <td>
        <div style="font-weight:500">${o.customer_name}</div>
        <div style="font-size:11px;color:var(--text2)">${o.customer_phone}</div>
      </td>
      <td>
        <div>${o.lens_type}</div>
        <div style="font-size:11px;color:var(--text2)">${o.lens_index} · ${o.coating}</div>
      </td>
      <td style="font-size:12px;color:var(--text2)">${o.store_location}</td>
      <td>${statusBadge(o.status)}</td>
      <td>${slaBar(o)}</td>
      <td>${riskBadge(o.breach_probability)}</td>
      <td><span class="priority-${o.priority}">${o.priority.toUpperCase()}</span></td>
      <td>
        <div style="display:flex;gap:6px">
          <a href="order-detail.html?id=${o.id}" class="btn btn-outline btn-sm">View</a>
          <button class="btn btn-sm" style="background:rgba(79,142,247,.15);color:var(--blue);border:1px solid rgba(79,142,247,.3)" onclick="openStatusModal('${o.id}','${o.status}')">Update</button>
        </div>
      </td>
    </tr>
  `).join('');
}

async function loadAlerts() {
  const data = await API.get('/alerts?acknowledged=0');
  if (!data) return;
  const banner = document.getElementById('alertsBanner');
  const alertCount = document.getElementById('alertCount');
  alertCount.textContent = data.alerts.length;
  alertCount.style.display = data.alerts.length ? 'inline' : 'none';
  if (!data.alerts.length) { banner.innerHTML = ''; return; }
  const top3 = data.alerts.slice(0, 3);
  banner.innerHTML = top3.map(a => `
    <div class="alert-bar ${a.breach_probability >= 90 ? 'red' : 'amber'}">
      <span>${a.breach_probability >= 90 ? '🔴' : '🟠'}</span>
      <span><strong>${a.order_id}</strong> — ${a.message.substring(0, 100)}...</span>
      <button class="alert-bar-ack" onclick="ackAlert(${a.id}, this)">Acknowledge</button>
    </div>
  `).join('');
}

async function ackAlert(id, btn) {
  await API.post(`/alerts/${id}/acknowledge`, {});
  btn.closest('.alert-bar').remove();
  toast('Alert acknowledged');
}

function openStatusModal(id, currentStatus) {
  currentOrderId = id;
  document.getElementById('modalOrderId').textContent = id;
  document.getElementById('newStatus').value = currentStatus;
  document.getElementById('statusReason').value = '';
  document.getElementById('statusModal').classList.add('open');
}

function closeModal() {
  document.getElementById('statusModal').classList.remove('open');
  currentOrderId = null;
}

async function submitStatus() {
  const status = document.getElementById('newStatus').value;
  const reason = document.getElementById('statusReason').value;
  const data = await API.patch(`/orders/${currentOrderId}/status`, { status, reason });
  if (data && data.success) {
    toast(`Order ${currentOrderId} updated to "${status}"`);
    closeModal();
    loadAll();
  } else {
    toast('Update failed', 'error');
  }
}

function clearFilters() {
  ['fStatus','fLens','fStore','fPriority'].forEach(id => document.getElementById(id).value = '');
  document.getElementById('fSearch').value = '';
  loadOrders();
}

// Filter listeners
['fStatus','fLens','fStore','fPriority'].forEach(id => document.getElementById(id).addEventListener('change', loadOrders));
let searchTimer;
document.getElementById('fSearch').addEventListener('input', () => { clearTimeout(searchTimer); searchTimer = setTimeout(loadOrders, 350); });

// Alerts modal shortcut
document.getElementById('alertsNav').addEventListener('click', () => {
  document.getElementById('alertsBanner').scrollIntoView({ behavior: 'smooth' });
});

// Auto-refresh every 60s
setInterval(() => { loadStats(); loadOrders(); loadAlerts(); }, 60000);

loadAll();
