import { api } from "../core/api.js";
import { toast } from "../core/toast.js";
import { escapeHtml, formatPKR, statusBadge } from "../core/utils.js";

let revenueChart = null;

function renderDelta(elId, pct) {
  const el = document.getElementById(elId);
  if (!el) return;
  const num = Number(pct || 0);
  const cls = num >= 0 ? "text-success" : "text-danger";
  const arrow = num >= 0 ? "▲" : "▼";
  el.className = `small mt-1 ${cls}`;
  el.textContent = `${arrow} ${Math.abs(num)}% vs yesterday`;
}

async function loadSummary() {
  const res = await api.get("/api/v1/dashboard/summary/");
  const d = res.data;
  document.getElementById("kpiTotalPatients").textContent = d.total_patients;
  document.getElementById("kpiPatientsSub").textContent = `+${d.new_patients_month} this month`;
  document.getElementById("kpiTodayAppts").textContent = d.today_appointments;
  renderDelta("kpiApptsDelta", d.appointments_delta);
  document.getElementById("kpiTodayRev").textContent = formatPKR(d.today_revenue);
  renderDelta("kpiRevDelta", d.revenue_delta);
  document.getElementById("kpiWaiting").textContent = d.waiting_patients;
  document.getElementById("kpiConsults").textContent = d.completed_consultations;
  renderDelta("kpiConsultsDelta", d.consultations_delta);
  document.getElementById("kpiOutstanding").textContent = formatPKR(d.outstanding_payments);
  document.getElementById("kpiOutstandingCount").textContent = `${d.outstanding_count} open invoices`;
}

async function loadFlow() {
  const res = await api.get("/api/v1/dashboard/patient-flow/");
  const d = res.data;
  Object.entries(d).forEach(([k, v]) => {
    const el = document.querySelector(`[data-flow="${k}"]`);
    if (el) el.textContent = v;
  });
}

async function loadRevenueChart(range = "daily") {
  const res = await api.get(`/api/v1/dashboard/revenue/?range=${range}`);
  const { labels, values } = res.data;
  const canvas = document.getElementById("vcRevenueChart");
  if (!canvas || !window.Chart) return;
  if (revenueChart) revenueChart.destroy();
  revenueChart = new window.Chart(canvas, {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: "Revenue (PKR)",
          data: values,
          borderColor: "#16845B",
          backgroundColor: "rgba(22, 132, 91, 0.12)",
          fill: true,
          tension: 0.35,
          pointRadius: 3,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true } },
    },
  });
}

async function loadSchedule() {
  const res = await api.get("/api/v1/dashboard/schedule/");
  const body = document.getElementById("vcDashScheduleBody");
  const rows = res.data || [];
  if (!rows.length) {
    body.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-muted">No appointments scheduled for today.</td></tr>`;
    return;
  }
  body.innerHTML = rows
    .map(
      (a) => `
      <tr>
        <td class="tabular-nums fw-medium">${escapeHtml(a.start_time.slice(0, 5))}</td>
        <td><a href="/patients/${a.patient}/" class="text-decoration-none fw-medium text-dark">${escapeHtml(a.patient_name)}</a><div class="small text-muted">${escapeHtml(a.patient_code)}</div></td>
        <td>${escapeHtml(a.doctor_name)}</td>
        <td>${escapeHtml(a.appointment_type)}</td>
        <td>${statusBadge(a.status)}</td>
        <td>
          ${a.status === "Scheduled" || a.status === "Confirmed"
            ? `<button class="vc-btn vc-btn-outline vc-btn-sm" data-checkin="${a.id}">Check In</button>`
            : `<a href="/patients/${a.patient}/" class="vc-btn vc-btn-ghost vc-btn-sm">View</a>`}
        </td>
      </tr>`
    )
    .join("");

  body.querySelectorAll("[data-checkin]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        const r = await api.post(`/api/v1/appointments/${btn.dataset.checkin}/check-in/`, {});
        toast.success(r.message || "Checked in.");
        loadSchedule();
        loadFlow();
        loadSummary();
      } catch (err) {
        toast.error(err.message);
      }
    });
  });
}

async function loadPendingPayments() {
  const res = await api.get("/api/v1/dashboard/pending-payments/");
  const el = document.getElementById("vcPendingPaymentsList");
  const list = res.data || [];
  if (!list.length) {
    el.innerHTML = `<div class="text-muted small py-3 text-center">No pending balances.</div>`;
    return;
  }
  el.innerHTML = list
    .map(
      (i) => `
      <div class="p-2 px-3 rounded-3 border d-flex justify-content-between align-items-center gap-2">
        <div>
          <a href="/billing/invoices/${i.invoice_id}/" class="fw-medium text-dark text-decoration-none">${escapeHtml(i.patient_name)}</a>
          <div class="small text-muted">${escapeHtml(i.invoice_number)} &bull; ${statusBadge(i.status)}</div>
        </div>
        <div class="text-end">
          <div class="fw-bold text-danger tabular-nums small">${formatPKR(i.balance)}</div>
          <button class="vc-btn vc-btn-primary vc-btn-sm mt-1" data-collect-inv="${i.invoice_id}" data-label="${escapeHtml(i.invoice_number)} - ${escapeHtml(i.patient_name)}" data-bal="${i.balance}">Collect</button>
        </div>
      </div>`
    )
    .join("");

  el.querySelectorAll("[data-collect-inv]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.getElementById("qpInvoiceId").value = btn.dataset.collectInv;
      document.getElementById("qpInvoiceLabel").textContent = btn.dataset.label;
      document.getElementById("qpAmount").value = btn.dataset.bal;
      window.bootstrap.Modal.getOrCreateInstance(document.getElementById("vcQuickPayModal")).show();
    });
  });
}

