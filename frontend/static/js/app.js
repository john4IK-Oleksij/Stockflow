"use strict";

const API_BASE = "/api/v1";

const I18N = {
  pl: {
    authSubtitle: "Zaloguj się do panelu magazynowego",
    email: "E-mail",
    password: "Hasło",
    signIn: "Zaloguj się",
    registerTab: "Utwórz konto",
    registerBtn: "Zarejestruj się",
    fullName: "Imię i nazwisko",
    registeredOk: "Konto utworzone — logowanie...",
    addCategory: "Dodaj kategorię",
    addProduct: "Dodaj produkt",
    addWarehouse: "Dodaj magazyn",
    addSupplier: "Dodaj dostawcę",
    addOrder: "Nowe zamówienie zakupu",
    addMember: "Dodaj członka zespołu",
    editItem: "Edytuj",
    deleteItem: "Usuń",
    confirmDeleteTitle: "Potwierdź usunięcie",
    deletedOk: "Usunięto pomyślnie",
    changeRole: "Zmień rolę",
    changePasswordTitle: "Zmiana hasła",
    currentPassword: "Obecne hasło",
    newPassword: "Nowe hasło (min. 8 znaków)",
    passwordChanged: "Hasło zmienione — zaloguj się ponownie.",
    tempPasswordLabel: "Hasło (dla nowego konta)",
    inviteSent: "Zaproszenie wysłane na e-mail (ważne 15 min)",
    inviteCreatedNoSmtp: "Link zaproszenia (ważny 15 min):",
    inviteSubtitle: "Aktywuj konto z zaproszenia (ważne 15 min)",
    activateBtn: "Aktywuj konto",
    poApprove: "Zatwierdź",
    poOrder: "Zamów",
    poReceive: "Przyjmij na magazyn",
    address: "Adres",
    phone: "Telefon",
    costPrice: "Cena zakupu",
    fifoCost: "Koszt jedn. (FIFO)",
    category: "Kategoria",
    signOut: "Wyloguj",
    searchPlaceholder: "Szukaj SKU, nazwy...",
    themeToggle: "Jasny / Ciemny",
    navDashboard: "Panel",
    navProducts: "Produkty",
    navWarehouses: "Magazyny",
    navOrders: "Zakupy",
    navSuppliers: "Dostawcy",
    navMovements: "Ruch towarów",
    navAnalytics: "Analityka",
    navTeam: "Zespół",
    navAudit: "Dziennik zdarzeń",
    navSettings: "Ustawienia",
    kpiSkus: "Aktywne SKU",
    kpiValuation: "Wartość zapasów (FIFO)",
    kpiLowStock: "Niskie stany",
    kpiUnits: "Jednostki na stanie",
    newMovement: "Operacja magazynowa",
    exportCsv: "Eksport CSV",
    lowStockTitle: "Uwaga: niskie stany",
    recentOrdersTitle: "Ostatnie zamówienia zakupu",
    valuationByWhTitle: "Wartość wg magazynu",
    stockReportTitle: "Raport stanów magazynowych (HTML)",
    topMovingTitle: "Najczęściej wydawane (30 dni)",
    chartFlowTitle: "Ruch zapasów (IN vs OUT)",
    chartStructureTitle: "Struktura zapasów",
    chartTotal: "Łącznie",
    chartIn: "Przyjęcia (IN)",
    chartOut: "Wydania (OUT)",
    viewTable: "Tabela",
    viewCharts: "Wykresy",
    movementType: "Typ operacji",
    product: "Produkt",
    warehouse: "Magazyn",
    targetWarehouse: "Magazyn docelowy",
    quantity: "Ilość",
    cancel: "Anuluj",
    save: "Zapisz",
    sku: "SKU",
    name: "Nazwa",
    unit: "Jedn.",
    stock: "Stan",
    minLevel: "Minimum",
    deficit: "Deficyt",
    code: "Kod",
    status: "Status",
    action: "Akcja",
    supplier: "Dostawca",
    orderNumber: "Nr zamówienia",
    role: "Rola",
    date: "Data",
    actor: "Użytkownik",
    entity: "Obiekt",
    empty: "Brak danych",
    movementSaved: "Operacja magazynowa zapisana",
    exportReady: "Eksport CSV gotowy",
    orgSettingsTitle: "Ustawienia organizacji",
    orgName: "Nazwa firmy",
    orgSlug: "Slug (np. moja-firma)",
    createOrgTitle: "Utwórz pierwszą organizację",
    createOrgBtn: "Utwórz firmę",
    currency: "Waluta (3 znaki)",
    saved: "Zapisano zmiany",
    needOrderPrereqs: "Najpierw dodaj dostawcę, magazyn i produkt.",
    needMovementPrereqs: "Najpierw dodaj magazyn i produkt.",
    sessionExpired: "Sesja wygasła — zaloguj się ponownie.",
    onlyAvailablePrefix: "Dostępne na magazynie tylko:",
    noStockInWh: "Brak towarów na wybranym magazynie.",
    chartAll: "Ogólne",
    auditActions: {
      PO_APPROVED: "Zamówienie zatwierdzone",
      PO_ORDERED: "Zamówienie wysłane",
      PO_RECEIVED: "Przyjęto na magazyn",
      PO_CANCELLED: "Zamówienie anulowane",
      STOCK_ADJUSTED: "Korekta stanu",
      PRODUCT_UPDATED: "Edycja produktu",
      WAREHOUSE_UPDATED: "Edycja magazynu",
      SUPPLIER_UPDATED: "Edycja dostawcy",
    },
    auditEntities: {
      PurchaseOrder: "Zamówienie zakupu",
      StockBalance: "Stan magazynowy",
      Product: "Produkt",
      Warehouse: "Magazyn",
      Supplier: "Dostawca",
    },
    roles: {
      OWNER: "Właściciel",
      MANAGER: "Menedżer",
      VIEWER: "Obserwator",
    },
  },
  uk: {
    authSubtitle: "Увійдіть до складського кабінету",
    email: "E-mail",
    password: "Пароль",
    signIn: "Увійти",
    registerTab: "Реєстрація",
    registerBtn: "Зареєструватися",
    fullName: "Ім'я та прізвище",
    registeredOk: "Акаунт створено — входимо...",
    addCategory: "Додати категорію",
    addProduct: "Додати товар",
    addWarehouse: "Додати склад",
    addSupplier: "Додати постачальника",
    addOrder: "Нове замовлення постачальнику",
    addMember: "Додати учасника команди",
    editItem: "Редагувати",
    deleteItem: "Видалити",
    confirmDeleteTitle: "Підтвердіть видалення",
    deletedOk: "Успішно видалено",
    changeRole: "Змінити роль",
    changePasswordTitle: "Зміна пароля",
    currentPassword: "Поточний пароль",
    newPassword: "Новий пароль (мін. 8 символів)",
    passwordChanged: "Пароль змінено — увійдіть повторно.",
    tempPasswordLabel: "Пароль (для нового акаунта)",
    inviteSent: "Запрошення надіслано на e-mail (діє 15 хв)",
    inviteCreatedNoSmtp: "Посилання-запрошення (діє 15 хв):",
    inviteSubtitle: "Активуйте акаунт із запрошення (діє 15 хв)",
    activateBtn: "Активувати акаунт",
    poApprove: "Затвердити",
    poOrder: "Замовити",
    poReceive: "Прийняти на склад",
    address: "Адреса",
    phone: "Телефон",
    costPrice: "Ціна закупівлі",
    fifoCost: "Собівартість (FIFO)",
    category: "Категорія",
    signOut: "Вийти",
    searchPlaceholder: "Пошук SKU, назви...",
    themeToggle: "Світла / Темна",
    navDashboard: "Панель",
    navProducts: "Товари",
    navWarehouses: "Склади",
    navOrders: "Закупівлі",
    navSuppliers: "Постачальники",
    navMovements: "Рух товарів",
    navAnalytics: "Аналітика",
    navTeam: "Команда",
    navAudit: "Журнал дій",
    navSettings: "Налаштування",
    kpiSkus: "Активні SKU",
    kpiValuation: "Вартість залишків (FIFO)",
    kpiLowStock: "Низькі залишки",
    kpiUnits: "Одиниць на складі",
    newMovement: "Операція зі складом",
    exportCsv: "Експорт CSV",
    lowStockTitle: "Увага: низькі залишки",
    recentOrdersTitle: "Останні закупівлі",
    valuationByWhTitle: "Оцінка по складах",
    stockReportTitle: "Звіт по залишках на складах (HTML)",
    topMovingTitle: "Найбільше списань (30 днів)",
    chartFlowTitle: "Рух запасів (IN vs OUT)",
    chartStructureTitle: "Структура запасів",
    chartTotal: "Усього",
    chartIn: "Надходження (IN)",
    chartOut: "Витрата (OUT)",
    viewTable: "Таблиця",
    viewCharts: "Графіки",
    movementType: "Тип операції",
    product: "Товар",
    warehouse: "Склад",
    targetWarehouse: "Склад призначення",
    quantity: "Кількість",
    cancel: "Скасувати",
    save: "Зберегти",
    sku: "SKU",
    name: "Назва",
    unit: "Од.",
    stock: "Залишок",
    minLevel: "Мінімум",
    deficit: "Дефіцит",
    code: "Код",
    status: "Статус",
    action: "Дія",
    supplier: "Постачальник",
    orderNumber: "№ замовлення",
    role: "Роль",
    date: "Дата",
    actor: "Користувач",
    entity: "Сутність",
    empty: "Немає даних",
    movementSaved: "Операцію збережено",
    exportReady: "Експорт CSV готовий",
    orgSettingsTitle: "Налаштування організації",
    orgName: "Назва компанії",
    orgSlug: "Slug (напр. moja-firma)",
    createOrgTitle: "Створіть першу організацію",
    createOrgBtn: "Створити компанію",
    currency: "Валюта (3 літери)",
    saved: "Зміни збережено",
    needOrderPrereqs: "Спочатку додайте постачальника, склад і товар.",
    needMovementPrereqs: "Спочатку додайте склад і товар.",
    sessionExpired: "Сесія завершилася — увійдіть повторно.",
    onlyAvailablePrefix: "В наявності на складі лише:",
    chartAll: "Загальна",
    noStockInWh: "На обраному складі немає товарів у наявності.",
    auditActions: {
      PO_APPROVED: "Замовлення затверджено",
      PO_ORDERED: "Замовлення відправлено",
      PO_RECEIVED: "Прийнято на склад",
      PO_CANCELLED: "Замовлення скасовано",
      STOCK_ADJUSTED: "Коригування залишку",
      PRODUCT_UPDATED: "Редагування товару",
      WAREHOUSE_UPDATED: "Редагування складу",
      SUPPLIER_UPDATED: "Редагування постачальника",
    },
    auditEntities: {
      PurchaseOrder: "Замовлення закупівлі",
      StockBalance: "Залишок на складі",
      Product: "Товар",
      Warehouse: "Склад",
      Supplier: "Постачальник",
    },
    roles: {
      OWNER: "Власник",
      MANAGER: "Менеджер",
      VIEWER: "Спостерігач",
    },
  },
};

