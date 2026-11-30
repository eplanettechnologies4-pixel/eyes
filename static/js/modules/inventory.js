import { api } from "../core/api.js";
import { ServerTable } from "../core/table.js";
import { toast } from "../core/toast.js";
import { escapeHtml, formatPKR, statusBadge } from "../core/utils.js";

async function loadValuation() {
  if (!document.getElementById("invSkus")) return;
  try {
    const res = await api.get("/api/v1/stock/valuation/");
    const d = res.data;
    document.getElementById("invSkus").textContent = d.total_skus;
    document.getElementById("invUnits").textContent = d.total_units;
    document.getElementById("invCost").textContent = formatPKR(d.cost_valuation);
    document.getElementById("invRetail").textContent = formatPKR(d.retail_valuation);
  } catch {}
}

const table = new ServerTable({
  containerId: "inventoryTableContainer",
  endpoint: "/api/v1/products/",
  searchInputId: "invSearchInput",
  filterSelectors: [".vc-inv-filter"],
  columns: [
    { label: "SKU / Barcode", sortKey: "name", render: (r) => `<a href="/inventory/${r.id}/" class="fw-semibold text-decoration-none">${escapeHtml(r.sku)}</a><div class="small text-muted">${escapeHtml(r.barcode)}</div>` },
    { label: "Product", render: (r) => `<div class="fw-medium">${escapeHtml(r.name)}</div><div class="small text-muted">${escapeHtml(r.brand)} ${escapeHtml(r.model)}</div>` },
    { label: "Category", render: (r) => escapeHtml(r.category) },
    { label: "Buy / Sell", render: (r) => `<div class="small tabular-nums">${formatPKR(r.purchase_price)}</div><div class="small fw-semibold tabular-nums">${formatPKR(r.sale_price)}</div>` },
    { label: "Stock", sortKey: "stock_quantity", render: (r) => `<span class="fw-bold tabular-nums">${r.stock_quantity}</span> <span class="small text-muted">/ min ${r.minimum_stock}</span>` },
    { label: "Status", render: (r) => statusBadge(r.stock_status) },
    {
      label: "Actions",
      render: (r) => `
        <div class="d-flex gap-1">
          <button class="vc-btn vc-btn-outline vc-btn-sm" data-sa="in" data-id="${r.id}" data-name="${escapeHtml(r.name)}">+ In</button>
          <button class="vc-btn vc-btn-outline vc-btn-sm" data-sa="out" data-id="${r.id}" data-name="${escapeHtml(r.name)}">- Out</button>
          <button class="vc-btn vc-btn-ghost vc-btn-sm" data-sa="adjust" data-id="${r.id}" data-name="${escapeHtml(r.name)}">Adj</button>
        </div>`,
    },
  ],
});

if (document.getElementById("inventoryTableContainer")) {
  table.load();
  loadValuation();
}

document.getElementById("inventoryTableContainer")?.addEventListener("click", (e) => {
  const btn = e.target.closest("[data-sa]");
  if (!btn) return;
  const type = btn.dataset.sa;
  document.getElementById("saProductId").value = btn.dataset.id;
  document.getElementById("saProductLabel").textContent = btn.dataset.name;
  document.getElementById("saEndpoint").value = `/api/v1/stock/${type}/`;
  document.getElementById("stockActionTitle").textContent = type === "in" ? "Stock In" : type === "out" ? "Stock Out" : "Stock Adjustment (+/-)";
  window.bootstrap.Modal.getOrCreateInstance(document.getElementById("stockActionModal")).show();
});

document.getElementById("stockActionForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const endpoint = document.getElementById("saEndpoint").value;
  try {
    await api.post(endpoint, {
      product: document.getElementById("saProductId").value,
      quantity: Number(document.getElementById("saQuantity").value),
      reason: document.getElementById("saReason").value,
    });
    toast.success("Stock updated.");
    window.bootstrap.Modal.getInstance(document.getElementById("stockActionModal"))?.hide();
    table.load();
    loadValuation();
  } catch (err) {
    toast.error(err.message);
  }
});

document.getElementById("addProductForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const payload = Object.fromEntries(fd.entries());
  if (!payload.supplier) payload.supplier = null;
  if (!payload.expiry_date) payload.expiry_date = null;
  try {
    await api.post("/api/v1/products/", payload);
    toast.success("Product added.");
    window.bootstrap.Modal.getInstance(document.getElementById("addProductModal"))?.hide();
    e.target.reset();
    table.load();
    loadValuation();
  } catch (err) {
    toast.error(err.message);
  }
});

document.getElementById("barcodeLookupInput")?.addEventListener("keydown", async (e) => {
  if (e.key !== "Enter") return;
  e.preventDefault();
  const code = e.target.value.trim();
  if (!code) return;
  const out = document.getElementById("barcodeLookupResult");
  try {
    const res = await api.get(`/api/v1/products/by-barcode/${encodeURIComponent(code)}/`);
    const p = res.data;
    out.innerHTML = `<div class="p-3 border rounded bg-light"><strong>${escapeHtml(p.name)}</strong> (${escapeHtml(p.sku)})<br>Stock: <strong>${p.stock_quantity}</strong> &bull; Price: ${formatPKR(p.sale_price)}<br><a href="/inventory/${p.id}/" class="small">Open Product &rarr;</a></div>`;
  } catch (err) {
    out.innerHTML = `<span class="text-danger">${escapeHtml(err.message)}</span>`;
  }
});
