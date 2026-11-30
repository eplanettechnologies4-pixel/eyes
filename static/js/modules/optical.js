import { api } from "../core/api.js";
import { ServerTable } from "../core/table.js";
import { toast } from "../core/toast.js";
import { debounce, escapeHtml, formatPKR, statusBadge } from "../core/utils.js";

if (document.getElementById("opticalOrdersTableContainer")) {
  const table = new ServerTable({
    containerId: "opticalOrdersTableContainer",
    endpoint: "/api/v1/optical-orders/",
    searchInputId: "optSearchInput",
    filterSelectors: [".vc-opt-filter"],
    columns: [
      { label: "Order #", sortKey: "order_number", render: (r) => `<a href="/optical/orders/${r.id}/" class="fw-semibold text-decoration-none">${escapeHtml(r.order_number)}</a><div class="small text-muted">${escapeHtml(r.order_date)}</div>` },
      { label: "Patient", render: (r) => `<div class="fw-medium">${escapeHtml(r.patient_name)}</div><div class="small text-muted">${escapeHtml(r.patient_phone)}</div>` },
      { label: "Due Date", sortKey: "expected_delivery", render: (r) => escapeHtml(r.expected_delivery || "-") },
      { label: "Total", sortKey: "total", render: (r) => `<span class="tabular-nums fw-medium">${formatPKR(r.total)}</span>` },
      { label: "Balance", render: (r) => `<span class="tabular-nums ${Number(r.balance) > 0 ? "text-danger fw-semibold" : "text-success"}">${formatPKR(r.balance)}</span>` },
      { label: "Status", render: (r) => statusBadge(r.status) },
      { label: "Action", render: (r) => `<a href="/optical/orders/${r.id}/" class="vc-btn vc-btn-outline vc-btn-sm">Manage</a>` },
    ],
  });
  table.load();
}

// Wizard
const wizForm = document.getElementById("opticalWizardForm");
if (wizForm) {
  const pSearch = document.getElementById("optPatientSearch");
  const pRes = document.getElementById("optPatientResults");
  const pId = document.getElementById("optPatientId");
  const rxSelect = document.getElementById("optRxSelect");

  async function selectPatient(id, label) {
    pId.value = id;
    pSearch.value = label;
    pRes.innerHTML = "";
    const res = await api.get(`/api/v1/patients/${id}/prescriptions/`);
    rxSelect.innerHTML = `<option value="">-- Optional Prescription --</option>` +
      (res.data || []).map((r) => `<option value="${r.id}">${escapeHtml(r.prescription_number)} (${escapeHtml(r.lens_type || r.type)})</option>`).join("");
  }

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
    if (b) selectPatient(b.dataset.pid, b.dataset.label);
  });

  const frameSel = document.getElementById("optFrameSelect");
  const lensSel = document.getElementById("optLensSelect");
  const extraSel = document.getElementById("optExtraSelect");
  const discInp = document.getElementById("optDiscount");
  const advInp = document.getElementById("optAdvance");

  function recalc() {
    const p1 = Number(frameSel.selectedOptions[0]?.dataset.price || 0);
    const p2 = Number(lensSel.selectedOptions[0]?.dataset.price || 0);
    const p3 = Number(extraSel.selectedOptions[0]?.dataset.price || 0);
    const sub = p1 + p2 + p3;
    const disc = Number(discInp.value || 0);
    const total = Math.max(0, sub - disc);
    const adv = Number(advInp.value || 0);
    const bal = Math.max(0, total - adv);
    document.getElementById("optSubtotal").textContent = formatPKR(sub);
    document.getElementById("optTotal").textContent = formatPKR(total);
    document.getElementById("optBalance").textContent = formatPKR(bal);
  }
  [frameSel, lensSel, extraSel, discInp, advInp].forEach((el) => el?.addEventListener("input", recalc));
  [frameSel, lensSel, extraSel].forEach((el) => el?.addEventListener("change", recalc));

  wizForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const items = [];
    [frameSel, lensSel, extraSel].forEach((sel) => {
      if (sel && sel.value) {
        items.push({
          product: sel.value,
          description: sel.selectedOptions[0].dataset.name,
          quantity: 1,
          unit_price: sel.selectedOptions[0].dataset.price,
        });
      }
    });
    if (!items.length) { toast.error("Select at least one frame or lens."); return; }

    const fd = new FormData(wizForm);
    const payload = {
      patient: pId.value,
      prescription: fd.get("prescription") || null,
      expected_delivery: fd.get("expected_delivery"),
      discount: fd.get("discount") || 0,
      advance_paid: fd.get("advance_paid") || 0,
      payment_method: fd.get("payment_method"),
      notes: fd.get("notes"),
      lens_specifications: {
        type: document.getElementById("specType").value,
        index: document.getElementById("specIndex").value,
        coating: document.getElementById("specCoating").value,
        fitting: document.getElementById("specFitting").value,
      },
      items,
    };
    try {
      const res = await api.post("/api/v1/optical-orders/", payload);
      toast.success("Optical order created.");
      window.location.href = `/optical/orders/${res.data.id}/`;
    } catch (err) {
      toast.error(err.message);
    }
  });
}

// Detail page status & payment
const detailEl = document.getElementById("opticalOrderDetail");
if (detailEl) {
  const orderId = detailEl.dataset.orderId;
  document.querySelectorAll(".opt-status-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await api.post(`/api/v1/optical-orders/${orderId}/status/`, { status: btn.dataset.status });
        toast.success(`Order moved to ${btn.dataset.status}.`);
        window.location.reload();
      } catch (err) {
        toast.error(err.message);
      }
    });
  });

  document.getElementById("optPayForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api.post(`/api/v1/optical-orders/${orderId}/payment/`, {
        amount: document.getElementById("optPayAmount").value,
        method: document.getElementById("optPayMethod").value,
      });
      toast.success("Payment recorded.");
      window.location.reload();
    } catch (err) {
      toast.error(err.message);
    }
  });
}
