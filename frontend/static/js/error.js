"use strict";

const ERROR_MESSAGES = {
  pl: {
    back: "Wstecz",
    home: "Na stronę główną",
    codes: {
      400: {
        title: "Nieprawidłowe zapytanie",
        desc: "Część przesłanych danych jest niepoprawna lub niepełna. Sprawdź wprowadzone informacje i spróbuj ponownie.",
      },
      401: {
        title: "Wymagane logowanie",
        desc: "Twoja sesja wygasła lub nie jesteś zalogowany. Zaloguj się ponownie, aby kontynuować pracę.",
      },
      403: {
        title: "Brak uprawnień",
        desc: "Twoje konto nie ma uprawnień do wykonania tej operacji. Skontaktuj się z właścicielem firmy (OWNER).",
      },
      404: {
        title: "Nie znaleziono strony",
        desc: "Wygląda na to, że ta półka w magazynie jest pusta — strona lub obiekt nie istnieje albo został przeniesiony.",
      },
      405: {
        title: "Operacja niedozwolona",
        desc: "Ta akcja nie jest dostępna dla wybranego zasobu (np. historia ruchów magazynowych jest chroniona przed zmianą).",
      },
      409: {
        title: "Konflikt operacji",
        desc: "Nie można wykonać tej operacji w bieżącym stanie (np. brak wystarczającego stanu na magazynie lub zamówienie zostało już zrealizowane).",
      },
      422: {
        title: "Niezgodność danych",
        desc: "Dane zapytania są niespójne z poprzednią próbą. Odśwież stronę i wykonaj operację ponownie.",
      },
      429: {
        title: "Zbyt wiele zapytań",
        desc: "Wysłano zbyt wiele żądań w krótkim czasie. Odczekaj chwilę i spróbuj ponownie.",
      },
      500: {
        title: "Wewnętrzny błąd serwera",
        desc: "Coś poszło nie tak po naszej stronie. Zespół techniczny został powiadomiony — spróbuj ponownie za chwilę.",
      },
      502: {
        title: "Serwer chwilowo niedostępny",
        desc: "System jest w trakcie aktualizacji lub ponownego uruchamiania. Odśwież stronę za kilka sekund.",
      },
      503: {
        title: "Usługa tymczasowo niedostępna",
        desc: "Trwają prace techniczne lub baza danych jest przeciążona. Spróbuj ponownie za chwilę.",
      },
    },
    fallback: {
      title: "Wystąpił nieoczekiwany błąd",
      desc: "Nie udało się ukończyć operacji. Wróć na poprzednią stronę lub przejdź na stronę główną.",
    },
  },
  uk: {
    back: "Назад",
    home: "На головну",
    codes: {
      400: {
        title: "Некоректний запит",
        desc: "Частина введених даних неповна або містить помилку. Перевірте форму та спробуйте ще раз.",
      },
      401: {
        title: "Потрібна авторизація",
        desc: "Ваша сесія завершилася або ви не увійшли в систему. Увійдіть повторно, щоб продовжити роботу.",
      },
      403: {
        title: "Доступ обмежено",
        desc: "Ваша роль не має прав на цю дію. Зверніться до власника компанії (OWNER).",
      },
      404: {
        title: "Сторінку не знайдено",
        desc: "Схоже, ця полиця на складі порожня — сторінка або запис не існує чи був переміщений.",
      },
      405: {
        title: "Дія заборонена",
        desc: "Ця операція недоступна для обраного об'єкта (наприклад, історію складських рухів не можна змінювати).",
      },
      409: {
        title: "Конфлікт операції",
        desc: "Операцію неможливо виконати зараз (наприклад, недостатньо товару на складі або замовлення вже отримано).",
      },
      422: {
        title: "Невідповідність даних",
        desc: "Передані дані не збігаються з попереднім запитом. Оновіть сторінку та спробуйте знову.",
      },
      429: {
        title: "Забагато запитів",
        desc: "Ви надіслали занадто багато запитів поспіль. Зачекайте хвилинку і повторіть спробу.",
      },
      500: {
        title: "Внутрішня помилка сервера",
        desc: "Щось пішло не так на нашому боці. Спробуйте повторити дію через кілька секунд.",
      },
      502: {
        title: "Сервер тимчасово недоступний",
        desc: "Платформа оновлюється або перезапускається. Оновіть сторінку за кілька секунд.",
      },
      503: {
        title: "Сервіс тимчасово недоступний",
        desc: "Тривають технічні роботи або сервер перевантажений. Спробуйте трохи пізніше.",
      },
    },
    fallback: {
      title: "Сталася непередбачена помилка",
      desc: "Не вдалося виконати запит. Поверніться назад або перейдіть на головну сторінку.",
    },
  },
};

const params = new URLSearchParams(window.location.search);
const code = Number(params.get("code") || document.body.dataset.errorCode || "404");

let lang = localStorage.getItem("sf_lang") || "pl";
let theme = localStorage.getItem("sf_theme") || "light";

const codeEl = document.getElementById("error-code");
const titleEl = document.getElementById("error-title");
const descEl = document.getElementById("error-desc");
const backBtn = document.getElementById("error-back-btn");
const homeBtn = document.getElementById("error-home-btn");
const langBtn = document.getElementById("error-lang-toggle");
const themeBtn = document.getElementById("error-theme-toggle");

function renderError() {
  document.documentElement.lang = lang;
  document.documentElement.setAttribute("data-theme", theme);
  const dict = ERROR_MESSAGES[lang] || ERROR_MESSAGES.pl;
  const info = dict.codes[code] || dict.fallback;

  codeEl.textContent = `HTTP ${code}`;
  titleEl.textContent = info.title;
  descEl.textContent = info.desc;
  backBtn.textContent = dict.back;
  homeBtn.textContent = dict.home;
  langBtn.textContent = lang === "pl" ? "PL → UK" : "UK → PL";
}

langBtn.addEventListener("click", () => {
  lang = lang === "pl" ? "uk" : "pl";
  localStorage.setItem("sf_lang", lang);
  renderError();
});

themeBtn.addEventListener("click", () => {
  theme = theme === "light" ? "dark" : "light";
  localStorage.setItem("sf_theme", theme);
  renderError();
});

backBtn.addEventListener("click", () => {
  if (window.history.length > 1) {
    window.history.back();
  } else {
    window.location.href = "/";
  }
});

renderError();
