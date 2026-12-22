"use strict";

const API_BASE = "/api/v1";

const state = {
  accessToken: sessionStorage.getItem("sf_access") || "",
  refreshToken: sessionStorage.getItem("sf_refresh") || "",
  orgId: sessionStorage.getItem("sf_org_id") || "",
};

const els = {
  authSection: document.getElementById("auth-section"),
  dashboardSection: document.getElementById("dashboard-section"),
  loginForm: document.getElementById("login-form"),
  orgSelect: document.getElementById("org-select"),
  logoutBtn: document.getElementById("logout-btn"),
  kpiSkus: document.getElementById("kpi-skus"),
  kpiValuation: document.getElementById("kpi-valuation"),
  kpiLowStock: document.getElementById("kpi-low-stock"),
  balancesTbody: document.getElementById("balances-tbody"),
  poTbody: document.getElementById("po-tbody"),
  movementModal: document.getElementById("movement-modal"),
  movementForm: document.getElementById("movement-form"),
  openMovementBtn: document.getElementById("open-movement-btn"),
  closeMovementBtn: document.getElementById("close-movement-btn"),
  toast: document.getElementById("toast"),
};

function showToast(message) {
  els.toast.textContent = message;
  els.toast.hidden = false;
  window.setTimeout(() => {
    els.toast.hidden = true;
  }, 3500);
}

async function apiFetch(path, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  if (state.accessToken) {
    headers.Authorization = `Bearer ${state.accessToken}`;
  }
  if (state.orgId) {
    headers["X-Organization-ID"] = state.orgId;
  }

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (response.status === 204) {
    return null;
  }
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "Request failed");
  }
  return data;
}

function createCell(text) {
  const td = document.createElement("td");
  td.textContent = String(text ?? "");
  return td;
}

async function loadDashboard() {
  if (!state.orgId) {
    return;
  }
  const [summary, balances, orders] = await Promise.all([
    apiFetch("/analytics/summary/"),
    apiFetch("/warehouses/balances/"),
    apiFetch("/procurement/orders/"),
  ]);

  els.kpiSkus.textContent = String(summary.active_skus);
  els.kpiValuation.textContent = `${summary.total_valuation} ${summary.currency}`;
  els.kpiLowStock.textContent = String(summary.low_stock_skus);

  els.balancesTbody.replaceChildren();
  for (const row of balances.results || []) {
    const tr = document.createElement("tr");
    tr.append(
      createCell(`${row.warehouse_code} (${row.warehouse_name})`),
      createCell(row.product_sku),
      createCell(row.product_name),
      createCell(`${row.quantity} ${row.product_unit}`),
      createCell(row.min_stock_level),
    );
    els.balancesTbody.appendChild(tr);
  }

  els.poTbody.replaceChildren();
  for (const po of orders.results || []) {
    const tr = document.createElement("tr");
    const actionCell = document.createElement("td");
    const nextAction =
      po.status === "DRAFT"
        ? { label: "Approve", path: "approve" }
        : po.status === "APPROVED"
          ? { label: "Order", path: "order" }
          : po.status === "ORDERED"
            ? { label: "Receive", path: "receive" }
            : null;

    if (nextAction) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn--secondary";
      btn.textContent = nextAction.label;
      btn.addEventListener("click", async () => {
        try {
          await apiFetch(`/procurement/orders/${po.id}/${nextAction.path}/`, { method: "POST" });
          showToast(`Order ${po.order_number}: ${nextAction.label} succeeded`);
          await loadDashboard();
        } catch (err) {
          showToast(err.message);
        }
      });
      actionCell.appendChild(btn);
    } else {
      actionCell.textContent = "—";
    }

    tr.append(
      createCell(po.order_number),
      createCell(po.supplier_name),
      createCell(po.warehouse_code),
      createCell(po.status),
      actionCell,
    );
    els.poTbody.appendChild(tr);
  }
}

async function initSession() {
  const me = await apiFetch("/auth/me/");
  els.orgSelect.replaceChildren();
  for (const m of me.memberships || []) {
    const opt = document.createElement("option");
    opt.value = m.organization_id;
    opt.textContent = `${m.organization_name} (${m.role})`;
    els.orgSelect.appendChild(opt);
  }
  if (!state.orgId && me.memberships.length > 0) {
    state.orgId = me.memberships[0].organization_id;
    sessionStorage.setItem("sf_org_id", state.orgId);
  }
  els.orgSelect.value = state.orgId;
  els.authSection.hidden = true;
  els.dashboardSection.hidden = false;
  els.logoutBtn.hidden = false;
  await loadDashboard();
}

els.loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const email = document.getElementById("login-email").value;
  const password = document.getElementById("login-password").value;
  try {
    const tokens = await apiFetch("/auth/token/", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    state.accessToken = tokens.access;
    state.refreshToken = tokens.refresh;
    sessionStorage.setItem("sf_access", state.accessToken);
    sessionStorage.setItem("sf_refresh", state.refreshToken);
    await initSession();
  } catch (err) {
    showToast(err.message);
  }
});

els.orgSelect.addEventListener("change", async () => {
  state.orgId = els.orgSelect.value;
  sessionStorage.setItem("sf_org_id", state.orgId);
  await loadDashboard();
});

els.logoutBtn.addEventListener("click", () => {
  sessionStorage.clear();
  state.accessToken = "";
  state.refreshToken = "";
  state.orgId = "";
  els.dashboardSection.hidden = true;
  els.logoutBtn.hidden = true;
  els.authSection.hidden = false;
});

els.openMovementBtn.addEventListener("click", () => els.movementModal.showModal());
els.closeMovementBtn.addEventListener("click", () => els.movementModal.close());

els.movementForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const mType = document.getElementById("mv-type").value;
  const product = document.getElementById("mv-product").value.trim();
  const warehouse = document.getElementById("mv-warehouse").value.trim();
  const quantity = document.getElementById("mv-qty").value;

  const payload = {
    movement_type: mType,
    product,
    quantity,
    ...(mType === "IN" ? { target_warehouse: warehouse } : { source_warehouse: warehouse }),
  };

  try {
    await apiFetch("/inventory/movements/", {
      method: "POST",
      headers: { "Idempotency-Key": crypto.randomUUID() },
      body: JSON.stringify(payload),
    });
    els.movementModal.close();
    showToast("Stock movement recorded");
    await loadDashboard();
  } catch (err) {
    showToast(err.message);
  }
});

if (state.accessToken) {
  initSession().catch(() => {
    sessionStorage.clear();
  });
}
