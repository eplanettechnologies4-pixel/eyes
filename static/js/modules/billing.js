import { api } from "../core/api.js";
import { confirmDialog } from "../core/modal.js";
import { ServerTable } from "../core/table.js";
import { toast } from "../core/toast.js";
import { debounce, escapeHtml, formatPKR, statusBadge } from "../core/utils.js";

if (document.getElementById("invoicesTableContainer")) {
  const table = new ServerTable({
    containerId: "invoicesTableContainer",
    endpoint: "/api/v1/invoices/",
    searchInputId: "invListSearch",
    filterSelectors: [".vc-billing-filter"],
    columns: [
      { label: "Invoice #", sortKey: "invoice_date", render: (r) => `<a href="/billing/invoices/${r.id}/" class="fw-semibold text-decoration-none">${escapeHtml(r.invoice_number)}</a><div class="small text-muted">${escapeHtml(r.invoice_date)}</div>` },
      { label: "Patient", render: (r) => `<div class="fw-medium">${escapeHtml(r.patient_name)}</div><div class="small text-muted">${escapeHtml(r.patient_code)}</div>` },
      { label: "Services", render: (r) => escapeHtml(r.category_summary || "-") },
      { label: "Total", sortKey: "grand_total", render: (r) => `<span class="tabular-nums">${formatPKR(r.grand_total)}</span>` },
      { label: "Paid", render: (r) => `<span class="tabular-nums text-success">${formatPKR(r.paid_amount)}</span>` },
      { label: "Balance", render: (r) => `<span class="tabular-nums text-danger fw-semibold">${formatPKR(r.balance)}</span>` },
      { label: "Status", render: (r) => statusBadge(r.status) },
      { label: "Action", render: (r) => `<a href="/billing/invoices/${r.id}/" class="vc-btn vc-btn-outline vc-btn-sm">Open</a>` },
    ],
  });
  table.load();
}

if (document.getElementById("paymentsTableContainer")) {
  const payTable = new ServerTable({
    containerId: "paymentsTableContainer",
    endpoint: "/api/v1/payments/",
    searchInputId: "paySearchInput",
    filterSelectors: [".vc-pay-filter"],
    columns: [
      { label: "Receipt #", render: (r) => `<span class="fw-semibold">${escapeHtml(r.receipt_number)}</span>` },
      { label: "Invoice #", render: (r) => `<a href="/billing/invoices/${r.invoice}/" class="text-decoration-none">${escapeHtml(r.invoice_number)}</a>` },
      { label: "Patient", render: (r) => escapeHtml(r.patient_name) },
      { label: "Method", render: (r) => `<span class="vc-badge vc-badge-info">${escapeHtml(r.method)}</span>` },
      { label: "Amount", render: (r) => `<span class="tabular-nums fw-semibold text-success">${formatPKR(r.amount)}</span>` },
      { label: "Date", render: (r) => escapeHtml(r.paid_at.slice(0, 10)) },
      { label: "Print", render: (r) => `<a href="/billing/payments/${r.id}/print/" target="_blank" class="vc-btn vc-btn-outline vc-btn-sm">Receipt</a>` },
    ],
  });
  payTable.load();
}

