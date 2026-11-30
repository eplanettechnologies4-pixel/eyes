import { api } from "../core/api.js";
import { toast } from "../core/toast.js";
import { escapeHtml } from "../core/utils.js";

document.getElementById("settingsGeneralForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  try {
    await api.patch("/api/v1/settings/", {
      clinic_profile: {
        name: fd.get("clinic_name"),
        phone: fd.get("clinic_phone"),
        city: fd.get("clinic_city"),
        email: fd.get("clinic_email"),
        address: fd.get("clinic_address"),
      },
      patient_id_prefix: fd.get("patient_id_prefix"),
      invoice_prefix: fd.get("invoice_prefix"),
      default_appointment_minutes: Number(fd.get("default_appointment_minutes")),
    });
    toast.success("Clinic settings saved.");
  } catch (err) {
    toast.error(err.message);
  }
});

document.getElementById("settingsBillingForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  try {
    await api.patch("/api/v1/settings/", {
      default_consultation_fee: fd.get("default_consultation_fee"),
      max_discount_percent: fd.get("max_discount_percent"),
      default_tax_percent: fd.get("default_tax_percent"),
      tax_enabled: document.getElementById("chkTax").checked,
      allow_negative_stock: document.getElementById("chkNegStock").checked,
      prescription_footer: fd.get("prescription_footer"),
    });
    toast.success("Billing & Rx settings saved.");
  } catch (err) {
    toast.error(err.message);
  }
});

document.getElementById("addUserForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  try {
    await api.post("/api/v1/users/", Object.fromEntries(fd.entries()));
    toast.success("User created.");
    window.location.reload();
  } catch (err) {
    toast.error(err.message);
  }
});

const roleSel = document.getElementById("rolePermSelect");
const permBody = document.querySelector("#rolePermTable tbody");
const PERM_COLS = ["can_view", "can_create", "can_edit", "can_delete", "can_print", "can_export", "can_discount", "can_refund", "can_manage_payments"];

async function loadRolePerms() {
  if (!roleSel || !permBody) return;
  const res = await api.get(`/api/v1/roles/${roleSel.value}/permissions/`);
  const rows = res.data || [];
  permBody.innerHTML = rows
    .map(
      (r) => `
      <tr data-module="${escapeHtml(r.module)}">
        <td class="fw-medium">${escapeHtml(r.module_label)}</td>
        ${PERM_COLS.map((c) => `<td><input type="checkbox" class="form-check-input" data-perm="${c}" ${r[c] ? "checked" : ""}></td>`).join("")}
      </tr>`
    )
    .join("");
}

roleSel?.addEventListener("change", loadRolePerms);
if (roleSel) loadRolePerms();

document.getElementById("btnSaveRolePerms")?.addEventListener("click", async () => {
  const permissions = Array.from(permBody.querySelectorAll("tr")).map((tr) => {
    const obj = { module: tr.dataset.module };
    PERM_COLS.forEach((c) => { obj[c] = tr.querySelector(`[data-perm="${c}"]`).checked; });
    return obj;
  });
  try {
    await api.patch(`/api/v1/roles/${roleSel.value}/permissions/`, { permissions });
    toast.success("Role permissions updated.");
  } catch (err) {
    toast.error(err.message);
  }
});
