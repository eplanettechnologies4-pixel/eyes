import { api } from "../core/api.js";
import { ServerTable } from "../core/table.js";
import { toast } from "../core/toast.js";
import { escapeHtml, formatPKR } from "../core/utils.js";

async function loadSummary() {
  const res = await api.get("/api/v1/expenses/summary/");
  const d = res.data;
  document.getElementById("finIncome").textContent = formatPKR(d.total_income);
  document.getElementById("finExpenses").textContent = formatPKR(d.total_expenses);
  document.getElementById("finNet").textContent = formatPKR(d.net_operating_balance);
  document.getElementById("finRec").textContent = formatPKR(d.outstanding_receivables);
  document.getElementById("finOpt").textContent = formatPKR(d.optical_sales);
}

const table = new ServerTable({
  containerId: "expensesTableContainer",
  endpoint: "/api/v1/expenses/",
  searchInputId: "expSearchInput",
  filterSelectors: [".vc-exp-filter"],
  columns: [
    { label: "Expense ID", render: (r) => `<span class="fw-semibold">${escapeHtml(r.expense_id)}</span>` },
    { label: "Date", sortKey: "date", render: (r) => escapeHtml(r.date) },
    { label: "Category", render: (r) => `<span class="vc-badge vc-badge-muted">${escapeHtml(r.category)}</span>` },
    { label: "Description", render: (r) => escapeHtml(r.description) },
    { label: "Paid To", render: (r) => escapeHtml(r.paid_to || "-") },
    { label: "Method", render: (r) => escapeHtml(r.payment_method) },
    { label: "Amount", sortKey: "amount", render: (r) => `<span class="tabular-nums fw-semibold text-danger">${formatPKR(r.amount)}</span>` },
  ],
});

document.getElementById("addExpenseForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  try {
    await api.post("/api/v1/expenses/", Object.fromEntries(fd.entries()));
    toast.success("Expense recorded.");
    window.bootstrap.Modal.getInstance(document.getElementById("addExpenseModal"))?.hide();
    e.target.reset();
    table.load();
    loadSummary();
  } catch (err) {
    toast.error(err.message);
  }
});

loadSummary();
table.load();