const state = {
  lang: localStorage.getItem("sf_lang") || "pl",
  theme: localStorage.getItem("sf_theme") || "light",
  accessToken: sessionStorage.getItem("sf_access") || "",
  refreshToken: sessionStorage.getItem("sf_refresh") || "",
  orgId: sessionStorage.getItem("sf_org_id") || "",
  currentRole: "",
  memberships: [],
  currentView: "dashboard",
  analyticsMode: "table",
  chartWarehouseId: "",
  chartMoveType: "ALL",
  search: "",
  products: [],
  warehouses: [],
  balances: [],
};

const els = {
  authScreen: document.getElementById("auth-screen"),
  appShell: document.getElementById("app-shell"),
  loginForm: document.getElementById("login-form"),
  registerForm: document.getElementById("register-form"),
  inviteForm: document.getElementById("invite-form"),
  tabLogin: document.getElementById("tab-login"),
  tabRegister: document.getElementById("tab-register"),
  entityModal: document.getElementById("entity-modal"),
  entityModalTitle: document.getElementById("entity-modal-title"),
  entityForm: document.getElementById("entity-form"),
  entityFormFields: document.getElementById("entity-form-fields"),
  closeEntityModal: document.getElementById("close-entity-modal"),
  orgSelect: document.getElementById("org-select"),
  viewTitle: document.getElementById("view-title"),
  viewContainer: document.getElementById("view-container"),
  globalSearch: document.getElementById("global-search"),
  langToggle: document.getElementById("lang-toggle"),
  themeToggle: document.getElementById("theme-toggle"),
  userLabel: document.getElementById("user-label"),
  logoutBtn: document.getElementById("logout-btn"),
  mvModal: document.getElementById("movement-modal"),
  mvForm: document.getElementById("movement-form"),
  mvType: document.getElementById("mv-type"),
  mvProduct: document.getElementById("mv-product"),
  mvWarehouse: document.getElementById("mv-warehouse"),
  mvTargetGroup: document.getElementById("mv-target-group"),
  mvTargetWarehouse: document.getElementById("mv-target-warehouse"),
  mvCostGroup: document.getElementById("mv-cost-group"),
  mvCost: document.getElementById("mv-cost"),
  closeMvModal: document.getElementById("close-mv-modal"),
  toast: document.getElementById("toast"),
};

function t(key) {
  return (I18N[state.lang] && I18N[state.lang][key]) || I18N.pl[key] || key;
}

function applyTheme() {
  document.documentElement.setAttribute("data-theme", state.theme);
}

function applyTranslations() {
  document.documentElement.lang = state.lang;
  for (const el of document.querySelectorAll("[data-i18n]")) {
    el.textContent = t(el.dataset.i18n);
  }
  for (const el of document.querySelectorAll("[data-i18n-placeholder]")) {
    el.placeholder = t(el.dataset.i18nPlaceholder);
  }
  for (const btn of els.langToggle.querySelectorAll(".lang-switch__btn")) {
    btn.classList.toggle("lang-switch__btn--active", btn.dataset.lang === state.lang);
  }
}

function showToast(msg, variant = "") {
  els.toast.textContent = msg;
  const text = String(msg || "").toLowerCase();
  const isErr =
    variant === "error" ||
    text.includes("error") ||
    text.includes("błąd") ||
    text.includes("помил") ||
    text.includes("nie znaleziono") ||
    text.includes("wyga") ||
    text.includes("немає") ||
    text.includes("лише:");
  els.toast.className = `toast${isErr ? " toast--error" : variant === "info" ? " toast--info" : ""}`;
  els.toast.hidden = false;
  window.setTimeout(() => {
    els.toast.hidden = true;
  }, 3800);
}

async function checkSystemHealth() {
  const dot = document.getElementById("health-dot");
  if (!dot) return;
  try {
    const res = await fetch("/healthz/", { cache: "no-store" });
    if (res.ok) {
      dot.className = "health-dot health-dot--ok";
      dot.title = state.lang === "uk" ? "Система: Онлайн (API + БД)" : "System: Online (API + DB)";
    } else {
      dot.className = "health-dot health-dot--err";
      dot.title = `System: HTTP ${res.status}`;
    }
  } catch {
    dot.className = "health-dot health-dot--err";
    dot.title = state.lang === "uk" ? "Система: Немає зв'язку" : "System: Offline";
  }
}