const createForm = document.getElementById("invoiceCreateForm");
if (createForm) {
  const pSearch = document.getElementById("invPatientSearch");
  const pRes = document.getElementById("invPatientResults");
  const pId = document.getElementById("invPatientId");

  pSearch?.addEventListener(
    "input",
    debounce(async () => {
      if (pSearch.value.trim().length < 2) { pRes.innerHTML = ""; return; }
      const r = await api.get(`/api/v1/patients/search/?q=${encodeURIComponent(pSearch.value.trim())}`);
      pRes.innerHTML = (r.data || []).map((p) => `<button type="button" class="list-group-item list-group-item-action small" data-pid="${p.id}" data-label="${escapeHtml(p.full_name)} (${escapeHtml(p.patient_id)})">${escapeHtml(p.full_name)} (${escapeHtml(p.patient_id)})</button>`).join("");
    }, 250)
  );
  pRes?.addEventListener("click", (e) => {
    const b = e.target.closest("[data-pid]");
    if (!b) return;
    pId.value = b.dataset.pid;
    pSearch.value = b.dataset.label;
    pRes.innerHTML = "";
  });

  const body = document.getElementById("invItemsBody");
  function recalc() {
    let sub = 0;
    body.querySelectorAll("tr").forEach((tr) => {
      const qty = Number(tr.querySelector(".inv-qty").value || 0);
      const price = Number(tr.querySelector(".inv-price").value || 0);
      const disc = Number(tr.querySelector(".inv-disc").value || 0);
      const lt = Math.max(0, qty * price - disc);
      tr.querySelector(".inv-line-total").textContent = lt.toFixed(2);
      sub += lt;
    });
    const invDisc = Number(document.getElementById("invDiscAmount").value || 0);
    const taxable = Math.max(0, sub - invDisc);
    const taxEnabled = createForm.dataset.taxEnabled === "1";
    const taxPct = Number(createForm.dataset.taxPct || 0);
    const tax = taxEnabled ? (taxable * taxPct) / 100 : 0;
    const grand = taxable + tax;
    document.getElementById("invSubDisp").textContent = formatPKR(sub);
    document.getElementById("invTaxDisp").textContent = formatPKR(tax);
    document.getElementById("invGrandDisp").textContent = formatPKR(grand);
  }

  document.getElementById("btnAddInvRow")?.addEventListener("click", () => {
    const first = body.querySelector("tr").cloneNode(true);
    first.querySelector(".inv-desc").value = "";
    first.querySelector(".inv-price").value = "0";
    first.querySelector(".inv-disc").value = "0";
    body.appendChild(first);
    recalc();
  });
  body.addEventListener("input", recalc);
  body.addEventListener("click", (e) => {
    if (e.target.classList.contains("remove-inv-row") && body.children.length > 1) {
      e.target.closest("tr").remove();
      recalc();
    }
  });
  document.getElementById("invDiscAmount")?.addEventListener("input", recalc);
  recalc();

  const params = new URLSearchParams(window.location.search);
  if (params.get("patient")) {
    pId.value = params.get("patient");
    api.get(`/api/v1/patients/${params.get("patient")}/`).then((p) => { pSearch.value = `${p.full_name} (${p.patient_id})`; }).catch(() => {});
  }

  createForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(createForm);
    const items = Array.from(body.querySelectorAll("tr")).map((tr) => ({
      category: tr.querySelector(".inv-cat").value,
      description: tr.querySelector(".inv-desc").value,
      quantity: Number(tr.querySelector(".inv-qty").value || 1),
      unit_price: tr.querySelector(".inv-price").value,
      discount: tr.querySelector(".inv-disc").value || 0,
    }));
    const payAmt = Number(document.getElementById("invPayAmount").value || 0);
    const payload = {
      patient: pId.value,
      doctor: fd.get("doctor") || null,
      discount_amount: document.getElementById("invDiscAmount").value || 0,
      notes: fd.get("notes"),
      items,
      payments: payAmt > 0 ? [{ amount: payAmt, method: document.getElementById("invPayMethod").value }] : [],
    };
    try {
      const res = await api.post("/api/v1/invoices/", payload);
      toast.success("Invoice created.");
      window.location.href = `/billing/invoices/${res.data.id}/`;
    } catch (err) {
      toast.error(err.message);
    }
  });
}

const detailPage = document.getElementById("invoiceDetailPage");
if (detailPage) {
  const invId = detailPage.dataset.invoiceId;
  document.getElementById("invoicePayForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api.post(`/api/v1/invoices/${invId}/payments/`, {
        amount: document.getElementById("invDetPayAmount").value,
        method: document.getElementById("invDetPayMethod").value,
        reference_no: document.getElementById("invDetPayRef").value,
        idempotency_key: `${invId}-${Date.now()}`,
      });
      toast.success("Payment recorded.");
      window.location.reload();
    } catch (err) {
      toast.error(err.message);
    }
  });

  document.getElementById("btnCancelInvoice")?.addEventListener("click", async () => {
    const ok = await confirmDialog({ title: "Cancel Invoice", message: "Are you sure you want to cancel this unpaid invoice?", confirmText: "Cancel Invoice", danger: true });
    if (!ok) return;
    try {
      await api.post(`/api/v1/invoices/${invId}/cancel/`, { reason: "Cancelled by staff" });
      toast.info("Invoice cancelled.");
      window.location.reload();
    } catch (err) {
      toast.error(err.message);
    }
  });

  document.querySelectorAll(".btn-refund-pay").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const reason = window.prompt("Enter refund reason:");
      if (!reason) return;
      try {
        await api.post(`/api/v1/payments/${btn.dataset.payId}/refund/`, { amount: btn.dataset.amt, reason });
        toast.success("Refund processed.");
        window.location.reload();
      } catch (err) {
        toast.error(err.message);
      }
    });
  });
}
