import { api } from "../core/api.js";
import { ServerTable } from "../core/table.js";
import { toast } from "../core/toast.js";
import { debounce, escapeHtml } from "../core/utils.js";

if (document.getElementById("rxTableContainer")) {
  const table = new ServerTable({
    containerId: "rxTableContainer",
    endpoint: "/api/v1/prescriptions/",
    searchInputId: "rxSearchInput",
    filterSelectors: [".vc-rx-filter"],
    columns: [
      { label: "RX #", sortKey: "prescription_number", render: (r) => `<a href="/prescriptions/${r.id}/" class="fw-semibold text-decoration-none">${escapeHtml(r.prescription_number)}</a>` },
      { label: "Patient", render: (r) => `<div class="fw-medium">${escapeHtml(r.patient_name)}</div><div class="small text-muted">${escapeHtml(r.patient_code)}</div>` },
      { label: "Doctor", render: (r) => escapeHtml(r.doctor_name) },
      { label: "Type", render: (r) => `<span class="vc-badge vc-badge-primary">${escapeHtml(r.type)}</span>` },
      { label: "Optical (OD / OS)", render: (r) => `${escapeHtml(r.od_sph || "-")} / ${escapeHtml(r.os_sph || "-")}` },
      { label: "Date", sortKey: "created_at", render: (r) => escapeHtml(r.created_at.slice(0, 10)) },
      {
        label: "Actions",
        render: (r) => `
          <div class="d-flex gap-1">
            <a href="/prescriptions/${r.id}/" class="vc-btn vc-btn-outline vc-btn-sm">View</a>
            <a href="/prescriptions/${r.id}/print/" target="_blank" class="vc-btn vc-btn-ghost vc-btn-sm">Print</a>
          </div>`,
      },
    ],
  });
  table.load();
}

const form = document.getElementById("rxForm");
if (form) {
  const pSearch = document.getElementById("rxPatientSearch");
  const pRes = document.getElementById("rxPatientResults");
  const pId = document.getElementById("rxPatientId");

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

  document.getElementById("btnImportLatestExam")?.addEventListener("click", async () => {
    const pid = pId?.value || form.dataset.patientId;
    if (!pid) { toast.warning("Select a patient first."); return; }
    const res = await api.get(`/api/v1/patients/${pid}/examinations/latest/`);
    const ex = res.data;
    if (!ex) { toast.warning("No examination found for this patient."); return; }
    const map = {
      od_sph: ex.od_final_sph, od_cyl: ex.od_final_cyl, od_axis: ex.od_final_axis, od_add: ex.od_final_add,
      os_sph: ex.os_final_sph, os_cyl: ex.os_final_cyl, os_axis: ex.os_final_axis, os_add: ex.os_final_add,
      pd_distance: ex.pd_distance, pd_near: ex.pd_near,
    };
    Object.entries(map).forEach(([k, v]) => {
      const inp = form.querySelector(`[name="${k}"]`);
      if (inp && v) inp.value = v;
    });
    toast.success("Imported readings from latest examination.");
  });

  const medBody = document.getElementById("rxMedBody");
  function addMedRow() {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><input list="rxMedicineCatalogList" class="form-control form-control-sm med-name" placeholder="Medicine name"></td>
      <td><input class="form-control form-control-sm med-strength" placeholder="0.5%"></td>
      <td><input class="form-control form-control-sm med-dosage" placeholder="1 drop"></td>
      <td><input class="form-control form-control-sm med-freq" placeholder="TID"></td>
      <td><input class="form-control form-control-sm med-dur" placeholder="7 days"></td>
      <td><input class="form-control form-control-sm med-inst" placeholder="Both eyes"></td>
      <td><input type="number" class="form-control form-control-sm med-qty" style="width:64px;" value="1" min="1"></td>
      <td><button type="button" class="btn btn-sm btn-outline-danger remove-med">&times;</button></td>`;
    medBody.appendChild(tr);
  }
  document.getElementById("btnAddMedRow")?.addEventListener("click", addMedRow);
  medBody?.addEventListener("click", (e) => {
    if (e.target.classList.contains("remove-med")) e.target.closest("tr").remove();
  });
  if (medBody && !medBody.children.length) addMedRow();

  document.querySelectorAll(".rx-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      const inst = document.getElementById("rxInstructions");
      inst.value = inst.value ? `${inst.value}\n${chip.textContent}` : chip.textContent;
    });
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(form);
    const payload = Object.fromEntries(fd.entries());
    if (!payload.visit) payload.visit = null;
    if (!payload.follow_up_date) payload.follow_up_date = null;
    payload.items = Array.from(medBody.querySelectorAll("tr"))
      .map((tr) => ({
        medicine_name: tr.querySelector(".med-name").value.trim(),
        strength: tr.querySelector(".med-strength").value.trim(),
        dosage: tr.querySelector(".med-dosage").value.trim(),
        frequency: tr.querySelector(".med-freq").value.trim(),
        duration: tr.querySelector(".med-dur").value.trim(),
        instructions: tr.querySelector(".med-inst").value.trim(),
        quantity: Number(tr.querySelector(".med-qty").value || 1),
      }))
      .filter((i) => i.medicine_name);

    const rxId = form.dataset.rxId;
    try {
      const res = rxId
        ? await api.patch(`/api/v1/prescriptions/${rxId}/`, payload)
        : await api.post("/api/v1/prescriptions/", payload);
      const saved = res.data || res;
      toast.success("Prescription saved.");
      window.location.href = `/prescriptions/${saved.id}/`;
    } catch (err) {
      toast.error(err.message);
    }
  });
}

document.getElementById("btnSendToOptical")?.addEventListener("click", async (e) => {
  const id = e.target.dataset.rxId;
  try {
    const res = await api.post(`/api/v1/prescriptions/${id}/send-to-optical/`, {});
    toast.success(res.message || "Sent to optical.");
    if (res.data?.order_id) window.location.href = `/optical/orders/${res.data.order_id}/`;
  } catch (err) {
    toast.error(err.message);
  }
});
