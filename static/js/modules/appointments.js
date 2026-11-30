import { api } from "../core/api.js";
import { ServerTable } from "../core/table.js";
import { toast } from "../core/toast.js";
import { debounce, escapeHtml, statusBadge } from "../core/utils.js";

let calendar = null;

const table = new ServerTable({
  containerId: "apptTableContainer",
  endpoint: "/api/v1/appointments/",
  searchInputId: "apptSearchInput",
  filterSelectors: [".vc-appt-filter"],
  columns: [
    { label: "Date & Time", sortKey: "date", render: (r) => `<div class="fw-medium tabular-nums">${escapeHtml(r.date)}</div><div class="small text-muted tabular-nums">${escapeHtml(r.start_time.slice(0, 5))} - ${escapeHtml(r.end_time.slice(0, 5))}</div>` },
    { label: "Patient", render: (r) => `<a href="/patients/${r.patient}/" class="fw-medium text-decoration-none">${escapeHtml(r.patient_name)}</a><div class="small text-muted">${escapeHtml(r.patient_code)}</div>` },
    { label: "Doctor", render: (r) => escapeHtml(r.doctor_name) },
    { label: "Type", render: (r) => escapeHtml(r.appointment_type) },
    { label: "Status", render: (r) => statusBadge(r.status) },
    {
      label: "Actions",
      render: (r) => `
        <div class="d-flex flex-wrap gap-1">
          ${["Scheduled", "Confirmed"].includes(r.status) ? `<button class="vc-btn vc-btn-primary vc-btn-sm" data-appt-action="check-in" data-id="${r.id}">Check In</button>` : ""}
          ${["Scheduled", "Confirmed"].includes(r.status) ? `<button class="vc-btn vc-btn-outline vc-btn-sm" data-appt-action="cancel" data-id="${r.id}">Cancel</button>` : ""}
          <a href="/appointments/${r.id}/print/" target="_blank" class="vc-btn vc-btn-ghost vc-btn-sm">Slip</a>
        </div>`,
    },
  ],
});

document.getElementById("apptTableContainer")?.addEventListener("click", async (e) => {
  const btn = e.target.closest("[data-appt-action]");
  if (!btn) return;
  const id = btn.dataset.id;
  const action = btn.dataset.apptAction;
  try {
    if (action === "check-in") {
      const res = await api.post(`/api/v1/appointments/${id}/check-in/`, {});
      toast.success(res.message || "Checked in.");
    } else if (action === "cancel") {
      await api.post(`/api/v1/appointments/${id}/cancel/`, { reason: "Cancelled from schedule" });
      toast.info("Appointment cancelled.");
    }
    table.load();
    calendar?.refetchEvents();
  } catch (err) {
    toast.error(err.message);
  }
});

function initCalendar() {
  const el = document.getElementById("vcFullCalendar");
  if (!el || !window.FullCalendar) return;
  calendar = new window.FullCalendar.Calendar(el, {
    initialView: "timeGridWeek",
    headerToolbar: { left: "prev,next today", center: "title", right: "dayGridMonth,timeGridWeek,timeGridDay" },
    slotMinTime: "08:00:00",
    slotMaxTime: "21:00:00",
    editable: true,
    height: 620,
    events: (info, success, failure) => {
      const doc = document.getElementById("apptDoctorFilter")?.value || "";
      api
        .get(`/api/v1/appointments/calendar/?start=${info.startStr}&end=${info.endStr}&doctor=${doc}`)
        .then((events) => success(events))
        .catch(failure);
    },
    eventDrop: async (info) => {
      const start = info.event.start;
      const dateStr = start.toISOString().slice(0, 10);
      const timeStr = start.toTimeString().slice(0, 5);
      try {
        await api.post(`/api/v1/appointments/${info.event.id}/reschedule/`, { date: dateStr, start_time: timeStr });
        toast.success("Appointment rescheduled.");
      } catch (err) {
        toast.error(err.message);
        info.revert();
      }
    },
  });
  calendar.render();
}

