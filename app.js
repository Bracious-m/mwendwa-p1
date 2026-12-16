// ---------- LOAD ON PAGE READY ----------
window.onload = () => {
  loadDashboard();
  loadProducts();
  loadLowStock();
  loadWeekly();
};

// ---------- API HELPER ----------
async function api(url, method = 'GET', body = null) {
  const opts = { method, headers: { 'Content-Type': 'application/json' } };
  if (body) opts.body = JSON.stringify(body);
  const res = await fetch(url, opts);
  return res.json();
}

// ---------- TAB NAVIGATION ----------
document.querySelectorAll('.nav-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById(btn.dataset.tab).classList.add('active');
  });
});

// ---------- DASHBOARD ----------
async function loadDashboard() {
  const d = await api('/api/dashboard');
  document.getElementById('todaySales').textContent = d.today_sales.toLocaleString();
  document.getElementById('weekSales').textContent = d.week_sales.toLocaleString();
  document.getElementById('prodCount').textContent = d.product_count;
}

// ---------- PRODUCTS ----------
async function loadProducts() {
  const products = await api('/api/products');
  const options = products.map(p =>
    `<option value="${p.id}">${p.name} (stock: ${p.stock_quantity})</option>`
  ).join('');
  document.getElementById('saleProduct').innerHTML = options;
  document.getElementById('stockProduct').innerHTML = options;
}

async function addProduct() {
  const body = {
    name: document.getElementById('pName').value,
    category: document.getElementById('pCategory').value,
    unit: document.getElementById('pUnit').value,
    buying_price: Number(document.getElementById('pBuy').value),
    selling_price: Number(document.getElementById('pSell').value),
    stock_quantity: Number(document.getElementById('pStock').value)
  };
  const r = await api('/api/products', 'POST', body);
  document.getElementById('prodResult').textContent =
    r.success ? '✅ Product added' : '❌ Error';
  loadProducts();
  loadDashboard();
}

// ---------- SALES ----------
async function recordSale() {
  const body = {
    product_id: document.getElementById('saleProduct').value,
    quantity: Number(document.getElementById('saleQty').value),
    customer: document.getElementById('saleCustomer').value || 'Walk-in'
  };
  const r = await api('/api/sales', 'POST', body);
  document.getElementById('saleResult').textContent = r.success
    ? `✅ Sale: KES ${r.sale.total.toLocaleString()} | Stock left: ${r.new_stock}`
    : `❌ ${r.error}`;
  loadProducts();
  loadDashboard();
  loadWeekly();
  loadLowStock();
}

// ---------- STOCK IN ----------
async function stockIn() {
  const body = {
    product_id: document.getElementById('stockProduct').value,
    quantity: Number(document.getElementById('stockQty').value),
    note: document.getElementById('stockNote').value
  };
  const r = await api('/api/stock-in', 'POST', body);
  document.getElementById('stockResult').textContent =
    r.success ? '✅ Stock updated' : '❌ Error';
  loadProducts();
  loadLowStock();
}

// ---------- WEEKLY REPORT ----------
async function loadWeekly() {
  const data = await api('/api/reports/weekly');
  const rows = data.map(w =>
    `<tr><td>${w.week}</td>
         <td>KES ${w.total_sales.toLocaleString()}</td>
         <td>${w.sales_count}</td></tr>`
  ).join('');
  document.getElementById('weeklyTable').innerHTML =
    `<tr><th>Week</th><th>Total Sales</th><th>Sales Count</th></tr>${rows}`;
}

// ---------- LOW STOCK ----------
async function loadLowStock() {
  const items = await api('/api/alerts/low-stock');
  document.getElementById('lowStock').innerHTML = items.length
    ? items.map(i =>
        `<div>• ${i.name} — only ${i.stock_quantity} left (threshold: ${i.low_stock_threshold})</div>`
      ).join('')
    : '<p>✅ All stock levels are healthy</p>';
}