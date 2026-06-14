let currentStep = 1;
let stockCheckResult = null;

async function init() {
  const user = await checkAuth(); if (!user) return;
  setUserUI(user);
}

function goStep(n) {
  if (n > currentStep && !validateStep(currentStep)) return;
  document.getElementById(`step${currentStep}`).style.display = 'none';
  document.getElementById(`step${currentStep}-indicator`).classList.remove('active');
  document.getElementById(`step${currentStep}-indicator`).classList.add('done');
  if (n < currentStep) {
    document.getElementById(`step${currentStep}-indicator`).classList.remove('done');
    document.getElementById(`step${n}-indicator`).classList.remove('done');
  }
  currentStep = n;
  document.getElementById(`step${n}`).style.display = 'block';
  document.getElementById(`step${n}-indicator`).classList.add('active');
  document.getElementById(`step${n}-indicator`).classList.remove('done');
  if (n === 3) triggerStockCheck();
  if (n === 4) buildReview();
}

function validateStep(s) {
  if (s === 1) {
    if (!document.getElementById('cName').value.trim()) { toast('Customer name is required', 'error'); return false; }
    if (!document.getElementById('cPhone').value.trim()) { toast('Phone is required', 'error'); return false; }
    if (!document.getElementById('cStore').value) { toast('Please select a store', 'error'); return false; }
  }
  return true;
}

let stockTimer;
function triggerStockCheck() {
  clearTimeout(stockTimer);
  stockTimer = setTimeout(doStockCheck, 500);
}

async function doStockCheck() {
  const body = {
    lens_type: document.getElementById('lType').value,
    lens_index: document.getElementById('lIndex').value,
    sph: document.getElementById('sphR').value || 0,
    cyl: document.getElementById('cylR').value || 0,
    coating: document.getElementById('lCoating').value
  };
  const data = await API.post('/inventory/check', body);
  stockCheckResult = data;
  const el = document.getElementById('stockStatus');
  if (data && data.in_stock) {
    el.innerHTML = `<div class="stock-result in">✅ <strong>In Stock!</strong> This lens is available in-house — order will be dispatched quickly. (${data.item.quantity} units available)</div>`;
  } else {
    el.innerHTML = `<div class="stock-result out">⚠️ <strong>Lab Order Required</strong> — This combination is not in stock. Will be sent to lab for processing.</div>`;
  }
}