document.getElementById("btnViewCalendar")?.addEventListener("click", () => {
  document.getElementById("apptCalendarCard").classList.remove("d-none");
  document.getElementById("apptListCard").classList.add("d-none");
  document.getElementById("btnViewCalendar").classList.add("active");
  document.getElementById("btnViewList").classList.remove("active");
  calendar?.updateSize();
});

document.getElementById("btnViewList")?.addEventListener("click", () => {
  document.getElementById("apptCalendarCard").classList.add("d-none");
  document.getElementById("apptListCard").classList.remove("d-none");
  document.getElementById("btnViewList").classList.add("active");
  document.getElementById("btnViewCalendar").classList.remove("active");
  table.load();
});

document.getElementById("apptDoctorFilter")?.addEventListener("change", () => calendar?.refetchEvents());

// Patient autocomplete in booking modal
const patSearch = document.getElementById("apptPatientSearch");
const patResults = document.getElementById("apptPatientResults");
const patIdInput = document.getElementById("apptPatientId");

patSearch?.addEventListener(
  "input",
  debounce(async () => {
    const q = patSearch.value.trim();
    if (q.length < 2) { patResults.innerHTML = ""; return; }
    const res = await api.get(`/api/v1/patients/search/?q=${encodeURIComponent(q)}`);
    patResults.innerHTML = (res.data || [])
      .map(
        (p) => `<button type="button" class="list-group-item list-group-item-action small" data-pid="${p.id}" data-label="${escapeHtml(p.full_name)} (${escapeHtml(p.patient_id)})">${escapeHtml(p.full_name)} &bull; ${escapeHtml(p.patient_id)} &bull; ${escapeHtml(p.phone)}</button>`
      )
      .join("");
  }, 250)
);

patResults?.addEventListener("click", (e) => {
  const item = e.target.closest("[data-pid]");
  if (!item) return;
  patIdInput.value = item.dataset.pid;
  patSearch.value = item.dataset.label;
  patResults.innerHTML = "";
});

async function refreshSlots() {
  const doc = document.getElementById("apptDoctorSelect")?.value;
  const date = document.getElementById("apptDateInput")?.value;
  const box = document.getElementById("apptAvailableSlots");
  if (!doc || !date || !box) return;
  try {
    const res = await api.get(`/api/v1/appointments/availability/?doctor=${doc}&date=${date}`);
    const slots = res.data?.slots || [];
    box.innerHTML = slots.slice(0, 14).map((s) => `<button type="button" class="btn btn-outline-success btn-sm py-0 px-2" data-slot="${s}">${s}</button>`).join("") || `<span class="text-muted small">No free slots</span>`;
  } catch {}
}

document.getElementById("apptDoctorSelect")?.addEventListener("change", refreshSlots);
document.getElementById("apptDateInput")?.addEventListener("change", refreshSlots);
document.getElementById("apptAvailableSlots")?.addEventListener("click", (e) => {
  const b = e.target.closest("[data-slot]");
  if (b) document.getElementById("apptTimeInput").value = b.dataset.slot;
});

document.getElementById("apptForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  try {
    await api.post("/api/v1/appointments/", Object.fromEntries(fd.entries()));
    toast.success("Appointment booked.");
    window.bootstrap.Modal.getInstance(document.getElementById("apptModal"))?.hide();
    calendar?.refetchEvents();
    table.load();
  } catch (err) {
    toast.error(err.message);
  }
});

document.addEventListener("DOMContentLoaded", () => {
  initCalendar();
  const params = new URLSearchParams(window.location.search);
  if (params.get("new") === "1") {
    window.bootstrap.Modal.getOrCreateInstance(document.getElementById("apptModal")).show();
  }
  if (params.get("patient")) {
    patIdInput.value = params.get("patient");
    api.get(`/api/v1/patients/${params.get("patient")}/`).then((p) => {
      patSearch.value = `${p.full_name} (${p.patient_id})`;
    }).catch(() => {});
  }
});
