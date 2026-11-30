import { api } from "../core/api.js";
import { ServerTable } from "../core/table.js";
import { toast } from "../core/toast.js";
import { escapeHtml, statusBadge } from "../core/utils.js";

const table = new ServerTable({
  containerId: "followupsTableContainer",
  endpoint: "/api/v1/followups/",
  searchInputId: "fuSearchInput",
  filterSelectors: [".vc-fu-filter"],
  columns: [
    { label: "Follow-up Date", sortKey: "follow_up_date", render: (r) => `<span class="tabular-nums fw-medium ${r.computed_status === "Overdue" ? "text-danger fw-bold" : ""}">${escapeHtml(r.follow_up_date)}</span>` },
    { label: "Patient", render: (r) => `<a href="/patients/${r.patient}/" class="fw-medium text-decoration-none">${escapeHtml(r.patient_name)}</a><div class="small text-muted">${escapeHtml(r.patient_code)} &bull; ${escapeHtml(r.patient_phone)}</div>` },
    { label: "Doctor", render: (r) => escapeHtml(r.doctor_name) },
    { label: "Diagnosis Summary", render: (r) => escapeHtml(r.diagnosis_summary || "-") },
    { label: "Status", render: (r) => statusBadge(r.computed_status) },
    {
      label: "Actions",
      render: (r) => `
        <div class="d-flex flex-wrap gap-1">
          <a href="tel:${escapeHtml(r.patient_phone)}" class="vc-btn vc-btn-outline vc-btn-sm">Call</a>
          ${r.status !== "Contacted" && r.status !== "Completed" ? `<button class="vc-btn vc-btn-outline vc-btn-sm" data-fu-act="contacted" data-id="${r.id}">Contacted</button>` : ""}
          ${r.status !== "Completed" ? `<button class="vc-btn vc-btn-primary vc-btn-sm" data-fu-act="complete" data-id="${r.id}">Complete</button>` : ""}
        </div>`,
    },
  ],
});

document.getElementById("followupsTableContainer")?.addEventListener("click", async (e) => {
  const btn = e.target.closest("[data-fu-act]");
  if (!btn) return;
  try {
    await api.post(`/api/v1/followups/${btn.dataset.id}/${btn.dataset.fuAct}/`, {});
    toast.success("Follow-up updated.");
    table.load();
  } catch (err) {
    toast.error(err.message);
  }
});

table.load();