async function refreshAccessToken() {
  if (!state.refreshToken) return false;
  const res = await fetch(`${API_BASE}/auth/token/refresh/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh: state.refreshToken }),
  });
  if (!res.ok) return false;
  const data = await res.json();
  state.accessToken = data.access;
  sessionStorage.setItem("sf_access", data.access);
  if (data.refresh) {
    state.refreshToken = data.refresh;
    sessionStorage.setItem("sf_refresh", data.refresh);
  }
  return true;
}

async function apiFetch(path, options = {}, retried = false) {
  const { noRefresh = false, ...fetchOptions } = options;
  const headers = {
    ...(fetchOptions.body ? { "Content-Type": "application/json" } : {}),
    ...(fetchOptions.headers || {}),
  };
  if (state.accessToken) {
    headers.Authorization = `Bearer ${state.accessToken}`;
  }
  if (state.orgId) {
    headers["X-Organization-ID"] = state.orgId;
  }
  const res = await fetch(`${API_BASE}${path}`, { ...fetchOptions, headers });
  if (res.status === 401 && !noRefresh && !retried && !path.startsWith("/auth/")) {
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      return apiFetch(path, options, true);
    }
    sessionStorage.clear();
    state.accessToken = "";
    state.refreshToken = "";
    state.orgId = "";
    els.appShell.hidden = true;
    els.authScreen.hidden = false;
    throw new Error(t("sessionExpired"));
  }
  if (res.status >= 500) {
    window.location.href = `/error/${res.status}/`;
    throw new Error(`HTTP ${res.status} error.`);
  }
  if (res.status === 204) {
    return null;
  }
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.detail || JSON.stringify(data));
  }
  return data;
}

async function apiDownload(path, retried = false) {
  const headers = {};
  if (state.accessToken) headers.Authorization = `Bearer ${state.accessToken}`;
  if (state.orgId) headers["X-Organization-ID"] = state.orgId;
  const res = await fetch(`${API_BASE}${path}`, { headers });
  if (res.status === 401 && !retried) {
    const refreshed = await refreshAccessToken();
    if (refreshed) return apiDownload(path, true);
  }
  if (res.status >= 500) {
    window.location.href = `/error/${res.status}/`;
    throw new Error(`HTTP ${res.status} error.`);
  }
  if (!res.ok) {
    const data = await res.json();
    throw new Error(data.detail || JSON.stringify(data));
  }
  return res.blob();
}

function wrapPasswordInput(input) {
  input.classList.add("password-field__input");
  const wrap = el("div", "password-field");
  const btn = el("button", "password-field__toggle");
  btn.type = "button";
  btn.setAttribute("aria-label", "Toggle password");
  btn.setAttribute("aria-pressed", "false");

  const svgNS = "http://www.w3.org/2000/svg";
  const closedSvg = document.createElementNS(svgNS, "svg");
  closedSvg.setAttribute("class", "password-field__icon password-field__icon--closed");
  closedSvg.setAttribute("viewBox", "0 0 24 24");
  closedSvg.setAttribute("width", "18");
  closedSvg.setAttribute("height", "18");
  closedSvg.setAttribute("fill", "none");
  closedSvg.setAttribute("stroke", "currentColor");
  closedSvg.setAttribute("stroke-width", "2");
  closedSvg.setAttribute("stroke-linecap", "round");
  closedSvg.setAttribute("stroke-linejoin", "round");
  for (const d of [
    "M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94",
    "M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19",
  ]) {
    const p = document.createElementNS(svgNS, "path");
    p.setAttribute("d", d);
    closedSvg.appendChild(p);
  }
  const line = document.createElementNS(svgNS, "line");
  line.setAttribute("x1", "1");
  line.setAttribute("y1", "1");
  line.setAttribute("x2", "23");
  line.setAttribute("y2", "23");
  closedSvg.appendChild(line);

  const openSvg = document.createElementNS(svgNS, "svg");
  openSvg.setAttribute("class", "password-field__icon password-field__icon--open");
  openSvg.setAttribute("viewBox", "0 0 24 24");
  openSvg.setAttribute("width", "18");
  openSvg.setAttribute("height", "18");
  openSvg.setAttribute("fill", "none");
  openSvg.setAttribute("stroke", "currentColor");
  openSvg.setAttribute("stroke-width", "2");
  openSvg.setAttribute("stroke-linecap", "round");
  openSvg.setAttribute("stroke-linejoin", "round");
  const op = document.createElementNS(svgNS, "path");
  op.setAttribute("d", "M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z");
  const oc = document.createElementNS(svgNS, "circle");
  oc.setAttribute("cx", "12");
  oc.setAttribute("cy", "12");
  oc.setAttribute("r", "3");
  openSvg.append(op, oc);

  btn.append(closedSvg, openSvg);
  btn.addEventListener("click", () => {
    const isHidden = input.type === "password";
    input.type = isHidden ? "text" : "password";
    btn.setAttribute("aria-pressed", String(isHidden));
  });
  wrap.append(input, btn);
  return wrap;
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) {
    node.className = className;
  }
  if (text !== undefined) {
    node.textContent = String(text);
  }
  return node;
}

function roleLabel(role) {
  const dict = I18N[state.lang] || I18N.pl;
  return (dict.roles && dict.roles[role]) || role;
}

function statusBadge(status) {
  const map = {
    RECEIVED: "badge--success",
    IN: "badge--success",
    APPROVED: "badge--info",
    ORDERED: "badge--warn",
    TRANSFER: "badge--info",
    OUT: "badge--warn",
    CANCELLED: "badge--danger",
    DRAFT: "badge--neutral",
  };
  return el("span", `badge ${map[status] || "badge--neutral"}`, status);
}

function buildTable(headers, rows) {
  const wrap = el("div", "table-wrap");
  const table = el("table", "table");
  const thead = document.createElement("thead");
  const trHead = document.createElement("tr");
  for (const h of headers) {
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = h;
    trHead.appendChild(th);
  }
  thead.appendChild(trHead);
  table.appendChild(thead);

  const tbody = document.createElement("tbody");
  if (rows.length === 0) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = headers.length;
    td.textContent = t("empty");
    tr.appendChild(td);
    tbody.appendChild(tr);
  } else {
    for (const cells of rows) {
      const tr = document.createElement("tr");
      for (const cell of cells) {
        const td = document.createElement("td");
        if (cell instanceof Node) {
          td.appendChild(cell);
        } else {
          td.textContent = String(cell ?? "");
        }
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }
  }
  table.appendChild(tbody);
  wrap.appendChild(table);
  return wrap;
}

function getAvailableQty(warehouseId, productId) {
  const match = state.balances.find(
    (b) => b.warehouse === warehouseId && b.product === productId,
  );
  return match ? Number(match.quantity) : 0;
}

function populateMovementProducts() {
  const mType = els.mvType.value;
  const whId = els.mvWarehouse.value;
  const prevVal = els.mvProduct.value;
  els.mvProduct.replaceChildren();

  let list = state.products;
  if (mType === "OUT" || mType === "TRANSFER") {
    list = state.products.filter((p) => getAvailableQty(whId, p.id) > 0);
  }

  for (const p of list) {
    const avail = getAvailableQty(whId, p.id);
    const label =
      mType === "OUT" || mType === "TRANSFER"
        ? `${p.sku} — ${p.name} (${avail} ${p.unit})`
        : `${p.sku} — ${p.name}`;
    const opt = el("option", "", label);
    opt.value = p.id;
    els.mvProduct.appendChild(opt);
  }
  if (list.some((p) => p.id === prevVal)) {
    els.mvProduct.value = prevVal;
  }
  const prod = state.products.find((p) => p.id === els.mvProduct.value);
  if (els.mvCost) {
    els.mvCost.value = prod && prod.default_cost_price ? prod.default_cost_price : "0.00";
  }
}

async function openMovementModal() {
  const [prods, whs, bals] = await Promise.all([
    apiFetch("/catalog/products/"),
    apiFetch("/warehouses/"),
    apiFetch("/warehouses/balances/?page_size=100"),
  ]);
  state.products = prods.results || [];
  state.warehouses = whs.results || [];
  state.balances = bals.results || [];
  if (state.products.length === 0 || state.warehouses.length === 0) {
    showToast(t("needMovementPrereqs"));
    return;
  }

  els.mvWarehouse.replaceChildren();
  els.mvTargetWarehouse.replaceChildren();
  for (const w of state.warehouses) {
    const o1 = el("option", "", `${w.code} — ${w.name}`);
    o1.value = w.id;
    els.mvWarehouse.appendChild(o1);
    const o2 = el("option", "", `${w.code} — ${w.name}`);
    o2.value = w.id;
    els.mvTargetWarehouse.appendChild(o2);
  }
  if (els.mvCostGroup) {
    els.mvCostGroup.hidden = els.mvType.value !== "IN";
  }
  populateMovementProducts();
  els.mvModal.showModal();
}

async function downloadCsvExport() {
  try {
    let job = await apiFetch("/analytics/exports/", {
      method: "POST",
      body: JSON.stringify({ format: "csv" }),
    });
    for (let attempt = 0; job.status === "PENDING" || job.status === "PROCESSING"; attempt += 1) {
      if (attempt >= 60) throw new Error("Export is taking longer than expected.");
      await new Promise((resolve) => window.setTimeout(resolve, 1000));
      job = await apiFetch(`/analytics/exports/${job.id}/`);
    }
    if (job.status !== "COMPLETED") throw new Error("Export generation failed.");
    const blob = await apiDownload(`/analytics/exports/${job.id}/download/`);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = job.file_name || "stockflow_export.csv";
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    showToast(`${t("exportReady")}: ${a.download}`);
  } catch (e) {
    showToast(e.message);
  }
}

const CHART_COLORS = [
  "#2563eb",
  "#7c3aed",
  "#0f766e",
  "#d97706",
  "#0284c7",
  "#4f46e5",
  "#ea580c",
  "#0891b2",
  "#c026d3",
  "#65a30d",
];

const warehouseColorMap = new Map();

function syncWarehouseColors(items) {
  if (!Array.isArray(items)) return;
  const codes = items
    .map((item) => String(item.code || item.warehouse_code || item.name || ""))
    .filter(Boolean)
    .sort();
  for (const code of codes) {
    if (!warehouseColorMap.has(code)) {
      warehouseColorMap.set(code, warehouseColorMap.size % CHART_COLORS.length);
    }
  }
}

function warehouseColorIndex(key) {
  const s = String(key || "");
  if (!s) return 0;
  if (!warehouseColorMap.has(s)) {
    warehouseColorMap.set(s, warehouseColorMap.size % CHART_COLORS.length);
  }
  return warehouseColorMap.get(s);
}

function renderWarehouseTag(code, name, address) {
  const idx = warehouseColorIndex(code || name);
  const hasTip = Boolean(address && String(address).trim());
  const tag = el("span", `wh-tag wh-tag--${idx}${hasTip ? " wh-tag--has-tip" : ""}`);
  tag.append(
    el("span", `chart-legend__dot chart-legend__dot--${idx}`),
    el("span", "", name ? `${code} — ${name}` : code),
  );
  if (hasTip) {
    tag.title = `${t("address")}: ${address}`;
  }
  return tag;
}

function buildDonutChart(valuation, totalStr, currency, onSelectWarehouse) {
  syncWarehouseColors(valuation);
  const wrap = el("div", "chart-donut");
  const svgNS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(svgNS, "svg");
  svg.setAttribute("class", "chart-donut__svg");
  svg.setAttribute("viewBox", "0 0 120 120");

  const r = 44;
  const circ = 2 * Math.PI * r;
  const total = valuation.reduce((acc, v) => acc + (Number(v.total_valuation) || 0), 0);

  const bg = document.createElementNS(svgNS, "circle");
  bg.setAttribute("cx", "60");
  bg.setAttribute("cy", "60");
  bg.setAttribute("r", String(r));
  bg.setAttribute("fill", "none");
  bg.setAttribute("stroke", "var(--border-color)");
  bg.setAttribute("stroke-width", "16");
  svg.appendChild(bg);

  let offset = 0;
  const legend = el("div", "chart-legend");
  valuation.forEach((v) => {
    const colorIdx = warehouseColorIndex(v.code || v.name);
    const val = Number(v.total_valuation) || 0;
    const pct = total > 0 ? (val / total) * 100 : 0;
    const isSelected = state.chartWarehouseId === v.warehouse_id;
    const isDim = Boolean(state.chartWarehouseId) && !isSelected;

    if (val > 0) {
      const seg = document.createElementNS(svgNS, "circle");
      const dash = (pct / 100) * circ;
      seg.setAttribute("cx", "60");
      seg.setAttribute("cy", "60");
      seg.setAttribute("r", String(r));
      seg.setAttribute("fill", "none");
      seg.setAttribute("stroke", CHART_COLORS[colorIdx]);
      seg.setAttribute("stroke-width", isSelected ? "19" : "16");
      seg.setAttribute("stroke-dasharray", `${dash} ${circ - dash}`);
      seg.setAttribute("stroke-dashoffset", String(-offset));
      seg.setAttribute("transform", "rotate(-90 60 60)");
      if (isDim) seg.setAttribute("opacity", "0.35");
      if (onSelectWarehouse) {
        seg.setAttribute("cursor", "pointer");
        seg.addEventListener("click", () => onSelectWarehouse(v.warehouse_id));
      }
      svg.appendChild(seg);
      offset += dash;
    }

    const row = el(
      "button",
      `chart-legend__item${isSelected ? " chart-legend__item--active" : ""}${isDim ? " chart-legend__item--dim" : ""}`,
    );
    row.type = "button";
    const left = el("span", "chart-legend__left");
    left.append(
      el("span", `chart-legend__dot chart-legend__dot--${colorIdx}`),
      el("span", "", `${v.code} — ${v.name}`),
    );
    row.append(left, el("strong", "", `${pct.toFixed(1)}%`));
    if (onSelectWarehouse) {
      row.addEventListener("click", () => onSelectWarehouse(v.warehouse_id));
    }
    legend.appendChild(row);
  });

  const cText = document.createElementNS(svgNS, "text");
  cText.setAttribute("x", "60");
  cText.setAttribute("y", "58");
  cText.setAttribute("text-anchor", "middle");
  cText.setAttribute("class", "chart-donut__center");
  cText.textContent = `${totalStr}`;
  const cSub = document.createElementNS(svgNS, "text");
  cSub.setAttribute("x", "60");
  cSub.setAttribute("y", "72");
  cSub.setAttribute("text-anchor", "middle");
  cSub.setAttribute("class", "chart-donut__sub");
  cSub.textContent = `${currency} (${t("chartTotal")})`;
  svg.append(cText, cSub);

  wrap.append(svg, legend);
  return wrap;
}

function buildMovementsBarChart(movements, valuation, onFilterChange) {
  const filtered = movements.filter((m) => {
    if (!state.chartWarehouseId) return true;
    return (
      m.source_warehouse === state.chartWarehouseId ||
      m.target_warehouse === state.chartWarehouseId
    );
  });

  const byDay = new Map();
  for (const m of filtered) {
    const day = m.created_at.slice(5, 10);
    if (!byDay.has(day)) byDay.set(day, { inQty: 0, outQty: 0 });
    const entry = byDay.get(day);
    const qty = Number(m.quantity) || 0;
    if (m.movement_type === "IN") entry.inQty += qty;
    if (m.movement_type === "OUT") entry.outQty += qty;
  }
  const days = Array.from(byDay.entries()).reverse().slice(-8);

  const wrap = el("div", "chart-bars");
  const leg = el("div", "chart-bars__legend");

  const btnAll = el(
    "button",
    `chart-bars__filter-btn${state.chartMoveType === "ALL" ? " chart-bars__filter-btn--active" : ""}`,
  );
  btnAll.type = "button";
  btnAll.append(el("span", "chart-legend__dot chart-legend__dot--all"), el("span", "", t("chartAll")));
  btnAll.addEventListener("click", () => {
    state.chartMoveType = "ALL";
    if (onFilterChange) onFilterChange();
  });

  const btnIn = el(
    "button",
    `chart-bars__filter-btn${state.chartMoveType === "IN" ? " chart-bars__filter-btn--active" : ""}${state.chartMoveType === "OUT" ? " chart-bars__filter-btn--dim" : ""}`,
  );
  btnIn.type = "button";
  btnIn.append(el("span", "chart-legend__dot chart-legend__dot--in"), el("span", "", t("chartIn")));
  btnIn.addEventListener("click", () => {
    state.chartMoveType = state.chartMoveType === "IN" ? "ALL" : "IN";
    if (onFilterChange) onFilterChange();
  });

  const btnOut = el(
    "button",
    `chart-bars__filter-btn${state.chartMoveType === "OUT" ? " chart-bars__filter-btn--active" : ""}${state.chartMoveType === "IN" ? " chart-bars__filter-btn--dim" : ""}`,
  );
  btnOut.type = "button";
  btnOut.append(el("span", "chart-legend__dot chart-legend__dot--out"), el("span", "", t("chartOut")));
  btnOut.addEventListener("click", () => {
    state.chartMoveType = state.chartMoveType === "OUT" ? "ALL" : "OUT";
    if (onFilterChange) onFilterChange();
  });

  leg.append(btnAll, btnIn, btnOut);

  if (state.chartWarehouseId && Array.isArray(valuation)) {
    const activeWh = valuation.find((v) => v.warehouse_id === state.chartWarehouseId);
    if (activeWh) {
      const chip = el("button", "chart-filter-chip", `${activeWh.code} — ${activeWh.name} ×`);
      chip.type = "button";
      chip.addEventListener("click", () => {
        state.chartWarehouseId = "";
        if (onFilterChange) onFilterChange();
      });
      leg.appendChild(chip);
    }
  }
  wrap.appendChild(leg);

  if (days.length === 0) {
    wrap.appendChild(el("p", "", t("empty")));
    return wrap;
  }

  const showIn = state.chartMoveType !== "OUT";
  const showOut = state.chartMoveType !== "IN";
  const maxVal = Math.max(
    1,
    ...days.flatMap(([, d]) => [showIn ? d.inQty : 0, showOut ? d.outQty : 0]),
  );
  const svgNS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(svgNS, "svg");
  svg.setAttribute("class", "chart-bars__svg");
  const width = Math.max(320, days.length * 56);
  svg.setAttribute("viewBox", `0 0 ${width} 170`);

  days.forEach(([day, d], idx) => {
    const xBase = idx * 54 + 14;
    const hIn = Math.round((d.inQty / maxVal) * 125);
    const hOut = Math.round((d.outQty / maxVal) * 125);

    if (showIn) {
      const rIn = document.createElementNS(svgNS, "rect");
      rIn.setAttribute("x", String(showOut ? xBase : xBase + 9));
      rIn.setAttribute("y", String(140 - hIn));
      rIn.setAttribute("width", "16");
      rIn.setAttribute("height", String(Math.max(2, hIn)));
      rIn.setAttribute("rx", "3");
      rIn.setAttribute("fill", "#109963");
      svg.appendChild(rIn);
    }

    if (showOut) {
      const rOut = document.createElementNS(svgNS, "rect");
      rOut.setAttribute("x", String(showIn ? xBase + 19 : xBase + 9));
      rOut.setAttribute("y", String(140 - hOut));
      rOut.setAttribute("width", "16");
      rOut.setAttribute("height", String(Math.max(2, hOut)));
      rOut.setAttribute("rx", "3");
      rOut.setAttribute("fill", "#e11d48");
      svg.appendChild(rOut);
    }

    const lbl = document.createElementNS(svgNS, "text");
    lbl.setAttribute("x", String(xBase + 17));
    lbl.setAttribute("y", "160");
    lbl.setAttribute("text-anchor", "middle");
    lbl.setAttribute("class", "chart-bars__label");
    lbl.textContent = day;

    svg.appendChild(lbl);
  });

  wrap.appendChild(svg);
  return wrap;
}

function buildInteractiveChartsGrid(movementsList, valuation, totalValuation, currency) {
  const chartsGrid = el("div", "dashboard-grid");

  function renderCharts() {
    const flowPanel = el("section", "panel");
    const flowHeader = el("div", "panel__header");
    flowHeader.appendChild(el("h2", "panel__title", t("chartFlowTitle")));
    flowPanel.append(
      flowHeader,
      buildMovementsBarChart(movementsList, valuation, renderCharts),
    );

    const donutPanel = el("section", "panel");
    const donutHeader = el("div", "panel__header");
    donutHeader.appendChild(el("h2", "panel__title", t("chartStructureTitle")));
    donutPanel.append(
      donutHeader,
      buildDonutChart(valuation, totalValuation, currency, (whId) => {
        state.chartWarehouseId = state.chartWarehouseId === whId ? "" : whId;
        renderCharts();
      }),
    );

    chartsGrid.replaceChildren(flowPanel, donutPanel);
  }

  renderCharts();
  return chartsGrid;
}

async function renderDashboard() {
  const [summary, lowStock, valuation, orders, movements] = await Promise.all([
    apiFetch("/analytics/summary/"),
    apiFetch("/analytics/low-stock/"),
    apiFetch("/analytics/valuation-by-warehouse/"),
    apiFetch("/procurement/orders/"),
    apiFetch("/inventory/movements/?page_size=50"),
  ]);

  const toolbar = el("div", "toolbar");
  const grp = el("div", "toolbar__group");
  const mvBtn = el("button", "btn btn--primary", `+ ${t("newMovement")}`);
  mvBtn.type = "button";
  mvBtn.addEventListener("click", () => openMovementModal().catch((e) => showToast(e.message)));

  const expBtn = el("button", "btn", t("exportCsv"));
  expBtn.type = "button";
  expBtn.addEventListener("click", () => downloadCsvExport());
  grp.append(mvBtn, expBtn);
  toolbar.appendChild(grp);

  const kpis = el("div", "kpi-grid");
  const kpiItems = [
    [t("kpiSkus"), summary.active_skus],
    [t("kpiValuation"), `${summary.total_valuation} ${summary.currency}`],
    [t("kpiLowStock"), summary.low_stock_skus],
    [t("kpiUnits"), summary.total_stock_units],
  ];
  for (const [label, val] of kpiItems) {
    const card = el("article", "kpi-card");
    card.append(el("h2", "kpi-card__label", label), el("p", "kpi-card__value", val));
    kpis.appendChild(card);
  }

  const chartsGrid = buildInteractiveChartsGrid(
    movements.results || [],
    valuation,
    summary.total_valuation,
    summary.currency,
  );

  const grid = el("div", "dashboard-grid");

  // Low stock panel
  const lowPanel = el("section", "panel");
  lowPanel.append(
    el("div", "panel__header"),
    buildTable(
      [t("sku"), t("name"), t("stock"), t("minLevel"), t("deficit")],
      lowStock.slice(0, 6).map((r) => [
        r.sku,
        r.name,
        `${r.total_stock} ${r.unit}`,
        r.min_stock_level,
        el("span", "badge badge--danger", r.deficit),
      ]),
    ),
  );
  lowPanel.firstChild.appendChild(el("h2", "panel__title", t("lowStockTitle")));

  // Valuation bar panel
  const valPanel = el("section", "panel");
  const valHeader = el("div", "panel__header");
  valHeader.appendChild(el("h2", "panel__title", t("valuationByWhTitle")));
  const barList = el("div", "bar-list");
  const maxVal = Math.max(1, ...valuation.map((v) => Number(v.total_valuation) || 0));
  for (const v of valuation) {
    const row = el("div", "bar-list__row");
    const meta = el("div", "bar-list__meta");
    meta.append(
      el("span", "", `${v.code} — ${v.name}`),
      el("span", "", `${v.total_valuation} ${v.currency}`),
    );
    const track = el("div", "bar-list__track");
    const fill = el("div", "bar-list__fill");
    const pct = Math.round(((Number(v.total_valuation) || 0) / maxVal) * 100);
    fill.dataset.pct = String(pct);
    track.appendChild(fill);
    row.append(meta, track);
    barList.appendChild(row);
  }
  valPanel.append(valHeader, barList);

  grid.append(lowPanel, valPanel);

  // Recent orders
  const poPanel = el("section", "panel");
  const poHeader = el("div", "panel__header");
  poHeader.appendChild(el("h2", "panel__title", t("recentOrdersTitle")));
  poPanel.append(
    poHeader,
    buildTable(
      [t("orderNumber"), t("supplier"), t("warehouse"), t("status")],
      (orders.results || []).slice(0, 6).map((o) => [
        o.order_number,
        o.supplier_name,
        o.warehouse_code,
        statusBadge(o.status),
      ]),
    ),
  );

  els.viewContainer.replaceChildren(toolbar, kpis, chartsGrid, grid, poPanel);
}

function createEditButton(onClick) {
  const btn = el("button", "btn btn--sm btn--icon");
  btn.type = "button";
  btn.setAttribute("aria-label", t("editItem"));
  const svgNS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(svgNS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("width", "15");
  svg.setAttribute("height", "15");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "2");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  const p1 = document.createElementNS(svgNS, "path");
  p1.setAttribute("d", "M12 20h9");
  const p2 = document.createElementNS(svgNS, "path");
  p2.setAttribute("d", "M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z");
  svg.append(p1, p2);
  btn.appendChild(svg);
  btn.addEventListener("click", onClick);
  return btn;
}

function createDeleteButton(onClick) {
  const btn = el("button", "btn btn--sm btn--icon");
  btn.type = "button";
  btn.setAttribute("aria-label", t("deleteItem"));
  const svgNS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(svgNS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("width", "15");
  svg.setAttribute("height", "15");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "2");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  const p1 = document.createElementNS(svgNS, "polyline");
  p1.setAttribute("points", "3 6 5 6 21 6");
  const p2 = document.createElementNS(svgNS, "path");
  p2.setAttribute("d", "M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6");
  const p3 = document.createElementNS(svgNS, "path");
  p3.setAttribute("d", "M10 11v6M14 11v6");
  svg.append(p1, p2, p3);
  btn.appendChild(svg);
  btn.addEventListener("click", onClick);
  return btn;
}

function confirmDelete(label, onConfirm) {
  openEntityModal(`${t("confirmDeleteTitle")}: ${label}`, [], async () => {
    await onConfirm();
    showToast(t("deletedOk"));
    await renderCurrentView();
  });
}

function canEdit() {
  return state.currentRole === "OWNER" || state.currentRole === "MANAGER";
}

function isOwner() {
  return state.currentRole === "OWNER";
}

async function renderProducts() {
  const q = state.search ? `?search=${encodeURIComponent(state.search)}` : "";
  const data = await apiFetch(`/catalog/products/${q}`);
  const nodes = [];
  if (canEdit()) {
    const toolbar = el("div", "toolbar");
    const grp = el("div", "toolbar__group");
    const addProdBtn = el("button", "btn btn--primary", `+ ${t("addProduct")}`);
    addProdBtn.type = "button";
    addProdBtn.addEventListener("click", () => openProductModal().catch((e) => showToast(e.message)));
    const addCatBtn = el("button", "btn", `+ ${t("addCategory")}`);
    addCatBtn.type = "button";
    addCatBtn.addEventListener("click", () => openCategoryModal());
    grp.append(addProdBtn, addCatBtn);
    toolbar.appendChild(grp);
    nodes.push(toolbar);
  }

  const panel = el("section", "panel");
  const headers = canEdit()
    ? [t("sku"), t("name"), t("unit"), t("stock"), t("minLevel"), t("action")]
    : [t("sku"), t("name"), t("unit"), t("stock"), t("minLevel")];
  panel.appendChild(
    buildTable(
      headers,
      (data.results || []).map((p) => {
        const row = [p.sku, p.name, p.unit, p.total_stock, p.min_stock_level];
        if (canEdit()) {
          const actions = el("div", "toolbar__group");
          actions.appendChild(createEditButton(() => openProductModal(p).catch((e) => showToast(e.message))));
          if (isOwner()) {
            actions.appendChild(
              createDeleteButton(() =>
                confirmDelete(p.sku, () => apiFetch(`/catalog/products/${p.id}/`, { method: "DELETE" })),
              ),
            );
          }
          row.push(actions);
        }
        return row;
      }),
    ),
  );
  nodes.push(panel);
  els.viewContainer.replaceChildren(...nodes);
}

async function renderWarehouses() {
  const q = state.search ? `?search=${encodeURIComponent(state.search)}` : "";
  const [whs, bals] = await Promise.all([
    apiFetch(`/warehouses/${q}`),
    apiFetch("/warehouses/balances/"),
  ]);
  const nodes = [];
  if (canEdit()) {
    const toolbar = el("div", "toolbar");
    const addWhBtn = el("button", "btn btn--primary", `+ ${t("addWarehouse")}`);
    addWhBtn.type = "button";
    addWhBtn.addEventListener("click", () => openWarehouseModal());
    toolbar.appendChild(addWhBtn);
    nodes.push(toolbar);
  }

  const whList = whs.results || [];
  syncWarehouseColors(whList);
  const whByCode = new Map(whList.map((w) => [w.code, w]));

  const p1 = el("section", "panel");
  const whHeaders = canEdit()
    ? [t("code"), t("name"), t("address"), t("status"), t("action")]
    : [t("code"), t("name"), t("address"), t("status")];
  p1.appendChild(
    buildTable(
      whHeaders,
      whList.map((w) => {
        const row = [
          renderWarehouseTag(w.code, "", w.address),
          w.name,
          w.address || "—",
          w.is_active ? "ACTIVE" : "INACTIVE",
        ];
        if (canEdit()) {
          const actions = el("div", "toolbar__group");
          actions.appendChild(createEditButton(() => openWarehouseModal(w)));
          if (isOwner()) {
            actions.appendChild(
              createDeleteButton(() =>
                confirmDelete(w.code, () => apiFetch(`/warehouses/${w.id}/`, { method: "DELETE" })),
              ),
            );
          }
          row.push(actions);
        }
        return row;
      }),
    ),
  );
  const p2 = el("section", "panel");
  p2.appendChild(
    buildTable(
      [t("warehouse"), t("sku"), t("product"), t("stock"), t("minLevel")],
      (bals.results || []).map((b) => {
        const w = whByCode.get(b.warehouse_code);
        return [
          renderWarehouseTag(b.warehouse_code, w ? w.name : b.warehouse_name || "", w ? w.address : ""),
          b.product_sku,
          b.product_name,
          `${b.quantity} ${b.product_unit}`,
          b.min_stock_level,
        ];
      }),
    ),
  );
  nodes.push(p1, p2);
  els.viewContainer.replaceChildren(...nodes);
}

async function renderOrders() {
  const q = state.search ? `?search=${encodeURIComponent(state.search)}` : "";
  const data = await apiFetch(`/procurement/orders/${q}`);
  const toolbar = el("div", "toolbar");
  const addPoBtn = el("button", "btn btn--primary", `+ ${t("addOrder")}`);
  addPoBtn.type = "button";
  addPoBtn.addEventListener("click", () => openOrderModal().catch((e) => showToast(e.message)));
  toolbar.appendChild(addPoBtn);

  const panel = el("section", "panel");
  panel.appendChild(
    buildTable(
      [t("orderNumber"), t("supplier"), t("warehouse"), t("status"), t("action")],
      (data.results || []).map((o) => {
        const next =
          o.status === "DRAFT"
            ? { label: t("poApprove"), path: "approve" }
            : o.status === "APPROVED"
              ? { label: t("poOrder"), path: "order" }
              : o.status === "ORDERED"
                ? { label: t("poReceive"), path: "receive" }
                : null;
        let actionNode = "—";
        if (next) {
          const btn = el("button", "btn btn--sm btn--primary", next.label);
          btn.type = "button";
          btn.addEventListener("click", async () => {
            try {
              await apiFetch(`/procurement/orders/${o.id}/${next.path}/`, { method: "POST" });
              showToast(`${o.order_number}: ${next.label}`);
              await renderCurrentView();
            } catch (e) {
              showToast(e.message);
            }
          });
          actionNode = btn;
        }
        return [o.order_number, o.supplier_name, o.warehouse_code, statusBadge(o.status), actionNode];
      }),
    ),
  );
  els.viewContainer.replaceChildren(toolbar, panel);
}

async function renderSuppliers() {
  const q = state.search ? `?search=${encodeURIComponent(state.search)}` : "";
  const data = await apiFetch(`/procurement/suppliers/${q}`);
  const nodes = [];
  if (canEdit()) {
    const toolbar = el("div", "toolbar");
    const addSupBtn = el("button", "btn btn--primary", `+ ${t("addSupplier")}`);
    addSupBtn.type = "button";
    addSupBtn.addEventListener("click", () => openSupplierModal());
    toolbar.appendChild(addSupBtn);
    nodes.push(toolbar);
  }

  const panel = el("section", "panel");
  const supHeaders = canEdit() ? [t("name"), t("email"), t("status"), t("action")] : [t("name"), t("email"), t("status")];
  panel.appendChild(
    buildTable(
      supHeaders,
      (data.results || []).map((s) => {
        const row = [s.name, s.email || "—", s.is_active ? "ACTIVE" : "INACTIVE"];
        if (canEdit()) {
          const actions = el("div", "toolbar__group");
          actions.appendChild(createEditButton(() => openSupplierModal(s)));
          if (isOwner()) {
            actions.appendChild(
              createDeleteButton(() =>
                confirmDelete(s.name, () => apiFetch(`/procurement/suppliers/${s.id}/`, { method: "DELETE" })),
              ),
            );
          }
          row.push(actions);
        }
        return row;
      }),
    ),
  );
  nodes.push(panel);
  els.viewContainer.replaceChildren(...nodes);
}

async function renderMovements() {
  const data = await apiFetch("/inventory/movements/");
  const toolbar = el("div", "toolbar");
  const btn = el("button", "btn btn--primary", `+ ${t("newMovement")}`);
  btn.type = "button";
  btn.addEventListener("click", () => openMovementModal().catch((e) => showToast(e.message)));
  toolbar.appendChild(btn);

  const panel = el("section", "panel");
  panel.appendChild(
    buildTable(
      [t("date"), t("movementType"), t("sku"), t("quantity"), t("fifoCost"), t("actor")],
      (data.results || []).map((m) => [
        m.created_at.slice(0, 16).replace("T", " "),
        statusBadge(m.movement_type),
        m.product_sku,
        m.quantity,
        m.unit_cost !== null && m.unit_cost !== undefined ? m.unit_cost : "—",
        m.performed_by_email,
      ]),
    ),
  );
  els.viewContainer.replaceChildren(toolbar, panel);
}

async function renderAnalytics() {
  const [summary, top, val, bals, movements] = await Promise.all([
    apiFetch("/analytics/summary/"),
    apiFetch("/analytics/top-moving/?days=30"),
    apiFetch("/analytics/valuation-by-warehouse/"),
    apiFetch("/warehouses/balances/?page_size=100"),
    apiFetch("/inventory/movements/?page_size=50"),
  ]);
  const toolbar = el("div", "toolbar");
  const grp = el("div", "toolbar__group");
  const expBtn = el("button", "btn btn--primary", t("exportCsv"));
  expBtn.type = "button";
  expBtn.addEventListener("click", () => downloadCsvExport());

  const tabs = el("div", "segmented-tabs");
  const tableBtn = el(
    "button",
    `segmented-tabs__btn${state.analyticsMode === "table" ? " segmented-tabs__btn--active" : ""}`,
    t("viewTable"),
  );
  tableBtn.type = "button";
  tableBtn.addEventListener("click", () => {
    state.analyticsMode = "table";
    renderCurrentView();
  });

  const chartBtn = el(
    "button",
    `segmented-tabs__btn${state.analyticsMode === "charts" ? " segmented-tabs__btn--active" : ""}`,
    t("viewCharts"),
  );
  chartBtn.type = "button";
  chartBtn.addEventListener("click", () => {
    state.analyticsMode = "charts";
    renderCurrentView();
  });

  tabs.append(tableBtn, chartBtn);
  grp.append(tabs);
  toolbar.appendChild(grp);

  const footer = el("div", "analytics-footer");
  footer.appendChild(expBtn);

  if (state.analyticsMode === "charts") {
    const chartsGrid = buildInteractiveChartsGrid(
      movements.results || [],
      val,
      summary.total_valuation,
      summary.currency,
    );
    els.viewContainer.replaceChildren(toolbar, chartsGrid, footer);
    return;
  }

  syncWarehouseColors(val);
  const pReport = el("section", "panel");
  const hReport = el("div", "panel__header");
  hReport.appendChild(el("h2", "panel__title", t("stockReportTitle")));
  pReport.append(
    hReport,
    buildTable(
      [t("warehouse"), t("sku"), t("product"), t("unit"), t("stock"), t("minLevel")],
      (bals.results || []).map((b) => [
        renderWarehouseTag(b.warehouse_code, b.warehouse_name, ""),
        b.product_sku,
        b.product_name,
        b.product_unit,
        b.quantity,
        b.min_stock_level,
      ]),
    ),
  );

  const p1 = el("section", "panel");
  const h1 = el("div", "panel__header");
  h1.appendChild(el("h2", "panel__title", t("topMovingTitle")));
  p1.append(
    h1,
    buildTable(
      [t("sku"), t("name"), "OUT (30d)"],
      top.map((r) => [r.sku, r.name, `${r.total_out} ${r.unit}`]),
    ),
  );

  const p2 = el("section", "panel");
  const h2 = el("div", "panel__header");
  h2.appendChild(el("h2", "panel__title", t("valuationByWhTitle")));
  p2.append(
    h2,
    buildTable(
      [t("code"), t("name"), t("kpiUnits"), t("kpiValuation")],
      val.map((v) => [
        renderWarehouseTag(v.code, "", ""),
        v.name,
        v.total_units,
        `${v.total_valuation} ${v.currency}`,
      ]),
    ),
  );
  els.viewContainer.replaceChildren(toolbar, pReport, p1, p2, footer);
}

async function renderTeam() {
  let members = await apiFetch("/organizations/members/");
  if (state.search) {
    const term = state.search.toLowerCase();
    members = members.filter(
      (m) =>
        (m.email && m.email.toLowerCase().includes(term)) ||
        (m.full_name && m.full_name.toLowerCase().includes(term)) ||
        (m.role && m.role.toLowerCase().includes(term)),
    );
  }
  const nodes = [];
  if (state.currentRole === "OWNER") {
    const toolbar = el("div", "toolbar");
    const addMemBtn = el("button", "btn btn--primary", `+ ${t("addMember")}`);
    addMemBtn.type = "button";
    addMemBtn.addEventListener("click", () => openMemberModal());
    toolbar.appendChild(addMemBtn);
    nodes.push(toolbar);
  }

  const panel = el("section", "panel");
  const headers = isOwner()
    ? [t("email"), t("name"), t("role"), t("status"), t("action")]
    : [t("email"), t("name"), t("role"), t("status")];
  panel.appendChild(
    buildTable(
      headers,
      members.map((m) => {
        const row = [
          m.email,
          m.full_name || "—",
          statusBadge(roleLabel(m.role)),
          m.is_active ? "ACTIVE" : "INACTIVE",
        ];
        if (isOwner()) {
          const actions = el("div", "toolbar__group");
          actions.appendChild(
            createEditButton(() =>
              openEntityModal(
                `${t("changeRole")}: ${m.email}`,
                [
                  {
                    name: "role",
                    label: t("role"),
                    type: "select",
                    value: m.role,
                    options: [
                      { value: "MANAGER", label: roleLabel("MANAGER") },
                      { value: "VIEWER", label: roleLabel("VIEWER") },
                      { value: "OWNER", label: roleLabel("OWNER") },
                    ],
                  },
                ],
                async (v) => {
                  await apiFetch(`/organizations/members/${m.id}/`, {
                    method: "PATCH",
                    body: JSON.stringify({ role: v.role }),
                  });
                  showToast(t("saved"));
                  await renderCurrentView();
                },
              ),
            ),
          );
          actions.appendChild(
            createDeleteButton(() =>
              confirmDelete(m.email, () =>
                apiFetch(`/organizations/members/${m.id}/`, { method: "DELETE" }),
              ),
            ),
          );
          row.push(actions);
        }
        return row;
      }),
    ),
  );
  nodes.push(panel);
  els.viewContainer.replaceChildren(...nodes);
}

async function renderAudit() {
  const data = await apiFetch("/audit/logs/");
  const dict = I18N[state.lang] || I18N.pl;
  const panel = el("section", "panel");
  panel.appendChild(
    buildTable(
      [t("date"), t("action"), t("entity"), t("actor")],
      (data.results || []).map((a) => [
        a.created_at.slice(0, 16).replace("T", " "),
        statusBadge((dict.auditActions && dict.auditActions[a.action]) || a.action),
        (dict.auditEntities && dict.auditEntities[a.entity_type]) || a.entity_type,
        a.actor_email || "system",
      ]),
    ),
  );
  els.viewContainer.replaceChildren(panel);
}

async function renderSettings() {
  const org = await apiFetch("/organizations/current/");
  const nodes = [];

  const panel = el("section", "panel");
  panel.appendChild(el("h2", "panel__title", t("orgSettingsTitle")));
  const form = el("form", "form");
  const nameInput = el("input", "form__input");
  nameInput.value = org.name;
  nameInput.disabled = !isOwner();
  const currInput = el("input", "form__input");
  currInput.value = org.currency;
  currInput.maxLength = 3;
  currInput.disabled = !isOwner();

  const g1 = el("div", "form__group");
  g1.append(el("label", "form__label", t("orgName")), nameInput);
  const g2 = el("div", "form__group");
  g2.append(el("label", "form__label", t("currency")), currInput);
  form.append(g1, g2);

  if (isOwner()) {
    const saveBtn = el("button", "btn btn--primary", t("save"));
    saveBtn.type = "submit";
    form.appendChild(saveBtn);
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await apiFetch("/organizations/current/", {
          method: "PATCH",
          body: JSON.stringify({ name: nameInput.value, currency: currInput.value }),
        });
        showToast(t("saved"));
      } catch (err) {
        showToast(err.message);
      }
    });
  }
  panel.appendChild(form);
  nodes.push(panel);

  // Change password panel for all authenticated users
  const pwPanel = el("section", "panel");
  pwPanel.appendChild(el("h2", "panel__title", t("changePasswordTitle")));
  const pwForm = el("form", "form");
  const curPw = el("input", "form__input");
  curPw.type = "password";
  curPw.required = true;
  const newPw = el("input", "form__input");
  newPw.type = "password";
  newPw.minLength = 8;
  newPw.required = true;

  const pg1 = el("div", "form__group");
  pg1.append(el("label", "form__label", t("currentPassword")), wrapPasswordInput(curPw));
  const pg2 = el("div", "form__group");
  pg2.append(el("label", "form__label", t("newPassword")), wrapPasswordInput(newPw));
  const pwBtn = el("button", "btn btn--primary", t("save"));
  pwBtn.type = "submit";
  pwForm.append(pg1, pg2, pwBtn);

  pwForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiFetch("/auth/change-password/", {
        method: "POST",
        body: JSON.stringify({
          current_password: curPw.value,
          new_password: newPw.value,
        }),
      });
      showToast(t("passwordChanged"));
      sessionStorage.clear();
      state.accessToken = "";
      state.refreshToken = "";
      state.orgId = "";
      els.appShell.hidden = true;
      els.authScreen.hidden = false;
    } catch (err) {
      showToast(err.message);
    }
  });
  pwPanel.appendChild(pwForm);
  nodes.push(pwPanel);

  els.viewContainer.replaceChildren(...nodes);
}

const VIEW_RENDERERS = {
  dashboard: ["navDashboard", renderDashboard],
  products: ["navProducts", renderProducts],
  warehouses: ["navWarehouses", renderWarehouses],
  orders: ["navOrders", renderOrders],
  suppliers: ["navSuppliers", renderSuppliers],
  movements: ["navMovements", renderMovements],
  analytics: ["navAnalytics", renderAnalytics],
  team: ["navTeam", renderTeam],
  audit: ["navAudit", renderAudit],
  settings: ["navSettings", renderSettings],
};

function createLoader() {
  const wrap = el("div", "loader-wrap");
  wrap.setAttribute("role", "status");
  wrap.setAttribute("aria-label", "Loading");
  const container = el("div", "loader-square");
  for (const mod of ["one", "two", "three", "four"]) {
    const outer = el("div", `loader-square__outer loader-square__outer--${mod}`);
    const inner = el("div", `loader-square__inner loader-square__inner--${mod}`);
    outer.appendChild(inner);
    container.appendChild(outer);
  }
  const scaleWrap = el("div", "loader-scale");
  scaleWrap.appendChild(container);
  wrap.appendChild(scaleWrap);
  return wrap;
}

const SEARCHABLE_VIEWS = new Set(["products", "warehouses", "orders", "suppliers", "team"]);

let activeRenderSeq = 0;

async function renderCurrentView() {
  if (!state.orgId) {
    els.globalSearch.hidden = true;
    renderCreateOrgOnboarding();
    return;
  }
  els.globalSearch.hidden = !SEARCHABLE_VIEWS.has(state.currentView);
  const seq = ++activeRenderSeq;
  const [titleKey, fn] = VIEW_RENDERERS[state.currentView] || VIEW_RENDERERS.dashboard;
  els.viewTitle.textContent = t(titleKey);
  els.viewContainer.replaceChildren(createLoader());
  try {
    await fn();
  } catch (err) {
    if (seq === activeRenderSeq) {
      showToast(err.message);
    }
  }
}

function renderCreateOrgOnboarding() {
  els.viewTitle.textContent = t("createOrgTitle");
  const panel = el("section", "panel");
  panel.appendChild(el("h2", "panel__title", t("createOrgTitle")));

  const form = el("form", "form");
  const nameInput = el("input", "form__input");
  nameInput.required = true;
  const slugInput = el("input", "form__input");
  slugInput.required = true;
  const currInput = el("input", "form__input");
  currInput.value = "PLN";
  currInput.maxLength = 3;
  currInput.required = true;

  const g1 = el("div", "form__group");
  g1.append(el("label", "form__label", t("orgName")), nameInput);
  const g2 = el("div", "form__group");
  g2.append(el("label", "form__label", t("orgSlug")), slugInput);
  const g3 = el("div", "form__group");
  g3.append(el("label", "form__label", t("currency")), currInput);

  const btn = el("button", "btn btn--primary", t("createOrgBtn"));
  btn.type = "submit";
  form.append(g1, g2, g3, btn);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const org = await apiFetch("/organizations/", {
        method: "POST",
        body: JSON.stringify({
          name: nameInput.value.trim(),
          slug: slugInput.value.trim().toLowerCase().replace(/\s+/g, "-"),
          currency: currInput.value.trim().toUpperCase(),
        }),
      });
      state.orgId = org.id;
      sessionStorage.setItem("sf_org_id", org.id);
      showToast(t("saved"));
      await initSession();
    } catch (err) {
      showToast(err.message);
    }
  });

  panel.appendChild(form);
  els.viewContainer.replaceChildren(panel);
}

function syncCurrentRole() {
  const active = state.memberships.find((m) => m.organization_id === state.orgId);
  state.currentRole = active ? active.role : "";
  const auditBtn = document.querySelector('.sidebar__link[data-view="audit"]');
  if (auditBtn) {
    auditBtn.hidden = state.currentRole === "VIEWER";
  }
}

async function initSession() {
  const me = await apiFetch("/auth/me/");
  els.userLabel.textContent = me.email;
  state.memberships = me.memberships || [];
  els.orgSelect.replaceChildren();
  for (const m of state.memberships) {
    const opt = el("option", "", `${m.organization_name} (${roleLabel(m.role)})`);
    opt.value = m.organization_id;
    els.orgSelect.appendChild(opt);
  }
  els.authScreen.hidden = true;
  els.appShell.hidden = false;

  if (state.memberships.length === 0) {
    state.orgId = "";
    state.currentRole = "";
    sessionStorage.removeItem("sf_org_id");
    renderCreateOrgOnboarding();
    return;
  }

  if (!state.orgId || !state.memberships.some((m) => m.organization_id === state.orgId)) {
    state.orgId = state.memberships[0].organization_id;
    sessionStorage.setItem("sf_org_id", state.orgId);
  }
  els.orgSelect.value = state.orgId;
  syncCurrentRole();
  await renderCurrentView();
}

let currentEntitySubmit = null;

function openEntityModal(title, fieldDefs, onSubmit) {
  els.entityModalTitle.textContent = title;
  els.entityFormFields.replaceChildren();
  const inputs = {};
  for (const def of fieldDefs) {
    const grp = el("div", "form__group");
    grp.appendChild(el("label", "form__label", def.label));
    let field;
    if (def.type === "select") {
      field = el("select", "form__input");
      for (const opt of def.options || []) {
        const o = el("option", "", opt.label);
        o.value = opt.value;
        field.appendChild(o);
      }
      if (def.value !== undefined) field.value = def.value;
    } else {
      field = el("input", "form__input");
      field.type = def.type || "text";
      if (def.step) field.step = def.step;
      if (def.min !== undefined) field.min = def.min;
      if (def.value !== undefined) field.value = def.value;
    }
    if (def.required) field.required = true;
    inputs[def.name] = field;
    grp.appendChild(def.type === "password" ? wrapPasswordInput(field) : field);
    els.entityFormFields.appendChild(grp);
  }
  currentEntitySubmit = async () => {
    const values = {};
    for (const [k, node] of Object.entries(inputs)) {
      values[k] = node.value;
    }
    await onSubmit(values);
  };
  els.entityModal.showModal();
}

function openCategoryModal() {
  openEntityModal(t("addCategory"), [{ name: "name", label: t("name"), required: true }], async (v) => {
    await apiFetch("/catalog/categories/", { method: "POST", body: JSON.stringify({ name: v.name.trim() }) });
    showToast(t("saved"));
    await renderCurrentView();
  });
}

async function openProductModal(existing = null) {
  const cats = await apiFetch("/catalog/categories/");
  const catOpts = [{ value: "", label: "—" }, ...(cats.results || []).map((c) => ({ value: c.id, label: c.name }))];
  openEntityModal(
    existing ? t("editItem") : t("addProduct"),
    [
      { name: "sku", label: t("sku"), required: true, value: existing ? existing.sku : "" },
      { name: "name", label: t("name"), required: true, value: existing ? existing.name : "" },
      { name: "category", label: t("category"), type: "select", options: catOpts, value: existing && existing.category ? existing.category : "" },
      {
        name: "unit",
        label: t("unit"),
        type: "select",
        value: existing ? existing.unit : "pcs",
        options: [
          { value: "pcs", label: "pcs" },
          { value: "kg", label: "kg" },
          { value: "l", label: "l" },
          { value: "box", label: "box" },
        ],
      },
      { name: "min_stock_level", label: t("minLevel"), type: "number", step: "0.001", min: "0", value: existing ? existing.min_stock_level : "0" },
      { name: "default_cost_price", label: t("costPrice"), type: "number", step: "0.01", min: "0", value: existing ? existing.default_cost_price : "0.00" },
    ],
    async (v) => {
      const body = {
        sku: v.sku.trim(),
        name: v.name.trim(),
        unit: v.unit,
        min_stock_level: v.min_stock_level || "0",
        default_cost_price: v.default_cost_price || "0.00",
        category: v.category || null,
      };
      const url = existing ? `/catalog/products/${existing.id}/` : "/catalog/products/";
      await apiFetch(url, { method: existing ? "PATCH" : "POST", body: JSON.stringify(body) });
      showToast(t("saved"));
      await renderCurrentView();
    },
  );
}

function openWarehouseModal(existing = null) {
  openEntityModal(
    existing ? t("editItem") : t("addWarehouse"),
    [
      { name: "code", label: t("code"), required: true, value: existing ? existing.code : "" },
      { name: "name", label: t("name"), required: true, value: existing ? existing.name : "" },
      { name: "address", label: t("address"), value: existing ? existing.address : "" },
    ],
    async (v) => {
      const url = existing ? `/warehouses/${existing.id}/` : "/warehouses/";
      await apiFetch(url, {
        method: existing ? "PATCH" : "POST",
        body: JSON.stringify({ code: v.code.trim(), name: v.name.trim(), address: v.address.trim() }),
      });
      showToast(t("saved"));
      await renderCurrentView();
    },
  );
}

function openSupplierModal(existing = null) {
  openEntityModal(
    existing ? t("editItem") : t("addSupplier"),
    [
      { name: "name", label: t("name"), required: true, value: existing ? existing.name : "" },
      { name: "email", label: t("email"), type: "email", value: existing ? existing.email : "" },
      { name: "phone", label: t("phone"), value: existing ? existing.phone : "" },
    ],
    async (v) => {
      const url = existing ? `/procurement/suppliers/${existing.id}/` : "/procurement/suppliers/";
      await apiFetch(url, {
        method: existing ? "PATCH" : "POST",
        body: JSON.stringify({ name: v.name.trim(), email: v.email.trim(), phone: v.phone.trim() }),
      });
      showToast(t("saved"));
      await renderCurrentView();
    },
  );
}

async function openOrderModal() {
  const [sups, whs, prods] = await Promise.all([
    apiFetch("/procurement/suppliers/"),
    apiFetch("/warehouses/"),
    apiFetch("/catalog/products/"),
  ]);
  const supList = sups.results || [];
  const whList = whs.results || [];
  const prodList = prods.results || [];
  if (supList.length === 0 || whList.length === 0 || prodList.length === 0) {
    showToast(t("needOrderPrereqs"));
    return;
  }
  const costByProductId = new Map(prodList.map((p) => [p.id, p.default_cost_price || "0.00"]));
  const initialCost = costByProductId.get(prodList[0].id) || "0.00";
  openEntityModal(
    t("addOrder"),
    [
      { name: "order_number", label: t("orderNumber"), required: true, value: `PO-${Date.now().toString().slice(-6)}` },
      { name: "supplier", label: t("supplier"), type: "select", required: true, options: supList.map((s) => ({ value: s.id, label: s.name })) },
      { name: "warehouse", label: t("warehouse"), type: "select", required: true, options: whList.map((w) => ({ value: w.id, label: `${w.code} — ${w.name}` })) },
      { name: "product", label: t("product"), type: "select", required: true, options: prodList.map((p) => ({ value: p.id, label: `${p.sku} — ${p.name}` })) },
      { name: "quantity", label: t("quantity"), type: "number", step: "0.001", min: "0.001", required: true, value: "10" },
      { name: "unit_cost", label: t("costPrice"), type: "number", step: "0.01", min: "0", required: true, value: initialCost },
    ],
    async (v) => {
      await apiFetch("/procurement/orders/", {
        method: "POST",
        body: JSON.stringify({
          order_number: v.order_number.trim(),
          supplier: v.supplier,
          warehouse: v.warehouse,
          items: [{ product: v.product, quantity: v.quantity, unit_cost: v.unit_cost }],
        }),
      });
      showToast(t("saved"));
      await renderCurrentView();
    },
  );

  const modalFields = els.entityFormFields.querySelectorAll(".form__input");
  const productSelect = modalFields[3];
  const costInput = modalFields[5];
  if (productSelect && costInput) {
    productSelect.addEventListener("change", () => {
      costInput.value = costByProductId.get(productSelect.value) || "0.00";
    });
  }
}

function openMemberModal() {
  openEntityModal(
    t("addMember"),
    [
      { name: "email", label: t("email"), type: "email", required: true },
      { name: "full_name", label: t("fullName") },
      {
        name: "role",
        label: t("role"),
        type: "select",
        options: [
          { value: "MANAGER", label: roleLabel("MANAGER") },
          { value: "VIEWER", label: roleLabel("VIEWER") },
          { value: "OWNER", label: roleLabel("OWNER") },
        ],
      },
    ],
    async (v) => {
      const res = await apiFetch("/organizations/invites/", {
        method: "POST",
        body: JSON.stringify({
          email: v.email.trim(),
          full_name: (v.full_name || "").trim(),
          role: v.role,
        }),
      });
      if (res.email_sent) {
        showToast(t("inviteSent"));
      } else {
        showToast(`${t("inviteCreatedNoSmtp")} ${res.invite_url}`);
      }
      await renderCurrentView();
    },
  );
}

els.closeEntityModal.addEventListener("click", () => els.entityModal.close());
els.entityForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!currentEntitySubmit) return;
  try {
    await currentEntitySubmit();
    els.entityModal.close();
  } catch (err) {
    showToast(err.message);
  }
});

els.tabLogin.addEventListener("click", () => {
  els.tabLogin.classList.add("auth-tabs__btn--active");
  els.tabRegister.classList.remove("auth-tabs__btn--active");
  els.loginForm.hidden = false;
  els.registerForm.hidden = true;
});

els.tabRegister.addEventListener("click", () => {
  els.tabRegister.classList.add("auth-tabs__btn--active");
  els.tabLogin.classList.remove("auth-tabs__btn--active");
  els.loginForm.hidden = true;
  els.registerForm.hidden = false;
});

els.registerForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const full_name = document.getElementById("reg-name").value.trim();
  const email = document.getElementById("reg-email").value.trim();
  const password = document.getElementById("reg-password").value;
  try {
    await apiFetch("/auth/register/", {
      method: "POST",
      body: JSON.stringify({ full_name, email, password }),
    });
    showToast(t("registeredOk"));
    const data = await apiFetch("/auth/token/", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    state.accessToken = data.access;
    state.refreshToken = data.refresh || "";
    sessionStorage.setItem("sf_access", data.access);
    if (data.refresh) sessionStorage.setItem("sf_refresh", data.refresh);
    await initSession();
  } catch (err) {
    showToast(err.message);
  }
});

// Event bindings
for (const btn of document.querySelectorAll(".js-password-toggle")) {
  btn.addEventListener("click", () => {
    const input = document.getElementById(btn.dataset.target);
    if (!input) return;
    const isHidden = input.type === "password";
    input.type = isHidden ? "text" : "password";
    btn.setAttribute("aria-pressed", String(isHidden));
  });
}

els.loginForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const data = await apiFetch("/auth/token/", {
      method: "POST",
      body: JSON.stringify({
        email: document.getElementById("login-email").value,
        password: document.getElementById("login-password").value,
      }),
    });
    state.accessToken = data.access;
    state.refreshToken = data.refresh || "";
    sessionStorage.setItem("sf_access", data.access);
    if (data.refresh) sessionStorage.setItem("sf_refresh", data.refresh);
    if (inviteToken) {
      await acceptOrganizationInvite(inviteToken);
      return;
    }
    await initSession();
  } catch (err) {
    showToast(err.message);
  }
});

els.orgSelect.addEventListener("change", () => {
  state.orgId = els.orgSelect.value;
  sessionStorage.setItem("sf_org_id", state.orgId);
  syncCurrentRole();
  renderCurrentView();
});

els.logoutBtn.addEventListener("click", () => {
  sessionStorage.clear();
  state.accessToken = "";
  state.orgId = "";
  els.appShell.hidden = true;
  els.authScreen.hidden = false;
});

els.langToggle.addEventListener("click", (e) => {
  const btn = e.target.closest(".lang-switch__btn");
  if (!btn || !btn.dataset.lang || btn.dataset.lang === state.lang) return;
  state.lang = btn.dataset.lang;
  localStorage.setItem("sf_lang", state.lang);
  applyTranslations();
  if (state.accessToken) {
    if (!state.orgId) {
      renderCreateOrgOnboarding();
    } else {
      renderCurrentView();
    }
  }
});

for (const btn of document.querySelectorAll(".js-theme-toggle")) {
  btn.addEventListener("click", () => {
    state.theme = state.theme === "light" ? "dark" : "light";
    localStorage.setItem("sf_theme", state.theme);
    applyTheme();
  });
}

let searchTimer = null;
els.globalSearch.addEventListener("input", () => {
  state.search = els.globalSearch.value.trim();
  window.clearTimeout(searchTimer);
  searchTimer = window.setTimeout(() => {
    if (SEARCHABLE_VIEWS.has(state.currentView)) {
      renderCurrentView();
    }
  }, 300);
});

for (const btn of document.querySelectorAll(".sidebar__link")) {
  btn.addEventListener("click", () => {
    for (const b of document.querySelectorAll(".sidebar__link")) {
      b.classList.remove("sidebar__link--active");
    }
    btn.classList.add("sidebar__link--active");
    state.currentView = btn.dataset.view;
    state.search = "";
    els.globalSearch.value = "";
    renderCurrentView();
  });
}

els.mvType.addEventListener("change", () => {
  els.mvTargetGroup.hidden = els.mvType.value !== "TRANSFER";
  if (els.mvCostGroup) {
    els.mvCostGroup.hidden = els.mvType.value !== "IN";
  }
  populateMovementProducts();
});

els.mvWarehouse.addEventListener("change", () => {
  populateMovementProducts();
});

els.mvProduct.addEventListener("change", () => {
  const prod = state.products.find((p) => p.id === els.mvProduct.value);
  if (els.mvCost) {
    els.mvCost.value = prod && prod.default_cost_price ? prod.default_cost_price : "0.00";
  }
});

els.closeMvModal.addEventListener("click", () => els.mvModal.close());

els.mvForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const mType = els.mvType.value;
  const qtyVal = Number(document.getElementById("mv-qty").value);
  if (mType === "OUT" || mType === "TRANSFER") {
    if (!els.mvProduct.value) {
      showToast(t("noStockInWh"));
      return;
    }
    const avail = getAvailableQty(els.mvWarehouse.value, els.mvProduct.value);
    if (qtyVal > avail) {
      showToast(`${t("onlyAvailablePrefix")} ${avail}`);
      return;
    }
  }
  const payload = {
    movement_type: mType,
    product: els.mvProduct.value,
    quantity: document.getElementById("mv-qty").value,
  };
  if (mType === "IN") {
    payload.target_warehouse = els.mvWarehouse.value;
    if (els.mvCost && els.mvCost.value !== "") {
      payload.unit_cost = els.mvCost.value;
    }
  } else if (mType === "OUT") {
    payload.source_warehouse = els.mvWarehouse.value;
  } else {
    payload.source_warehouse = els.mvWarehouse.value;
    payload.target_warehouse = els.mvTargetWarehouse.value;
  }
  try {
    await apiFetch("/inventory/movements/", {
      method: "POST",
      headers: { "Idempotency-Key": crypto.randomUUID() },
      body: JSON.stringify(payload),
    });
    els.mvModal.close();
    showToast(t("movementSaved"));
    await renderCurrentView();
  } catch (err) {
    showToast(err.message);
  }
});

applyTheme();
applyTranslations();

const urlParams = new URLSearchParams(window.location.search);
const inviteToken = urlParams.get("invite");
async function acceptOrganizationInvite(token) {
  const data = await apiFetch(
    "/organizations/invites/accept/",
    {
      method: "POST",
      noRefresh: true,
      body: JSON.stringify({
        token,
        full_name: document.getElementById("invite-name").value.trim(),
        password: document.getElementById("invite-password").value,
      }),
    },
  );
  state.accessToken = data.access;
  state.refreshToken = data.refresh || "";
  state.orgId = data.organization_id || "";
  sessionStorage.setItem("sf_access", data.access);
  if (data.refresh) sessionStorage.setItem("sf_refresh", data.refresh);
  if (data.organization_id) sessionStorage.setItem("sf_org_id", data.organization_id);
  window.history.replaceState({}, "", "/");
  els.inviteForm.hidden = true;
  await initSession();
}
if (inviteToken && els.inviteForm) {
  els.loginForm.hidden = true;
  els.registerForm.hidden = true;
  els.inviteForm.hidden = false;
  els.inviteForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await acceptOrganizationInvite(inviteToken);
    } catch (err) {
      if (err.message.includes("Sign in to this account")) {
        els.inviteForm.hidden = true;
        document.querySelector(".auth-tabs").hidden = false;
        els.loginForm.hidden = false;
        els.registerForm.hidden = true;
      }
      showToast(err.message);
    }
  });
} else if (state.accessToken) {
  initSession().catch(() => {
    sessionStorage.clear();
  });
}

checkSystemHealth();
window.setInterval(checkSystemHealth, 60000);
