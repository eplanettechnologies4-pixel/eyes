import { api } from "../core/api.js";
import { toast } from "../core/toast.js";
import { escapeHtml, formatPKR } from "../core/utils.js";

let chart = null;

function buildUrl(fmt = "") {
  const type = document.getElementById("repType").value;
  const preset = document.getElementById("repPreset").value;
  const doc = document.getElementById("repDoctor").value;
  const u = new URL(`/api/v1/reports/${type}/`, window.location.origin);
  u.searchParams.set("preset", preset);
  if (doc) u.searchParams.set("doctor", doc);
  if (fmt) u.searchParams.set("format", fmt);
  return u.toString();
}

async function runReport() {
  const type = document.getElementById("repType").value;
  const body = document.getElementById("repSummaryBody");
  try {
    const res = await api.get(buildUrl());
    const d = res.data;
    let labels = [];
    let values = [];
    let html = "";

    if (type === "patients") {
      html = `<div class="fs-5 fw-bold mb-2">Total Registered: ${d.total}</div>`;
      labels = (d.by_gender || []).map((x) => x.gender);
      values = (d.by_gender || []).map((x) => x.count);
    } else if (type === "appointments") {
      html = `<div class="fs-5 fw-bold mb-2">Total Appointments: ${d.total}</div>`;
      labels = (d.by_status || []).map((x) => x.status);
      values = (d.by_status || []).map((x) => x.count);
    } else if (type === "revenue") {
      html = `<div class="fs-5 fw-bold text-success mb-2">Total Collected: ${formatPKR(d.total_collected)}</div>`;
      labels = (d.by_method || []).map((x) => x.method);
      values = (d.by_method || []).map((x) => Number(x.total));
    } else if (type === "optical") {
      html = `<div class="fs-5 fw-bold mb-1">Orders: ${d.total_orders}</div><div>Total Sales: <strong>${formatPKR(d.total_sales)}</strong></div><div>Est. Margin: <strong class="text-success">${formatPKR(d.estimated_margin)}</strong></div>`;
      labels = (d.by_status || []).map((x) => x.status);
      values = (d.by_status || []).map((x) => x.count);
    } else if (type === "expenses") {
      html = `<div class="fs-5 fw-bold text-danger mb-2">Total Expenses: ${formatPKR(d.total_expenses)}</div>`;
      labels = (d.by_category || []).map((x) => x.category);
      values = (d.by_category || []).map((x) => Number(x.total));
    } else if (type === "profit-loss") {
      html = `
        <table class="table table-bordered small">
          <tr><td>Gross Collections</td><td class="text-end tabular-nums">${formatPKR(d.gross_income)}</td></tr>
          <tr><td>Refunds</td><td class="text-end tabular-nums text-danger">${formatPKR(d.refunds)}</td></tr>
          <tr><td>Net Income</td><td class="text-end tabular-nums fw-semibold">${formatPKR(d.net_income)}</td></tr>
          <tr><td>Operating Expenses</td><td class="text-end tabular-nums text-danger">${formatPKR(d.expenses)}</td></tr>
          <tr class="table-light fw-bold"><td>Net Profit / Loss</td><td class="text-end tabular-nums text-success">${formatPKR(d.net_profit)}</td></tr>
        </table>`;
      labels = ["Net Income", "Expenses", "Net Profit"];
      values = [Number(d.net_income), Number(d.expenses), Number(d.net_profit)];
    }

    if (labels.length && type !== "profit-loss") {
      html += `<ul class="list-group list-group-flush mt-2">${labels.map((l, i) => `<li class="list-group-item d-flex justify-content-between px-0"><span>${escapeHtml(l)}</span><strong class="tabular-nums">${values[i]}</strong></li>`).join("")}</ul>`;
    }
    body.innerHTML = html;

    const canvas = document.getElementById("repChartCanvas");
    if (canvas && window.Chart) {
      if (chart) chart.destroy();
      chart = new window.Chart(canvas, {
        type: type === "appointments" ? "doughnut" : "bar",
        data: {
          labels,
          datasets: [{ label: type.toUpperCase(), data: values, backgroundColor: ["#16845B", "#3B82F6", "#F59E0B", "#DC5252", "#183B2D", "#84918A"] }],
        },
        options: { responsive: true, maintainAspectRatio: false },
      });
    }
  } catch (err) {
    toast.error(err.message);
  }
}

document.getElementById("btnRunReport")?.addEventListener("click", runReport);
document.getElementById("repType")?.addEventListener("change", runReport);
document.getElementById("repPreset")?.addEventListener("change", runReport);
document.getElementById("btnExportCsv")?.addEventListener("click", () => { window.location.href = buildUrl("csv"); });
document.getElementById("btnExportXlsx")?.addEventListener("click", () => { window.location.href = buildUrl("xlsx"); });
document.getElementById("btnExportPdf")?.addEventListener("click", () => { window.open(buildUrl("pdf"), "_blank"); });

document.addEventListener("DOMContentLoaded", runReport);
