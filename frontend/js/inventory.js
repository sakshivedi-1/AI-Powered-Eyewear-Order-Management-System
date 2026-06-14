let editId = null;
let isNew = false;

async function init() {
  const user = await checkAuth(); if (!user) return;
  setUserUI(user);
  loadInventory();
}

async function loadInventory() {
  const data = await API.get('/inventory');
  if (!data) return;
  const inv = data.inventory;
  renderSummary(inv);
  renderTable(inv);
}

function renderSummary(inv) {
  const total = inv.length;
  const inStock = inv.filter(i => i.quantity > i.reorder_threshold).length;
  const low = inv.filter(i => i.quantity > 0 && i.quantity <= i.reorder_threshold).length;
  const out = inv.filter(i => i.quantity === 0).length;
  document.getElementById('invSummary').innerHTML = `
    <div class="stat-card blue"><div class="stat-label">Total SKUs</div><div class="stat-value">${total}</div><div class="stat-icon">📦</div></div>
    <div class="stat-card teal"><div class="stat-label">In Stock</div><div class="stat-value">${inStock}</div><div class="stat-icon">✅</div></div>
    <div class="stat-card amber"><div class="stat-label">Low Stock</div><div class="stat-value">${low}</div><div class="stat-icon">⚠️</div></div>
    <div class="stat-card red"><div class="stat-label">Out of Stock</div><div class="stat-value">${out}</div><div class="stat-icon">❌</div></div>
  `;
}

function renderTable(inv) {
  const tbody = document.getElementById('invBody');
  if (!inv.length) { tbody.innerHTML = '<tr><td colspan="9"><div class="empty-state"><div class="icon">📦</div><p>No inventory items</p></div></td></tr>'; return; }
  tbody.innerHTML = inv.map(i => {
    const statusColor = i.quantity === 0 ? 'red' : i.quantity <= i.reorder_threshold ? 'amber' : 'teal';
    const statusLabel = i.quantity === 0 ? '❌ Out of Stock' : i.quantity <= i.reorder_threshold ? '⚠️ Low Stock' : '✅ In Stock';
    return `<tr>
      <td><strong>${i.lens_type}</strong></td>
      <td>${i.lens_index}</td>
      <td>${i.sph_from} to ${i.sph_to}</td>
      <td>${i.cyl_from} to ${i.cyl_to}</td>
      <td>${i.coating}</td>
      <td><strong style="color:${i.quantity<=i.reorder_threshold?'var(--amber)':'var(--text)'}">${i.quantity}</strong></td>
      <td>${i.reorder_threshold}</td>
      <td><span class="badge badge-${statusColor==='teal'?'delivered':statusColor==='amber'?'lab':'qcfail'}">${statusLabel}</span></td>
      <td><button class="btn btn-outline btn-sm" onclick="openEditModal(${JSON.stringify(i).replace(/"/g,'&quot;')})">Edit</button></td>
    </tr>`;
  }).join('');
}

async function doStockCheck() {
  const body = {
    lens_type: document.getElementById('chkType').value,
    lens_index: document.getElementById('chkIndex').value,
    sph: document.getElementById('chkSph').value,
    cyl: document.getElementById('chkCyl').value,
    coating: document.getElementById('chkCoating').value
  };
  const data = await API.post('/inventory/check', body);
  const el = document.getElementById('stockCheckResult');
  if (data && data.in_stock) {
    el.innerHTML = `<div class="stock-result in">✅ In Stock — ${data.item.quantity} unit(s) available (${data.item.lens_type} ${data.item.lens_index} ${data.item.coating})</div>`;
  } else {
    el.innerHTML = `<div class="stock-result out">⚠️ Not in stock — Lab order required for this combination</div>`;
  }
}

function openAddModal() {
  isNew = true; editId = null;
  document.getElementById('editModalTitle').textContent = 'Add New Stock';
  ['eLensType','eIndex','eCoating'].forEach(id => document.getElementById(id).selectedIndex = 0);
  ['eSphFrom','eSphTo','eCylFrom','eCylTo','eQty','eReorder'].forEach(id => document.getElementById(id).value = '');
  document.getElementById('eReorder').value = 5;
  document.getElementById('editModal').classList.add('open');
}

function openEditModal(item) {
  isNew = false; editId = item.id;
  document.getElementById('editModalTitle').textContent = 'Edit Stock';
  document.getElementById('eLensType').value = item.lens_type;
  document.getElementById('eIndex').value = item.lens_index;
  document.getElementById('eCoating').value = item.coating;
  document.getElementById('eSphFrom').value = item.sph_from;
  document.getElementById('eSphTo').value = item.sph_to;
  document.getElementById('eCylFrom').value = item.cyl_from;
  document.getElementById('eCylTo').value = item.cyl_to;
  document.getElementById('eQty').value = item.quantity;
  document.getElementById('eReorder').value = item.reorder_threshold;
  document.getElementById('editModal').classList.add('open');
}

function closeEditModal() { document.getElementById('editModal').classList.remove('open'); }

async function saveEdit() {
  const body = {
    lens_type: document.getElementById('eLensType').value,
    lens_index: document.getElementById('eIndex').value,
    coating: document.getElementById('eCoating').value,
    sph_from: parseFloat(document.getElementById('eSphFrom').value),
    sph_to: parseFloat(document.getElementById('eSphTo').value),
    cyl_from: parseFloat(document.getElementById('eCylFrom').value),
    cyl_to: parseFloat(document.getElementById('eCylTo').value),
    quantity: parseInt(document.getElementById('eQty').value),
    reorder_threshold: parseInt(document.getElementById('eReorder').value)
  };
  let data;
  if (isNew) data = await API.post('/inventory', body);
  else data = await API.patch(`/inventory/${editId}`, body);
  if (data) { toast('Inventory updated'); closeEditModal(); loadInventory(); }
  else toast('Save failed', 'error');
}

init();