function buildReview() {
  const v = (id) => document.getElementById(id).value || '—';
  document.getElementById('reviewContent').innerHTML = `
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
      <div>
        <div class="form-section-title">Customer</div>
        <table style="width:100%;font-size:13px"><tbody>
          <tr><td style="color:var(--text2);padding:4px 0;width:40%">Name</td><td><strong>${v('cName')}</strong></td></tr>
          <tr><td style="color:var(--text2);padding:4px 0">Phone</td><td>${v('cPhone')}</td></tr>
          <tr><td style="color:var(--text2);padding:4px 0">Store</td><td>${v('cStore')}</td></tr>
          <tr><td style="color:var(--text2);padding:4px 0">Priority</td><td><span class="priority-${v('cPriority')}">${v('cPriority').toUpperCase()}</span></td></tr>
          <tr><td style="color:var(--text2);padding:4px 0">Amount</td><td>₹${v('cAmount')}</td></tr>
        </tbody></table>
      </div>
      <div>
        <div class="form-section-title">Lens</div>
        <table style="width:100%;font-size:13px"><tbody>
          <tr><td style="color:var(--text2);padding:4px 0;width:40%">Type</td><td><strong>${v('lType')}</strong></td></tr>
          <tr><td style="color:var(--text2);padding:4px 0">Index</td><td>${v('lIndex')}</td></tr>
          <tr><td style="color:var(--text2);padding:4px 0">Coating</td><td>${v('lCoating')}</td></tr>
          <tr><td style="color:var(--text2);padding:4px 0">Frame</td><td>${v('fBrand')} ${v('fModel')}</td></tr>
        </tbody></table>
      </div>
    </div>
    <div style="margin-top:16px" class="form-section-title">Prescription</div>
    <table style="width:100%;font-size:13px;border-collapse:collapse">
      <thead><tr style="background:var(--bg3)"><th style="padding:8px;text-align:left">Eye</th><th style="padding:8px">SPH</th><th style="padding:8px">CYL</th><th style="padding:8px">AXIS</th><th style="padding:8px">ADD</th></tr></thead>
      <tbody>
        <tr><td style="padding:8px;font-weight:600">Right</td><td style="padding:8px;text-align:center">${v('sphR')}</td><td style="padding:8px;text-align:center">${v('cylR')}</td><td style="padding:8px;text-align:center">${v('axisR')}</td><td style="padding:8px;text-align:center">${v('addR')}</td></tr>
        <tr><td style="padding:8px;font-weight:600">Left</td><td style="padding:8px;text-align:center">${v('sphL')}</td><td style="padding:8px;text-align:center">${v('cylL')}</td><td style="padding:8px;text-align:center">${v('axisL')}</td><td style="padding:8px;text-align:center">${v('addL')}</td></tr>
      </tbody>
    </table>
  `;
  const sr = document.getElementById('stockReview');
  if (stockCheckResult && stockCheckResult.in_stock) {
    sr.innerHTML = `<div class="stock-result in">✅ <strong>In Stock</strong> — Will be dispatched immediately after placement.</div>`;
  } else {
    sr.innerHTML = `<div class="stock-result out">⚠️ <strong>Lab Order</strong> — Will be sent to lab. SLA: ${getSLA(document.getElementById('lType').value)} days.</div>`;
  }
}

function getSLA(lensType) {
  const map = { 'Single Vision':3,'Bifocal':5,'Progressive':7,'High Index':6,'Photochromic':5,'Blue Light':4 };
  return map[lensType] || 3;
}

async function submitOrder() {
  const btn = document.getElementById('submitBtn');
  btn.textContent = 'Placing order...'; btn.disabled = true;
  const body = {
    customer_name: document.getElementById('cName').value,
    customer_phone: document.getElementById('cPhone').value,
    customer_email: document.getElementById('cEmail').value,
    store_location: document.getElementById('cStore').value,
    sph_right: parseFloat(document.getElementById('sphR').value) || 0,
    cyl_right: parseFloat(document.getElementById('cylR').value) || 0,
    axis_right: parseInt(document.getElementById('axisR').value) || 0,
    add_right: parseFloat(document.getElementById('addR').value) || 0,
    sph_left: parseFloat(document.getElementById('sphL').value) || 0,
    cyl_left: parseFloat(document.getElementById('cylL').value) || 0,
    axis_left: parseInt(document.getElementById('axisL').value) || 0,
    add_left: parseFloat(document.getElementById('addL').value) || 0,
    pd: parseFloat(document.getElementById('pd').value) || 64,
    lens_type: document.getElementById('lType').value,
    lens_index: document.getElementById('lIndex').value,
    coating: document.getElementById('lCoating').value,
    frame_brand: document.getElementById('fBrand').value,
    frame_model: document.getElementById('fModel').value,
    frame_color: document.getElementById('fColor').value,
    priority: document.getElementById('cPriority').value,
    notes: document.getElementById('notes').value,
    total_amount: parseFloat(document.getElementById('cAmount').value) || 0
  };
  const data = await API.post('/orders', body);
  if (data && data.order) {
    toast(`Order ${data.order.id} placed! ${data.in_stock ? '✅ In Stock — fast dispatch.' : '⚠️ Lab order required.'}`);
    setTimeout(() => window.location.href = `order-detail.html?id=${data.order.id}`, 1500);
  } else {
    toast('Failed to place order', 'error');
    btn.textContent = '✓ Place Order'; btn.disabled = false;
  }
}

init();
