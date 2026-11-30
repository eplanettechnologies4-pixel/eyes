import { api } from "../core/api.js";
import { ServerTable } from "../core/table.js";
import { toast } from "../core/toast.js";
import { escapeHtml, formatPKR, statusBadge } from "../core/utils.js";

if (document.getElementById("suppliersTableContainer")) {
  const table = new ServerTable({
    containerId: "suppliersTableContainer",
    endpoint: "/api/v1/suppliers/",
    searchInputId: "supSearchInput",
    columns: [
      { label: "Code", render: (r) => `<a href="/suppliers/${r.id}/" class="fw-semibold text-decoration-none">${escapeHtml(r.supplier_code)}</a>` },
      { label: "Company", render: (r) => `<div class="fw-medium">${escapeHtml(r.company_name)}</div><div class="small text-muted">${escapeHtml(r.contact_person)}</div>` },
      { label: "Phone", render: (r) => escapeHtml(r.phone) },
      { label: "Purchases", render: (r) => `<span class="tabular-nums">${formatPKR(r.total_purchases)}</span>` },
      { label: "Payable", render: (r) => `<span class="tabular-nums text-danger fw-semibold">${formatPKR(r.outstanding_payable)}</span>` },
      { label: "Action", render: (r) => `<a href="/suppliers/${r.id}/" class="vc-btn vc-btn-outline vc-btn-sm">Ledger</a>` },
    ],
  });
  table.load();

  document.getElementById("addSupplierForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await api.post("/api/v1/suppliers/", Object.fromEntries(fd.entries()));
      toast.success("Supplier added.");
      window.bootstrap.Modal.getInstance(document.getElementById("addSupplierModal"))?.hide();
      e.target.reset();
      table.load();
    } catch (err) {
      toast.error(err.message);
    }
  });
}

if (document.getElementById("poTableContainer")) {
  const poTable = new ServerTable({
    containerId: "poTableContainer",
    endpoint: "/api/v1/purchase-orders/",
    searchInputId: "poSearchInput",
    filterSelectors: [".vc-po-filter"],
    columns: [
      { label: "PO #", render: (r) => `<a href="/suppliers/purchases/${r.id}/" class="fw-semibold text-decoration-none">${escapeHtml(r.po_number)}</a>` },
      { label: "Supplier", render: (r) => escapeHtml(r.supplier_name) },
      { label: "Order Date", render: (r) => escapeHtml(r.order_date) },
      { label: "Total", render: (r) => `<span class="tabular-nums">${formatPKR(r.total)}</span>` },
      { label: "Balance", render: (r) => `<span class="tabular-nums text-danger">${formatPKR(r.balance)}</span>` },
      { label: "Status", render: (r) => statusBadge(r.status) },
      { label: "Action", render: (r) => `<a href="/suppliers/purchases/${r.id}/" class="vc-btn vc-btn-outline vc-btn-sm">Open</a>` },
    ],
  });
  poTable.load();

  const prodSel = document.getElementById("poProductSelect");
  prodSel?.addEventListener("change", () => {
    const cost = prodSel.selectedOptions[0]?.dataset.cost;
    if (cost) document.getElementById("poCostInput").value = cost;
  });

  document.getElementById("newPoForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const payload = {
      supplier: fd.get("supplier"),
      expected_arrival: fd.get("expected_arrival") || null,
      notes: fd.get("notes"),
      items: [{
        product: prodSel.value,
        quantity: Number(document.getElementById("poQtyInput").value),
        unit_cost: document.getElementById("poCostInput").value,
      }],
    };
    try {
      const res = await api.post("/api/v1/purchase-orders/", payload);
      toast.success("Purchase order created.");
      window.location.href = `/suppliers/purchases/${res.data.id}/`;
    } catch (err) {
      toast.error(err.message);
    }
  });
}

document.getElementById("btnPlacePo")?.addEventListener("click", async (e) => {
  await api.post(`/api/v1/purchase-orders/${e.target.dataset.poId}/order/`, {});
  toast.success("Marked Ordered.");
  window.location.reload();
});

document.getElementById("btnReceivePo")?.addEventListener("click", async (e) => {
  try {
    await api.post(`/api/v1/purchase-orders/${e.target.dataset.poId}/receive/`, {});
    toast.success("Stock received into inventory.");
    window.location.reload();
  } catch (err) {
    toast.error(err.message);
  }
});

document.getElementById("poPayForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = e.target.dataset.poId;
  try {
    await api.post(`/api/v1/purchase-orders/${id}/payment/`, {
      amount: document.getElementById("poPayAmount").value,
      method: document.getElementById("poPayMethod").value,
    });
    toast.success("Supplier payment recorded.");
    window.location.reload();
  } catch (err) {
    toast.error(err.message);
  }
});
