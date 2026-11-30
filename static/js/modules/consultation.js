import { api } from "../core/api.js";
import { ServerTable } from "../core/table.js";
import { toast } from "../core/toast.js";
import { escapeHtml, statusBadge } from "../core/utils.js";

if (document.getElementById("visitsTableContainer")) {
  const table = new ServerTable({
    containerId: "visitsTableContainer",
    endpoint: "/api/v1/visits/",
    searchInputId: "visitSearchInput",
    filterSelectors: [".vc-visit-filter"],
    columns: [
      { label: "Visit #", sortKey: "visit_date", render: (r) => `<a href="/consultation/${r.id}/" class="fw-semibold text-decoration-none">${escapeHtml(r.visit_number)}</a><div class="small text-muted">${escapeHtml(r.visit_date)}</div>` },
      { label: "Patient", render: (r) => `<div class="fw-medium">${escapeHtml(r.patient_name)}</div><div class="small text-muted">${escapeHtml(r.patient_code)}</div>` },
      { label: "Doctor", render: (r) => escapeHtml(r.doctor_name) },
      { label: "Chief Complaint", render: (r) => escapeHtml(r.chief_complaint || "-") },
      { label: "Status", render: (r) => statusBadge(r.status) },
      { label: "Action", render: (r) => `<a href="/consultation/${r.id}/" class="vc-btn vc-btn-outline vc-btn-sm">Open Workspace</a>` },
    ],
  });
  table.load();
}

const ws = document.getElementById("consultationWorkspace");
const form = document.getElementById("visitNotesForm");
if (ws && form) {
  const visitId = ws.dataset.visitId;
  const statusEl = document.getElementById("autosaveStatus");

  async function saveDraft(silent = false) {
    const fd = new FormData(form);
    const payload = Object.fromEntries(fd.entries());
    if (!payload.follow_up_date) payload.follow_up_date = null;
    try {
      await api.patch(`/api/v1/visits/${visitId}/`, payload);
      if (statusEl) statusEl.textContent = `Saved at ${new Date().toLocaleTimeString()}`;
      if (!silent) toast.success("Consultation saved.");
    } catch (err) {
      if (!silent) toast.error(err.message);
    }
  }

  form.addEventListener("submit", (e) => { e.preventDefault(); saveDraft(false); });
  setInterval(() => saveDraft(true), 15000);

  // Diagnoses management
  const diagList = document.getElementById("visitDiagnosesList");
  async function syncDiagnoses() {
    const items = Array.from(diagList.querySelectorAll("[data-diag-id]")).map((el, idx) => ({
      diagnosis: el.dataset.diagId,
      is_primary: idx === 0,
    }));
    await api.post(`/api/v1/visits/${visitId}/diagnoses/`, { diagnoses: items });
    toast.success("Diagnoses updated.");
  }

  document.getElementById("btnAddDiag")?.addEventListener("click", async () => {
    const sel = document.getElementById("diagSelect");
    const id = sel.value;
    if (!id) return;
    if (diagList.querySelector(`[data-diag-id="${id}"]`)) return;
    const label = sel.options[sel.selectedIndex].text;
    const span = document.createElement("span");
    span.className = "vc-badge vc-badge-primary";
    span.dataset.diagId = id;
    span.innerHTML = `${escapeHtml(label)} <button type="button" class="btn-close btn-close-sm ms-1" style="font-size:9px;" data-remove-diag></button>`;
    diagList.appendChild(span);
    await syncDiagnoses();
  });

  diagList?.addEventListener("click", async (e) => {
    if (e.target.matches("[data-remove-diag]")) {
      e.target.closest("[data-diag-id]")?.remove();
      await syncDiagnoses();
    }
  });

  document.getElementById("btnCompleteVisit")?.addEventListener("click", async () => {
    await saveDraft(true);
    try {
      const fuDate = document.getElementById("visitFollowUpDate")?.value || null;
      const res = await api.post(`/api/v1/visits/${visitId}/complete/`, { follow_up_date: fuDate, create_invoice: true });
      toast.success("Visit completed and invoice generated.");
      if (res.data?.invoice_id) {
        window.location.href = `/billing/invoices/${res.data.invoice_id}/`;
      } else {
        window.location.reload();
      }
    } catch (err) {
      toast.error(err.message);
    }
  });
}
