Chart.defaults.color = 'rgba(240, 246, 255, 0.55)';
Chart.defaults.font.family = "'Inter', sans-serif";

async function init() {
  const user = await checkAuth(); if (!user) return;
  setUserUI(user);
  loadData();
}

async function loadData() {
  const stats = await API.get('/orders/stats');
  const allOrders = await API.get('/orders');
  
  if (!stats || !allOrders) return;
  
  // Status Chart
  const statusLabels = stats.byStatus.map(s => s.status);
  const statusData = stats.byStatus.map(s => s.count);
  
  new Chart(document.getElementById('statusChart'), {
    type: 'doughnut',
    data: {
      labels: statusLabels,
      datasets: [{
        data: statusData,
        backgroundColor: ['#4f8ef7', '#10d9aa', '#a78bfa', '#f59e0b', '#ff4d6d', '#6c757d', '#20c997'],
        borderWidth: 0,
        hoverOffset: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: 'right', labels: { boxWidth: 12, font: { size: 11 } } }
      },
      cutout: '70%'
    }
  });
  
  // Risk Chart
  const activeOrders = allOrders.orders.filter(o => o.status !== 'Delivered');
  let riskLow = 0, riskMed = 0, riskHigh = 0, riskCrit = 0;
  
  activeOrders.forEach(o => {
    if (o.breach_probability >= 90) riskCrit++;
    else if (o.breach_probability >= 70) riskHigh++;
    else if (o.breach_probability >= 40) riskMed++;
    else riskLow++;
  });
  
  new Chart(document.getElementById('riskChart'), {
    type: 'bar',
    data: {
      labels: ['Low (<40%)', 'Medium (40-69%)', 'High (70-89%)', 'Critical (≥90%)'],
      datasets: [{
        label: 'Active Orders',
        data: [riskLow, riskMed, riskHigh, riskCrit],
        backgroundColor: ['rgba(16, 217, 170, 0.6)', 'rgba(245, 158, 11, 0.6)', 'rgba(255, 77, 109, 0.6)', 'rgba(255, 77, 109, 1)'],
        borderRadius: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: { beginAtZero: true, grid: { color: 'rgba(255, 255, 255, 0.05)' } },
        x: { grid: { display: false } }
      },
      plugins: { legend: { display: false } }
    }
  });
}

init();
