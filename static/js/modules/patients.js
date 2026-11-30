import { api } from "../core/api.js";
import { applyFieldErrors, clearFieldErrors } from "../core/form.js";
import { ServerTable } from "../core/table.js";
import { toast } from "../core/toast.js";
import { escapeHtml, formatPKR, statusBadge } from "../core/utils.js";

// List page
if (document.getElementById("patientsTableContainer")) {
  const table = new ServerTable({
    containerId: "patientsTableContainer",
    endpoint: "/api/v1/patients/",
    searchInputId: "patientSearchInput",
    filterSelectors: [".vc-patient-filter"],
    columns: [
      { label: "Patient ID", sortKey: "patient_id", render: (r) => `<a href="/patients/${r.id}/" class="fw-semibold text-decoration-none">${escapeHtml(r.patient_id)}</a>` },
      { label: "Full Name", sortKey: "full_name", render: (r) => `<div class="fw-medium">${escapeHtml(r.full_name)}</div><div class="small text-muted">${escapeHtml(r.city)}</div>` },
      { label: "Gender / Age", render: (r) => `${escapeHtml(r.gender)} / ${r.age ?? "-"}` },
      { label: "Phone", render: (r) => escapeHtml(r.phone) },
      { label: "Last Visit", render: (r) => escapeHtml(r.last_visit_date || "-") },
      { label: "Doctor", render: (r) => escapeHtml(r.assigned_doctor_name || "-") },
      { label: "Balance", render: (r) => `<span class="tabular-nums ${Number(r.outstanding_balance) > 0 ? "text-danger fw-semibold" : "text-muted"}">${formatPKR(r.outstanding_balance)}</span>` },
      { label: "Status", render: (r) => statusBadge(r.status) },
      {
        label: "Actions",
        render: (r) => `
          <div class="d-flex gap-1">
            <a href="/patients/${r.id}/" class="vc-btn vc-btn-outline vc-btn-sm">View</a>
            <a href="/patients/${r.id}/edit/" class="vc-btn vc-btn-ghost vc-btn-sm">Edit</a>
          </div>`,
      },
    ],
    onRowClick: (row) => { window.location.href = `/patients/${row.id}/`; },
  });
  table.load();
}

// Create / Edit Form page
const form = document.getElementById("patientForm");
if (form) {
  const dobInput = document.getElementById("dobInput");
  const ageDisplay = document.getElementById("ageDisplay");
  const phoneInput = document.getElementById("phoneInput");
  const whatsappInput = document.getElementById("whatsappInput");
  const sameAsPhone = document.getElementById("sameAsPhone");
  const cnicInput = document.getElementById("cnicInput");
  const dupBox = document.getElementById("duplicateWarningBox");

  dobInput?.addEventListener("change", () => {
    if (!dobInput.value) { ageDisplay.value = ""; return; }
    const dob = new Date(dobInput.value);
    const today = new Date();
    let age = today.getFullYear() - dob.getFullYear();
    const m = today.getMonth() - dob.getMonth();
    if (m < 0 || (m === 0 && today.getDate() < dob.getDate())) age--;
    ageDisplay.value = `${Math.max(0, age)} yrs`;
  });

  sameAsPhone?.addEventListener("change", () => {
    if (sameAsPhone.checked) whatsappInput.value = phoneInput.value;
  });
  phoneInput?.addEventListener("input", () => {
    if (sameAsPhone?.checked) whatsappInput.value = phoneInput.value;
  });

  cnicInput?.addEventListener("input", () => {
    const d = cnicInput.value.replace(/\D/g, "").slice(0, 13);
    let out = d.slice(0, 5);
    if (d.length > 5) out += "-" + d.slice(5, 12);
    if (d.length > 12) out += "-" + d.slice(12, 13);
    cnicInput.value = out;
  });

  async function runDuplicateCheck() {
    const patientId = form.dataset.patientId;
    if (!phoneInput.value.trim() && !cnicInput.value.trim()) return;
    try {
      const res = await api.post("/api/v1/patients/check-duplicate/", {
        phone: phoneInput.value.trim(),
        cnic: cnicInput.value.trim(),
        exclude_id: patientId || null,
      });
      const matches = res.data?.matches || [];
      if (matches.length) {
        dupBox.classList.remove("d-none");
        dupBox.innerHTML = `<strong>Possible Duplicate Patient Found:</strong> ` +
          matches.map((m) => `<a href="/patients/${m.id}/" class="fw-semibold text-dark">${escapeHtml(m.patient_id)} - ${escapeHtml(m.full_name)} (${escapeHtml(m.phone)})</a>`).join(" | ") +
          ` <span class="ms-2">(Use existing patient or tick confirmation below.)</span>`;
      } else {
        dupBox.classList.add("d-none");
      }
    } catch {}
  }

  phoneInput?.addEventListener("blur", runDuplicateCheck);
  cnicInput?.addEventListener("blur", runDuplicateCheck);

  async function submitPatient(afterMode = "detail") {
    clearFieldErrors(form);
    const fd = new FormData(form);
    const payload = {
      full_name: fd.get("full_name"),
      father_husband_name: fd.get("father_husband_name"),
      gender: fd.get("gender"),
      date_of_birth: fd.get("date_of_birth") || null,
      phone: fd.get("phone"),
      whatsapp: fd.get("whatsapp"),
      cnic: fd.get("cnic"),
      email: fd.get("email"),
      city: fd.get("city"),
      address: fd.get("address"),
      assigned_doctor: fd.get("assigned_doctor") || null,
      patient_source: fd.get("patient_source"),
      referred_by: fd.get("referred_by"),
      status: fd.get("status"),
      registration_notes: fd.get("registration_notes"),
      confirm_not_duplicate: document.getElementById("confirmNotDuplicate")?.checked || false,
      medical_history: {
        allergies: fd.get("mh_allergies"),
        diabetes_history: fd.get("mh_diabetes_history"),
        bp_history: fd.get("mh_bp_history"),
        previous_eye_surgery: fd.get("mh_previous_eye_surgery"),
        current_medications: fd.get("mh_current_medications"),
        existing_eye_conditions: fd.get("mh_existing_eye_conditions"),
        previous_glasses: fd.get("mh_previous_glasses"),
        medical_notes: fd.get("mh_medical_notes"),
      },
    };

    const patientId = form.dataset.patientId;
    try {
      const res = patientId
        ? await api.patch(`/api/v1/patients/${patientId}/`, payload)
        : await api.post("/api/v1/patients/", payload);
      const saved = res.data || res;
      toast.success(res.message || "Patient saved.");
      if (afterMode === "appt") {
        window.location.href = `/appointments/?new=1&patient=${saved.id}`;
      } else if (afterMode === "visit") {
        window.location.href = `/consultation/start/?patient=${saved.id}`;
      } else {
        window.location.href = `/patients/${saved.id}/`;
      }
    } catch (err) {
      if (err.fields) applyFieldErrors(form, err.fields);
      toast.error(err.message);
    }
  }

  form.addEventListener("submit", (e) => { e.preventDefault(); submitPatient("detail"); });
  document.getElementById("btnSaveAndAppt")?.addEventListener("click", () => submitPatient("appt"));
  document.getElementById("btnSaveAndVisit")?.addEventListener("click", () => submitPatient("visit"));
}
