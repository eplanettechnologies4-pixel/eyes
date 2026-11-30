import { api } from "../core/api.js";
import { toast } from "../core/toast.js";

document.getElementById("openCashForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await api.post("/api/v1/cash-register/open/", { opening_cash: document.getElementById("openingCashInput").value });
    toast.success("Cash register opened.");
    window.location.reload();
  } catch (err) {
    toast.error(err.message);
  }
});

document.getElementById("cashDepositForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await api.post("/api/v1/cash-register/deposit/", {
      amount: document.getElementById("depAmount").value,
      bank: document.getElementById("depBank").value,
      reference: document.getElementById("depRef").value,
    });
    toast.success("Deposit recorded.");
    window.location.reload();
  } catch (err) {
    toast.error(err.message);
  }
});

document.getElementById("closeCashForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await api.post("/api/v1/cash-register/close/", {
      actual_cash: document.getElementById("actualCashInput").value,
      notes: document.getElementById("closingNotesInput").value,
    });
    toast.success("Day closed and locked.");
    window.location.reload();
  } catch (err) {
    toast.error(err.message);
  }
});

document.getElementById("cashAdjForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("adjDayId").value;
  try {
    await api.post(`/api/v1/cash-register/${id}/adjust/`, {
      amount: document.getElementById("adjAmount").value,
      reason: document.getElementById("adjReason").value,
    });
    toast.success("Adjustment recorded.");
    window.location.reload();
  } catch (err) {
    toast.error(err.message);
  }
});