async function loadOpticalAndLowStock() {
  const res = await api.get("/api/v1/dashboard/optical-overview/");
  const d = res.data;
  const tiles = [
    ["New", d.New, "/optical/orders/?status=New"],
    ["Processing", d.Processing, "/optical/orders/?status=Processing"],
    ["Ready", d.Ready, "/optical/orders/?status=Ready"],
    ["Delivered", d.Delivered, "/optical/orders/?status=Delivered"],
  ];
  document.getElementById("vcOpticalTiles").innerHTML = tiles
    .map(
      ([lbl, cnt, url]) => `
      <div class="col-6">
        <a href="${url}" class="d-block p-2 rounded-3 border text-decoration-none text-dark bg-light">
          <div class="small text-muted">${lbl}</div>
          <div class="fs-5 fw-bold tabular-nums">${cnt}</div>
        </a>
      </div>`
    )
    .join("");

  const lowEl = document.getElementById("vcDashLowStock");
  const low = d.low_stock || [];
  lowEl.innerHTML = low.length
    ? low
        .map(
          (p) => `
        <a href="/inventory/${p.id}/" class="p-2 rounded-3 border text-decoration-none text-dark d-flex justify-content-between align-items-center">
          <div><div class="fw-medium small">${escapeHtml(p.name)}</div><div class="text-muted" style="font-size:11px;">SKU: ${escapeHtml(p.sku)}</div></div>
          <span class="vc-badge vc-badge-danger">${p.stock_quantity} / ${p.minimum_stock}</span>
        </a>`
        )
        .join("")
    : `<div class="text-muted small py-3 text-center">All stock levels healthy.</div>`;
}

async function loadDoctorsAndActivity() {
  const [docRes, actRes] = await Promise.all([
    api.get("/api/v1/dashboard/doctors/"),
    api.get("/api/v1/dashboard/recent-activity/"),
  ]);

  document.getElementById("vcDashDoctors").innerHTML = (docRes.data || [])
    .map(
      (doc) => `
      <a href="/staff/doctors/${doc.id}/" class="p-2 rounded-3 border text-decoration-none text-dark d-flex justify-content-between align-items-center">
        <div>
          <div class="fw-medium small">${escapeHtml(doc.name)}</div>
          <div class="text-muted" style="font-size:11px;">${escapeHtml(doc.specialization)}</div>
        </div>
        <div class="text-end">
          <span class="vc-badge ${doc.is_available ? "vc-badge-success" : "vc-badge-muted"}">${doc.is_available ? "Available" : "Away"}</span>
          <div class="small text-muted mt-1">${doc.completed}/${doc.today_appointments} done</div>
        </div>
      </a>`
    )
    .join("");

  document.getElementById("vcDashActivity").innerHTML = (actRes.data || [])
    .map(
      (a) => `
      <a href="${escapeHtml(a.url)}" class="p-2 rounded-3 border text-decoration-none text-dark d-flex justify-content-between align-items-center">
        <div class="small text-truncate">${escapeHtml(a.title)}</div>
        <span class="vc-badge vc-badge-primary ms-2">${escapeHtml(a.type)}</span>
      </a>`
    )
    .join("");
}

document.getElementById("vcRevenueRangeGroup")?.addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-range]");
  if (!btn) return;
  document.querySelectorAll("#vcRevenueRangeGroup button").forEach((b) => b.classList.remove("active"));
  btn.classList.add("active");
  loadRevenueChart(btn.dataset.range);
});

document.getElementById("vcQuickPayForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const invId = document.getElementById("qpInvoiceId").value;
  try {
    await api.post(`/api/v1/invoices/${invId}/payments/`, {
      amount: document.getElementById("qpAmount").value,
      method: document.getElementById("qpMethod").value,
      reference_no: document.getElementById("qpRef").value,
    });
    toast.success("Payment collected.");
    window.bootstrap.Modal.getInstance(document.getElementById("vcQuickPayModal"))?.hide();
    loadSummary();
    loadPendingPayments();
  } catch (err) {
    toast.error(err.message);
  }
});

document.addEventListener("DOMContentLoaded", () => {
  loadSummary();
  loadFlow();
  loadRevenueChart("daily");
  loadSchedule();
  loadPendingPayments();
  loadOpticalAndLowStock();
  loadDoctorsAndActivity();
});
