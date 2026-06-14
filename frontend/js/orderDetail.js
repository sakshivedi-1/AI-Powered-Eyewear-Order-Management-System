let orderId = new URLSearchParams(window.location.search).get('id');
let orderData = null;

async function init() {
  if (!orderId) { window.location.href = 'index.html'; return; }
  const user = await checkAuth(); if (!user) return;
  setUserUI(user);
  loadOrder();
}

async function loadOrder() {
  const data = await API.get(`/orders/${orderId}`);
  if (!data || !data.order) { document.getElementById('loadingState').textContent = 'Order not found'; return; }
  
  orderData = data.order;
  document.getElementById('loadingState').style.display = 'none';
  document.getElementById('orderContent').style.display = 'grid';
  
  // Header
  document.getElementById('pageTitle').textContent = `Order ${orderData.id}`;
  document.getElementById('headerBadge').innerHTML = statusBadge(orderData.status);
  
  // Trackers
  document.getElementById('slaTracker').innerHTML = slaBar(orderData);
  document.getElementById('riskTracker').innerHTML = riskBadge(orderData.breach_probability);
  
  // Customer & Lens
  document.getElementById('vName').textContent = orderData.customer_name;
  document.getElementById('vPhone').textContent = orderData.customer_phone;
  document.getElementById('vEmail').textContent = orderData.customer_email || '—';
  document.getElementById('vStore').textContent = orderData.store_location;
  document.getElementById('vPriority').innerHTML = `<span class="priority-${orderData.priority}">${orderData.priority.toUpperCase()}</span>`;
  
  document.getElementById('vLens').textContent = orderData.lens_type;
  document.getElementById('vCoat').textContent = `${orderData.lens_index} | ${orderData.coating}`;
  document.getElementById('vFrame').textContent = `${orderData.frame_brand || '—'} ${orderData.frame_model || ''} (${orderData.frame_color || '—'})`;
  document.getElementById('vStock').innerHTML = orderData.in_stock ? `<span style="color:var(--teal)">✅ In Stock</span>` : `<span style="color:var(--amber)">⚠️ Lab Order</span>`;
  document.getElementById('vAmount').textContent = `₹${orderData.total_amount}`;
  
  // RX
  document.getElementById('rxBody').innerHTML = `
    <tr><td style="padding:10px;font-weight:600">Right (OD)</td><td style="padding:10px;text-align:center">${orderData.sph_right}</td><td style="padding:10px;text-align:center">${orderData.cyl_right}</td><td style="padding:10px;text-align:center">${orderData.axis_right}</td><td style="padding:10px;text-align:center">${orderData.add_right}</td></tr>
    <tr><td style="padding:10px;font-weight:600">Left (OS)</td><td style="padding:10px;text-align:center">${orderData.sph_left}</td><td style="padding:10px;text-align:center">${orderData.cyl_left}</td><td style="padding:10px;text-align:center">${orderData.axis_left}</td><td style="padding:10px;text-align:center">${orderData.add_left}</td></tr>
  `;
  document.getElementById('vNotes').innerHTML = `<strong>Notes:</strong> ${orderData.notes || 'None'} <br><br> <strong>PD:</strong> ${orderData.pd}mm`;
  
  // Timeline
  renderTimeline(data.logs);
}

function renderTimeline(logs) {
  const steps = ['Order Placed','Stock Check','Lab Processing','QC','Dispatch','Delivered'];
  const failedLogs = logs.filter(l => l.new_status === 'QC Failed - Reorder');
  
  let html = '';
  const currentStepIdx = steps.indexOf(orderData.status);
  
  steps.forEach((step, idx) => {
    // Find log for this step
    const log = logs.slice().reverse().find(l => l.new_status === step);
    const isDone = idx < currentStepIdx || (idx === steps.length-1 && orderData.status === 'Delivered');
    const isCurrent = idx === currentStepIdx && orderData.status !== 'Delivered';
    
    let dotClass = isDone ? 'done' : isCurrent ? 'current' : 'pending';
    let dotContent = isDone ? '✓' : idx + 1;
    
    // Inject QC failure before QC if needed
    if (step === 'QC' && failedLogs.length > 0) {
      failedLogs.forEach(fLog => {
        html += `
        <div class="timeline-item">
          <div class="timeline-dot" style="background:rgba(255,77,109,.2);border-color:var(--red);color:var(--red)">✕</div>
          <div class="timeline-content">
            <div class="timeline-title" style="color:var(--red)">QC Failed</div>
            <div class="timeline-meta">${new Date(fLog.created_at).toLocaleString('en-IN')} by ${fLog.changed_by}</div>
            ${fLog.reason ? `<div class="timeline-reason" style="background:rgba(255,77,109,.1);color:var(--red)">Reason: ${fLog.reason}</div>` : ''}
          </div>
        </div>`;
      });
    }
    
    html += `
      <div class="timeline-item">
        <div class="timeline-dot ${dotClass}">${dotContent}</div>
        <div class="timeline-content">
          <div class="timeline-title" style="${isCurrent?'color:var(--blue)':''}">${step}</div>
          ${log ? `<div class="timeline-meta">${new Date(log.created_at).toLocaleString('en-IN')} by ${log.changed_by}</div>` : ''}
          ${log && log.reason ? `<div class="timeline-reason">${log.reason}</div>` : ''}
        </div>
      </div>
    `;
  });
  
  document.getElementById('timelineBody').innerHTML = html;
}

function openStatusModal() {
  document.getElementById('newStatus').value = orderData.status;
  document.getElementById('statusReason').value = '';
  document.getElementById('statusModal').classList.add('open');
}

function closeModal() { document.getElementById('statusModal').classList.remove('open'); }

async function submitStatus() {
  const status = document.getElementById('newStatus').value;
  const reason = document.getElementById('statusReason').value;
  
  if (['QC Failed - Reorder'].includes(status) && !reason) {
    toast('Reason is required for QC failures', 'error'); return;
  }
  
  const data = await API.patch(`/orders/${orderId}/status`, { status, reason });
  if (data && data.success) {
    toast('Status updated successfully');
    closeModal();
    loadOrder();
  } else {
    toast('Failed to update status', 'error');
  }
}

init();
