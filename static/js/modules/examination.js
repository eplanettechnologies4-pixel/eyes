import { api } from "../core/api.js";
import { ServerTable } from "../core/table.js";
import { toast } from "../core/toast.js";
import { debounce, escapeHtml } from "../core/utils.js";

if (document.getElementById("examsTableContainer")) {
  const table = new ServerTable({
    containerId: "examsTableContainer",
    endpoint: "/api/v1/examinations/",
    searchInputId: "examSearchInput",
    filterSelectors: [".vc-exam-filter"],
    columns: [
      { label: "Date", sortKey: "examined_at", render: (r) => escapeHtml(r.examined_at.slice(0, 10)) },
      { label: "Patient", render: (r) => `<a href="/examinations/${r.id}/" class="fw-medium text-decoration-none">${escapeHtml(r.patient_name)}</a><div class="small text-muted">${escapeHtml(r.patient_code)}</div>` },
      { label: "Doctor", render: (r) => escapeHtml(r.doctor_name) },
      { label: "OD Final", render: (r) => `${escapeHtml(r.od_final_sph || "-")} / ${escapeHtml(r.od_final_cyl || "-")} x ${escapeHtml(r.od_final_axis || "-")}` },
      { label: "OS Final", render: (r) => `${escapeHtml(r.os_final_sph || "-")} / ${escapeHtml(r.os_final_cyl || "-")} x ${escapeHtml(r.os_final_axis || "-")}` },
      { label: "IOP (OD/OS)", render: (r) => `${r.od_iop ?? "-"} / ${r.os_iop ?? "-"} mmHg` },
      { label: "Action", render: (r) => `<a href="/examinations/${r.id}/" class="vc-btn vc-btn-outline vc-btn-sm">View</a>` },
    ],
  });
  table.load();
}

const form = document.getElementById("examForm");
if (form) {
  // Patient search when direct
  const pSearch = document.getElementById("examPatientSearch");
  const pRes = document.getElementById("examPatientResults");
  const pId = document.getElementById("examPatientId");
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

  // Soft clinical range warnings
  function checkRanges() {
    const warnings = [];
    form.querySelectorAll("[data-iop]").forEach((el) => {
      const v = parseFloat(el.value);
      if (!Number.isNaN(v) && (v < 5 || v > 60)) warnings.push(`IOP ${v} mmHg is outside typical range (5-60).`);
    });
    form.querySelectorAll("[data-rx-axis]").forEach((el) => {
      const v = parseFloat(el.value);
      if (!Number.isNaN(v) && (v < 0 || v > 180)) warnings.push(`Axis ${v} is outside 0-180.`);
    });
    form.querySelectorAll("[data-rx-sph]").forEach((el) => {
      const v = parseFloat(el.value);
      if (!Number.isNaN(v) && (v < -30 || v > 30)) warnings.push(`SPH ${v} is outside -30 to +30.`);
    });
    const box = document.getElementById("examValidationWarn");
    if (warnings.length) {
      box.classList.remove("d-none");
      box.textContent = warnings.join(" ");
    } else {
      box.classList.add("d-none");
    }
  }
  form.addEventListener("input", checkRanges);

  document.getElementById("btnCopyPreviousExam")?.addEventListener("click", async () => {
    const pid = form.dataset.patientId || pId?.value;
    if (!pid) return;
    const res = await api.get(`/api/v1/patients/${pid}/examinations/latest/`);
    const prev = res.data;
    if (!prev) return;
    Object.entries(prev).forEach(([k, v]) => {
      const inp = form.querySelector(`[name="${k}"]`);
      if (inp && v !== null && k !== "visit" && k !== "patient" && k !== "doctor") inp.value = v;
    });
    toast.info("Copied readings from previous examination.");
  });

  document.getElementById("btnResetExam")?.addEventListener("click", () => form.reset());

  async function saveExam(goToRx = false) {
    const fd = new FormData(form);
    const payload = Object.fromEntries(fd.entries());
    if (!payload.visit) payload.visit = null;
    if (!payload.od_iop) payload.od_iop = null;
    if (!payload.os_iop) payload.os_iop = null;
    if (!payload.iop_time) payload.iop_time = null;
    const examId = form.dataset.examId;
    try {
      const res = examId
        ? await api.patch(`/api/v1/examinations/${examId}/`, payload)
        : await api.post("/api/v1/examinations/", payload);
      const saved = res.data || res;
      toast.success("Eye examination saved.");
      if (goToRx) {
        window.location.href = `/prescriptions/new/?patient=${saved.patient}${saved.visit ? `&visit=${saved.visit}` : ""}`;
      } else {
        window.location.href = `/examinations/${saved.id}/`;
      }
    } catch (err) {
      toast.error(err.message);
    }
  }

  form.addEventListener("submit", (e) => { e.preventDefault(); saveExam(false); });
  document.getElementById("btnSaveAndRx")?.addEventListener("click", () => saveExam(true));
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
      e.preventDefault();
      saveExam(false);
    }
  });
}

// Compare page
const cmpSelect = document.getElementById("compareExamSelect");
async function loadCompare() {
  if (!cmpSelect) return;
  const curId = cmpSelect.dataset.current;
  const withId = cmpSelect.value;
  try {
    const res = await api.get(`/api/v1/examinations/${curId}/compare/?with=${withId}`);
    const rows = res.data?.rows || [];
    document.getElementById("compareExamTable").innerHTML = `
      <table class="table table-sm table-bordered small mb-0">
        <thead class="table-light"><tr><th>Field</th><th>Current</th><th>Previous</th></tr></thead>
        <tbody>
          ${rows.map((r) => `<tr class="${r.changed ? "table-warning" : ""}"><td class="fw-medium">${escapeHtml(r.label)}</td><td>${escapeHtml(r.current || "-")}</td><td>${escapeHtml(r.previous || "-")}</td></tr>`).join("")}
        </tbody>
      </table>`;
  } catch (err) {
    toast.error(err.message);
  }
}
if (cmpSelect) {
  cmpSelect.addEventListener("change", loadCompare);
  loadCompare();
}
