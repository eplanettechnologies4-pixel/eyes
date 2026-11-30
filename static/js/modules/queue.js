import { api } from "../core/api.js";
import { toast } from "../core/toast.js";
import { debounce, escapeHtml, statusBadge } from "../core/utils.js";

let selectedDoctor = "";

async function loadQueue() {
  const status = document.getElementById("queueStatusFilter")?.value || "";
  const url = `/api/v1/queue/?page_size=100&doctor=${selectedDoctor}&status=${status}`;
  try {
    const res = await api.get(url);
    const rows = res.results || [];
    const body = document.getElementById("queueTableBody");
    if (!rows.length) {
      body.innerHTML = `<tr><td colspan="8" class="text-center py-5 text-muted">No patients in queue matching filter.</td></tr>`;
      return;
    }
    body.innerHTML = rows
      .map(
        (t) => `
        <tr class="${t.status === "Called" ? "table-info" : ""}">
          <td data-label="Token"><span class="fs-5 fw-bold tabular-nums text-success">#${t.token_number}</span></td>
          <td data-label="Patient">
            <a href="/patients/${t.patient}/" class="fw-semibold text-decoration-none text-dark">${escapeHtml(t.patient_name)}</a>
            <div class="small text-muted">${escapeHtml(t.patient_code)}</div>
          </td>
          <td data-label="Doctor">${escapeHtml(t.doctor_name)}</td>
          <td data-label="Type">${escapeHtml(t.visit_type)}</td>
          <td data-label="Waiting" class="tabular-nums">${t.waiting_minutes} min</td>
          <td data-label="Priority">${t.priority === "Emergency" ? `<span class="vc-badge vc-badge-danger">Emergency</span>` : t.priority === "Urgent" ? `<span class="vc-badge vc-badge-warning">Urgent</span>` : `<span class="text-muted small">Normal</span>`}</td>
          <td data-label="Status">${statusBadge(t.status)}</td>
          <td data-label="Actions">
            <div class="d-flex flex-wrap gap-1">
              ${["Waiting", "Called", "Skipped"].includes(t.status) ? `<button class="vc-btn vc-btn-primary vc-btn-sm" data-q-action="start" data-id="${t.id}">Start Consult</button>` : ""}
              ${t.visit_id ? `<a href="/consultation/${t.visit_id}/" class="vc-btn vc-btn-outline vc-btn-sm">Workspace</a>` : ""}
              ${t.status === "Waiting" ? `<button class="vc-btn vc-btn-outline vc-btn-sm" data-q-action="skip" data-id="${t.id}">Skip</button>` : ""}
              ${t.status === "Waiting" && t.priority === "Normal" ? `<button class="vc-btn vc-btn-ghost vc-btn-sm text-danger" data-q-action="priority" data-id="${t.id}">Urgent</button>` : ""}
              <a href="/queue/${t.id}/print/" target="_blank" class="vc-btn vc-btn-ghost vc-btn-sm">Slip</a>
            </div>
          </td>
        </tr>`
      )
      .join("");
  } catch (err) {
    toast.error(err.message);
  }
}

document.getElementById("queueTableBody")?.addEventListener("click", async (e) => {
  const btn = e.target.closest("[data-q-action]");
  if (!btn) return;
  const id = btn.dataset.id;
  const act = btn.dataset.qAction;
  try {
    if (act === "start") {
      const res = await api.post(`/api/v1/queue/${id}/start/`, {});
      toast.success("Consultation started.");
      if (res.data?.visit_id) {
        window.location.href = `/consultation/${res.data.visit_id}/`;
        return;
      }
    } else if (act === "skip") {
      await api.post(`/api/v1/queue/${id}/skip/`, {});
      toast.info("Token skipped.");
    } else if (act === "priority") {
      await api.post(`/api/v1/queue/${id}/priority/`, { priority: "Urgent" });
      toast.warning("Marked Urgent.");
    }
    loadQueue();
  } catch (err) {
    toast.error(err.message);
  }
});

document.getElementById("btnCallNext")?.addEventListener("click", async () => {
  try {
    const res = await api.post("/api/v1/queue/call-next/", { doctor: selectedDoctor || null });
    toast.success(res.message || "Called next patient.");
    loadQueue();
  } catch (err) {
    toast.warning(err.message);
  }
});

document.getElementById("queueDoctorTabs")?.addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-doc]");
  if (!btn) return;
  document.querySelectorAll("#queueDoctorTabs button").forEach((b) => b.classList.remove("active"));
  btn.classList.add("active");
  selectedDoctor = btn.dataset.doc;
  loadQueue();
});

document.getElementById("queueStatusFilter")?.addEventListener("change", loadQueue);

// Walk-in autocomplete
const wiSearch = document.getElementById("walkInPatientSearch");
const wiResults = document.getElementById("walkInPatientResults");
const wiPatId = document.getElementById("walkInPatientId");

wiSearch?.addEventListener(
  "input",
  debounce(async () => {
    const q = wiSearch.value.trim();
    if (q.length < 2) { wiResults.innerHTML = ""; return; }
    const res = await api.get(`/api/v1/patients/search/?q=${encodeURIComponent(q)}`);
    wiResults.innerHTML = (res.data || [])
      .map((p) => `<button type="button" class="list-group-item list-group-item-action small" data-pid="${p.id}" data-label="${escapeHtml(p.full_name)} (${escapeHtml(p.patient_id)})">${escapeHtml(p.full_name)} &bull; ${escapeHtml(p.patient_id)}</button>`)
      .join("");
  }, 250)
);

wiResults?.addEventListener("click", (e) => {
  const item = e.target.closest("[data-pid]");
  if (!item) return;
  wiPatId.value = item.dataset.pid;
  wiSearch.value = item.dataset.label;
  wiResults.innerHTML = "";
});

document.getElementById("walkInForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  try {
    const res = await api.post("/api/v1/queue/walk-in/", Object.fromEntries(fd.entries()));
    toast.success(res.message || "Walk-in token created.");
    window.bootstrap.Modal.getInstance(document.getElementById("walkInModal"))?.hide();
    loadQueue();
  } catch (err) {
    toast.error(err.message);
  }
});

document.addEventListener("DOMContentLoaded", () => {
  loadQueue();
  setInterval(loadQueue, 10000);
});
