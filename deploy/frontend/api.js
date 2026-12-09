/* Autoterra backend API. Requests go directly to https://autoterra.shop/api/. */
(function () {
  'use strict';

  var API_BASE = 'https://autoterra.shop/api/';
  var TIMEOUT = 30000;

  var ICON_NOIMG = '<svg class="product__noimg" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 106.64 106.64" aria-hidden="true"><g transform="translate(-818.00 -624.82)" fill="currentColor"><path d="M 842.402344 728.933594 L 835.84375 724.164062 L 842.117188 691.726562 L 818 669.179688 L 820.507812 661.4375 L 855.699219 657.066406 L 856.808594 665.953125 L 831.078125 669.144531 L 850.035156 686.886719 L 851.363281 691.007812 L 846.453125 716.457031 L 869.136719 703.914062 L 873.472656 703.914062 L 896.15625 716.457031 L 893.898438 704.628906 L 902.675781 702.945312 L 906.761719 724.164062 L 900.203125 728.933594 L 871.320312 712.945312 Z M 842.402344 728.933594 "/><path d="M 898.699219 693.410156 L 892.609375 686.886719 L 911.527344 669.144531 L 885.800781 665.953125 L 882.289062 663.410156 L 871.179688 639.609375 L 863.546875 654.734375 L 855.519531 650.683594 L 867.308594 627.351562 L 875.371094 627.457031 L 889.382812 657.386719 L 922.136719 661.4375 L 924.644531 669.179688 Z M 898.699219 693.410156 "/></g></svg>';
  var ICON_CART = '<svg class="ico ico--sm" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 102.08 102.08" aria-hidden="true"><g transform="translate(-1094.99 -350.85)" fill="currentColor"><path d="M 1106.933594 387.449219 L 1103.207031 359.8125 L 1095.359375 359.8125 L 1095.359375 350.851562 L 1107.113281 350.851562 L 1111.558594 354.757812 L 1115.820312 386.265625 Z M 1106.933594 387.449219 "/><path d="M 1123.0625 431.070312 L 1120.085938 429.996094 L 1112.992188 423.902344 L 1111.484375 421.105469 L 1108.332031 397.664062 L 1117.183594 396.480469 L 1120.121094 418.203125 L 1124.636719 422.109375 L 1174.234375 421.644531 L 1174.339844 430.605469 Z M 1123.0625 431.070312 "/><path d="M 1134.492188 452.933594 C 1128.722656 452.933594 1124.027344 448.238281 1124.027344 442.46875 C 1124.027344 436.699219 1128.722656 432 1134.492188 432 C 1140.261719 432 1144.957031 436.699219 1144.957031 442.46875 C 1144.957031 448.238281 1140.261719 452.933594 1134.492188 452.933594 Z M 1134.492188 440.964844 C 1133.667969 440.964844 1132.988281 441.644531 1132.988281 442.46875 C 1132.988281 443.292969 1133.667969 443.972656 1134.492188 443.972656 C 1135.316406 443.972656 1135.996094 443.292969 1135.996094 442.46875 C 1135.996094 441.644531 1135.316406 440.964844 1134.492188 440.964844 Z M 1134.492188 440.964844 "/><path d="M 1163.660156 452.933594 C 1157.890625 452.933594 1153.199219 448.238281 1153.199219 442.46875 C 1153.199219 436.699219 1157.890625 432 1163.660156 432 C 1169.429688 432 1174.125 436.699219 1174.125 442.46875 C 1174.125 448.238281 1169.429688 452.933594 1163.660156 452.933594 Z M 1163.660156 440.964844 C 1162.835938 440.964844 1162.15625 441.644531 1162.15625 442.46875 C 1162.15625 443.292969 1162.835938 443.972656 1163.660156 443.972656 C 1164.484375 443.972656 1165.167969 443.292969 1165.167969 442.46875 C 1165.167969 441.644531 1164.484375 440.964844 1163.660156 440.964844 Z M 1163.660156 440.964844 "/><path d="M 1194.371094 389.347656 L 1185.554688 387.628906 L 1186.847656 381.246094 L 1110.484375 381.246094 L 1110.484375 372.285156 L 1192.292969 372.285156 L 1196.699219 377.625 Z M 1194.371094 389.347656 "/><path d="M 1179.320312 416.984375 L 1114.746094 416.984375 L 1114.746094 408.023438 L 1177.742188 408.023438 L 1182.257812 404.292969 L 1183.40625 398.558594 L 1192.183594 400.28125 L 1190.75 407.628906 L 1189.210938 410.207031 L 1182.1875 415.980469 Z M 1179.320312 416.984375 "/></g></svg>';
  var ICON_EMPTY = '<svg class="empty__ill" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 179.1 148.0" aria-hidden="true"><g transform="translate(-1141.5 -435.1)" fill="currentColor"><path d="M 1234.5625 570.863281 L 1237.757812 568.527344 L 1232.71875 542.21875 L 1228.355469 543.019531 L 1232.535156 564.71875 L 1201.3125 547.445312 L 1199.160156 547.445312 L 1167.941406 564.71875 L 1174.699219 529.679688 L 1174.023438 527.648438 L 1147.964844 503.246094 L 1185.578125 498.574219 L 1185.023438 494.210938 L 1142.742188 499.496094 L 1141.511719 503.246094 L 1170.152344 530.046875 L 1162.714844 568.527344 L 1165.972656 570.863281 L 1200.265625 551.929688 Z M 1234.5625 570.863281 "/><path d="M 1200.144531 465.132812 L 1215.386719 497.589844 L 1217.105469 498.882812 L 1252.507812 503.246094 L 1224.851562 529.125 L 1227.863281 532.382812 L 1258.960938 503.246094 L 1257.730469 499.496094 L 1218.828125 494.640625 L 1202.234375 459.171875 L 1198.300781 459.109375 L 1183.859375 487.632812 L 1187.789062 489.597656 Z M 1200.144531 465.132812 "/><path d="M 1305.609375 583.035156 L 1308.804688 580.578125 L 1305.304688 566.5 L 1301 567.546875 L 1303.335938 576.703125 L 1287.664062 568.035156 L 1285.511719 568.035156 L 1269.535156 576.886719 L 1272.976562 558.9375 L 1272.300781 556.910156 L 1259.023438 544.492188 L 1275.988281 542.527344 L 1275.496094 538.160156 L 1253.738281 540.621094 L 1252.507812 544.433594 L 1268.425781 559.308594 L 1264.308594 580.699219 L 1267.503906 583.035156 L 1286.558594 572.523438 Z M 1305.609375 583.035156 "/><path d="M 1279.917969 537.238281 L 1286.496094 524.207031 L 1294.300781 540.925781 L 1296.023438 542.21875 L 1314.152344 544.429688 L 1299.21875 558.445312 L 1302.230469 561.644531 L 1320.605469 544.429688 L 1319.378906 540.621094 L 1297.804688 537.976562 L 1288.585938 518.246094 L 1284.589844 518.183594 L 1275.984375 535.273438 Z M 1279.917969 537.238281 "/><path d="M 1243.597656 475.890625 L 1246.792969 478.226562 L 1258.777344 471.585938 L 1270.824219 478.226562 L 1274.019531 475.890625 L 1271.867188 464.765625 L 1267.566406 465.625 L 1268.796875 472.078125 L 1259.882812 467.160156 L 1257.734375 467.160156 L 1248.757812 472.078125 L 1250.726562 462.058594 L 1250.050781 460.03125 L 1242.859375 453.269531 L 1251.21875 452.65625 L 1250.910156 448.226562 L 1237.511719 449.210938 L 1236.160156 453.023438 L 1246.179688 462.429688 Z M 1243.597656 475.890625 "/><path d="M 1258.714844 441.097656 L 1263.140625 450.503906 L 1264.863281 451.792969 L 1274.757812 453.023438 L 1267.320312 459.417969 L 1270.207031 462.734375 L 1281.394531 453.085938 L 1280.226562 449.273438 L 1266.644531 447.550781 L 1260.804688 435.136719 L 1256.808594 435.074219 L 1250.910156 446.875 L 1254.84375 448.84375 Z M 1258.714844 441.097656 "/></g></svg>';

  /* ---------- Хранилище (localStorage может быть недоступен) ---------- */
  var store = {
    get: function (key, fallback) {
      try { var v = localStorage.getItem(key); return v == null ? fallback : JSON.parse(v); } catch (e) { return fallback; }
    },
    set: function (key, value) {
      try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* приватный режим */ }
    },
    del: function (key) {
      try { localStorage.removeItem(key); } catch (e) { /* приватный режим */ }
    }
  };

  /* ---------- Сессия ---------- */
  var session = {
    token: function () { return store.get('at_token', null); },
    user: function () { return store.get('at_user', null); },
    save: function (token, user) { store.set('at_token', token); store.set('at_user', user); },
    clear: function () { store.del('at_token'); store.del('at_user'); }
  };

  function loginUrl() {
    var here = location.pathname.replace(/^\/+/, '') + location.search; // с папкой: tovar/123.html
    return 'login.html?next=' + encodeURIComponent(here || 'index.html');
  }

  /* ---------- HTTP ---------- */
  function ApiError(status, data) {
    this.status = status;
    this.data = data || {};
    this.message = (data && data.detail) || (status ? 'Ошибка сервера (' + status + ')' : 'Нет связи с сервером');
  }

  function request(path, opts) {
    opts = opts || {};
    var method = opts.method || 'GET';
    var token = opts.auth === false ? null : session.token();
    var headers = { 'Accept': 'application/json' };
    var body;
    if (opts.body !== undefined) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(opts.body); }
    if (token) headers['Authorization'] = 'Bearer ' + token;

    function attempt(retriesLeft) {
      var ctrl = typeof AbortController === 'function' ? new AbortController() : null;
      var timer = ctrl && setTimeout(function () { ctrl.abort(); }, opts.timeout || TIMEOUT);
      return fetch(API_BASE + path.replace(/^\//, ''), { method: method, headers: headers, body: body, signal: ctrl && ctrl.signal })
        .then(function (r) {
          clearTimeout(timer);
          return r.text().then(function (text) {
            var data = null;
            try { data = text ? JSON.parse(text) : null; } catch (e) { data = null; }
            if (r.ok) return data;
            if (r.status === 401 && token) { session.clear(); updateHeader(); }
            throw new ApiError(r.status, data);
          });
        }, function () {
          clearTimeout(timer);
          // Повтор только для GET и только при сетевом сбое: POST не повторяем, чтобы не плодить заказы.
          if (method === 'GET' && retriesLeft > 0) return attempt(retriesLeft - 1);
          throw new ApiError(0, null);
        });
    }
    return attempt(method === 'GET' ? 1 : 0);
  }

  /* Каталог. Клиент получает всё со своими ценами. Гостю backend отдаёт без входа список и поиск товаров
     (products/?…), а карточки по id (products/quote/) и справочник разделов (order-config/) — только клиентам.
     Поэтому гостю справочник собираем сами: разделы — известный список backend, бренды фильтра не показываем. */
  var GUEST_CATEGORIES = ['Краски базовые', 'Краски 2K', 'Краски аэрозольные', 'Прочие эмали и краски', 'Лаки', 'Грунтовки', 'Шпатлёвки', 'Отвердители', 'Растворители',
    'Абразивы', 'Антикоры', 'Герметики', 'Инструменты', 'Расходники'];
  function catalogGet(path) {
    if (session.token()) return request(path).catch(function (err) {
      // Вход истёк: request уже сбросил сессию — показываем каталог как гостю, а не просим войти.
      if (err.status === 401 && !session.token()) return catalogGet(path);
      throw err;
    });
    if (/^products\/(\?|$)/.test(path)) return request(path, { auth: false });
    if (path === 'order-config/') return Promise.resolve({ categories: GUEST_CATEGORIES.slice(), brands: [], guest: true });
    return Promise.reject(new ApiError(401, null));
  }

  // У основных разделов есть статичные страницы katalog/<адрес>.html с готовым SEO, остальные — через общий шаблон.
  var CATEGORY_PAGES = { 'Краски базовые': 'kraski-bazovye', 'Краски 2K': 'kraski-2k', 'Лаки': 'laki', 'Грунтовки': 'gruntovki',
    'Шпатлёвки': 'shpatlevki', 'Отвердители': 'otverditeli', 'Растворители': 'rastvoriteli', 'Абразивы': 'abrazivy',
    'Антикоры': 'antikory', 'Герметики': 'germetiki', 'Инструменты': 'instrumenty', 'Расходники': 'rashodniki' };
  function categoryHref(c) {
    return CATEGORY_PAGES[c] ? '/katalog/' + CATEGORY_PAGES[c] + '.html' : '/catalog-abrazivy.html?category=' + encodeURIComponent(c);
  }

  // Ссылка на карточку. Артикул нужен гостю: без входа товар находится только поиском по артикулу.
  function productHref(p) {
    return 'product.html?id=' + encodeURIComponent(p.id) + (p.sku ? '&sku=' + encodeURIComponent(p.sku) : '');
  }

  function qs(params) {
    var parts = [];
    Object.keys(params).forEach(function (k) {
      var v = params[k];
      if (v !== undefined && v !== null && v !== '') parts.push(encodeURIComponent(k) + '=' + encodeURIComponent(v));
    });
    return parts.length ? '?' + parts.join('&') : '';
  }

  /* ---------- Форматирование ---------- */
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  var moneyFmt = new Intl.NumberFormat('ru-RU', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  function money(v) { return moneyFmt.format(Number(v) || 0) + ' ₽'; }
  function dateRu(iso) {
    if (!iso) return '';
    var d = new Date(iso);
    return isNaN(d) ? '' : d.toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric' });
  }
  function normalizePhone(v) {
    var d = String(v || '').replace(/\D/g, '');
    if (d[0] === '8') d = '7' + d.slice(1);
    return d ? '+' + d : '';
  }
  // Статичные страницы товаров и разделов (tovar/, katalog/) несут свои параметры в <html data-params>;
  // параметры из адреса (фильтр, страница списка) их дополняют.
  function pageParams() {
    var p = new URLSearchParams(document.documentElement.getAttribute('data-params') || '');
    new URLSearchParams(location.search).forEach(function (v, k) { p.set(k, v); });
    return p;
  }
  function param(name) { return pageParams().get(name) || ''; }

  function stockInfo(p) {
    switch (p.status) {
      case 'outOfStock': return { cls: 'stock--none', text: 'Нет в наличии', buy: false };
      case 'onOrder': return { cls: 'stock--few', text: 'Под заказ', buy: true };
      case 'low': return { cls: 'stock--few', text: 'Мало', buy: true };
      default: return { cls: p.quantity >= 10 ? 'stock--many' : 'stock--ok', text: p.quantity >= 10 ? 'Много' : 'В наличии', buy: true };
    }
  }

  var SHOPS = ['г. Пермь, ул. Героев Хасана, 37Б', 'г. Пермь, ул. Лодыгина, 26'];

  var ORDER_STATUS = {
    'new': 'Новый — ждёт проверки', confirmed: 'Подтверждён — можно оплатить', adjusted: 'Скорректирован — нужно согласие',
    accepted: 'Принят', rejected: 'Отклонён', paid: 'Оплачен', shipped: 'Отправлен', fulfilled: 'Выполнен', cancelled: 'Отменён'
  };
  var CLIENT_STATUS = {
    'new': 'Регистрация на проверке у менеджера', under_review: 'Регистрация на проверке у менеджера',
    blocked: 'Доступ к аккаунту ограничен', archived: 'Аккаунт в архиве'
  };

  /* ---------- Каталог товаров в памяти страницы (для корзины) ---------- */
  var known = {};
  function remember(list) { (list || []).forEach(function (p) { known[String(p.id)] = p; }); }

  /* ---------- Корзина (localStorage) ---------- */
  var cart = {
    items: function () { return store.get('at_cart', []); },
    save: function (items) { store.set('at_cart', items); updateCartBadge(); },
    count: function () { return cart.items().reduce(function (s, i) { return s + i.qty; }, 0); },
    add: function (p, qty) {
      var items = cart.items();
      var id = String(p.id);
      var row = items.filter(function (i) { return i.id === id; })[0];
      if (row) row.qty += qty; else items.push({ id: id, qty: qty });
      cart.save(items);
    },
    setQty: function (id, qty) {
      cart.save(cart.items().map(function (i) { if (i.id === id) i.qty = qty; return i; }).filter(function (i) { return i.qty > 0; }));
    },
    remove: function (id) { cart.save(cart.items().filter(function (i) { return i.id !== id; })); },
    clear: function () { cart.save([]); }
  };

  function updateCartBadge() {
    var n = cart.count();
    document.querySelectorAll('[data-cart-count]').forEach(function (b) { b.textContent = n; b.hidden = !n; });
  }

  function updateHeader() {
    var user = session.user();
    document.querySelectorAll('[data-account]').forEach(function (a) {
      a.href = user ? 'account.html' : loginUrl();
      var label = a.querySelector('span');
      if (!label) return;
      label.innerHTML = user
        ? '<small>Кабинет</small>' + esc((user.client && user.client.name) || user.phone || 'Мой профиль')
        : '<small>Войти</small>в кабинет';
    });
    updateCartBadge();
  }

  /* Вызывается из /at.js при клике «В корзину». */
  function addToBasket(btn) {
    if (!session.token()) { location.href = loginUrl(); return; }
    var id = btn.getAttribute('data-add2basket');
    var p = known[id];
    var box = btn.closest('[data-buy]');
    var input = box && box.querySelector('input[name="quantity"]');
    var qty = Math.max(1, parseInt(input && input.value, 10) || 1);
    if (!p) { window.ATtoast('Товар не найден. Обновите страницу.', false); return; }
    cart.add(p, qty);
    btn.classList.add('is-added');
    window.ATtoast('«' + p.name + '» — в корзине: ' + qty + ' шт.', true);
  }

  /* ---------- Общие блоки разметки ---------- */
  function productImage(p) {
    var src = p.images && p.images[0];
    return src ? '<img src="' + esc(src) + '" alt="' + esc(p.name) + '" loading="lazy" data-pimg>' : ICON_NOIMG;
  }

  function priceHtml(p) {
    if (p.price == null) return '<a class="product__login" href="' + loginUrl() + '">Цена — после входа</a>';
    var html = '<b>' + money(p.price) + '</b><small>/шт</small>';
    if (p.hasDiscount && p.basePrice > p.price) html += '<s>' + money(p.basePrice) + '</s>';
    return html;
  }

  function buyHtml(p, large) {
    var st = stockInfo(p);
    if (!st.buy) return '<p class="product__noprice">Нет в наличии</p>';
    if (!session.token()) {
      return '<a class="btn btn--red btn--buy' + (large ? ' btn--block' : '') + '" href="' + loginUrl() + '">' + ICON_CART + '<span>Войти и заказать</span></a>';
    }
    return '<div class="buy' + (large ? ' buy--lg' : '') + '"><div class="qty">' +
      '<button type="button" data-qty-step="-1" aria-label="Меньше">−</button>' +
      '<input type="number" name="quantity" value="1" step="1" min="1" aria-label="Количество">' +
      '<button type="button" data-qty-step="1" aria-label="Больше">+</button></div>' +
      '<button class="btn btn--red btn--buy" type="button" data-add2basket="' + esc(p.id) + '">' + ICON_CART + '<span>В корзину</span></button></div>';
  }

  function productCard(p) {
    var st = stockInfo(p);
    var href = productHref(p);
    return '<li class="product" data-buy>' +
      '<a class="product__img" href="' + href + '" tabindex="-1" aria-hidden="true">' + productImage(p) + '</a>' +
      '<div class="product__body">' +
      '<a class="product__name" href="' + href + '">' + esc(p.name) + '</a>' +
      '<div class="product__meta"><span>Арт. ' + esc(p.sku) + '</span><span class="stock ' + st.cls + '">' + st.text + '</span></div>' +
      '<div class="product__foot"><div class="product__price">' + priceHtml(p) + '</div>' + buyHtml(p) + '</div>' +
      '</div></li>';
  }

  function loading(text) { return '<p class="api-loading">' + esc(text || 'Загружаем…') + '</p>'; }

  function emptyBlock(title, text, actions) {
    return '<div class="empty">' + ICON_EMPTY + '<p class="empty__title">' + esc(title) + '</p>' +
      (text ? '<p>' + text + '</p>' : '') + (actions ? '<div class="empty__actions">' + actions + '</div>' : '') + '</div>';
  }

  function loginPrompt(text) {
    return emptyBlock('Войдите, чтобы видеть цены',
      esc(text || 'Каталог, цены и остатки доступны зарегистрированным клиентам: автосервисам, кузовным цехам и магазинам.'),
      '<a class="btn btn--red" href="' + loginUrl() + '">Войти</a><a class="btn btn--dark" href="login.html?tab=register">Зарегистрироваться</a>');
  }

  function errorBlock(err) {
    if (err && err.status === 403 && err.data && err.data.code === 'account_not_active') {
      return emptyBlock(CLIENT_STATUS[err.data.status] || 'Доступ ограничен', esc(err.message),
        '<a class="btn btn--dark" href="account.html">Открыть кабинет</a>');
    }
    if (err && err.status === 401) return loginPrompt();
    if (err && err.status === 403) {
      return emptyBlock('Раздел для клиентов', 'Сайт работает с аккаунтами клиентов. Для вашей роли используйте приложение АвтоТерра.',
        '<button class="btn btn--dark" type="button" data-logout>Выйти</button>');
    }
    return emptyBlock('Не удалось загрузить данные', esc(err ? err.message : ''),
      '<button class="btn btn--red" type="button" onclick="location.reload()">Обновить</button>');
  }

  function pagerHtml(pg, hrefFor) {
    if (!pg || pg.totalPages <= 1) return '';
    var cur = pg.page, last = pg.totalPages, out = [];
    function link(n) { return n === cur ? '<span class="is-current" aria-current="page">' + n + '</span>' : '<a href="' + hrefFor(n) + '">' + n + '</a>'; }
    var pages = [1];
    for (var i = Math.max(2, cur - 2); i <= Math.min(last - 1, cur + 2); i++) pages.push(i);
    if (last > 1) pages.push(last);
    pages.forEach(function (n, idx) {
      if (idx && n - pages[idx - 1] > 1) out.push('<span>…</span>');
      out.push(link(n));
    });
    if (cur > 1) out.unshift('<a href="' + hrefFor(cur - 1) + '" aria-label="Предыдущая">‹</a>');
    if (pg.hasNext) out.push('<a href="' + hrefFor(cur + 1) + '" aria-label="Следующая">›</a>');
    return out.join('');
  }

  // Фильтр и страницы списка со статичной страницы раздела открываем в общем шаблоне (data-src).
  function withParams(changes) {
    var src = document.documentElement.getAttribute('data-src');
    var p = src ? pageParams() : new URLSearchParams(location.search);
    Object.keys(changes).forEach(function (k) { if (changes[k]) p.set(k, changes[k]); else p.delete(k); });
    var s = p.toString();
    return (src || location.pathname.split('/').pop()) + (s ? '?' + s : '');
  }

  var configPromise = null;
  function orderConfig() {
    if (!configPromise) configPromise = catalogGet('order-config/');
    return configPromise;
  }

  /* ---------- Каталог: разделы ---------- */
  // Иконки разделов каталога. Ключ — название раздела без регистра, «ё» и знаков препинания.
  // Первая часть — разделы backend, вторая — разделы из вёрстки каталога.
  var CATEGORY_ICONS = {
    'краски базовые': '01-lakokrasochnye-materialy', 'краски 2k': '39-kraski-2k', 'лаки': '40-laki', 'грунтовки': '05-grunty',
    'шпатлевки': '08-shpatlevki', 'отвердители': '12-otverditeli', 'растворители': '17-razbaviteli-rastvoriteli',
    'разбавитель': '17-razbaviteli-rastvoriteli', 'абразивы': '02-abrazivy', 'антикоры': '38-antikory', 'герметики': '13-klei-germetiki-fiksatory',
    'инструменты': '03-ruchnoy-instrument', 'расходники': '11-lenty-skotch-izolyaciya',
    'лакокрасочные материалы': '01-lakokrasochnye-materialy', 'ручной инструмент': '03-ruchnoy-instrument', 'крепеж': '04-krepezh',
    'грунты': '05-grunty', 'пневматика шланги и фитинги': '06-pnevmatika-shlangi-fittingi', 'сиз': '07-siz',
    'очистка и обезжиривание': '09-ochistka-obezhirivanie', 'полировальные материалы': '10-polirovalnye-materialy',
    'ленты скотч и изоляция': '11-lenty-skotch-izolyaciya', 'клеи герметики и фиксаторы': '13-klei-germetiki-fiksatory',
    'пластики и ремонт пластика': '14-plastiki-remont-plastika', 'пылесосы фильтры и пылесборники': '15-pylesosy-filtry-pylesborniki',
    'малярный инструмент': '16-malyarnyy-instrument', 'разбавители и растворители': '17-razbaviteli-rastvoriteli',
    'пневмоинструмент': '18-pnevmoinstrument', 'емкости и упаковка': '19-emkosti-upakovka', 'щетки и крацовки': '20-shchetki-kracovki',
    'инструмент для кузовного ремонта': '21-instrument-kuzovnogo-remonta', 'сварочное оборудование и газовая техника': '22-svarochnoe-gazovoe',
    'автохимия и технические жидкости': '23-avtohimiya-zhidkosti', 'электрика и расходники': '24-elektrika-rashodniki',
    'диагностическое и измерительное оборудование': '25-diagnostika-izmerenie', 'подъемное оборудование': '26-podemnoe-oborovanie',
    'сверла и оснастка для сверления': '27-sverla-osnastka', 'инструмент для стекол': '28-instrument-dlya-stekol',
    'малярное оборудование': '29-malyarnoe-oborudovanie', 'мебель и хранение мастерской': '30-mebel-hranenie',
    'запчасти и комплектующие': '31-zapchasti-komplektuyushchie', 'электроинструмент': '32-elektroinstrument',
    'стекловолокно и ремонтные материалы': '33-steklovolokno-remont', 'осветительное оборудование': '34-osvetitelnoe-oborudovanie',
    'маскировочные материалы': '35-maskirovochnye-materialy', 'зарядные и пусковые устройства': '36-zaryadnye-puskovye', 'прочее': '37-prochee'
  };
  function categoryKey(value) { return String(value || '').toLowerCase().replace(/ё/g, 'е').replace(/[^a-zа-я0-9]+/g, ' ').trim(); }
  function categoryIcon(category) {
    var file = CATEGORY_ICONS[categoryKey(category)] || '37-prochee'; // новый раздел без своей иконки — «Прочее»
    return '<img class="section-tile__ill" src="/icons/' + file + '.svg" alt="" width="80" height="80" loading="lazy">';
  }
  function initCatalogRoot(root) {
    // Пока грузим, в списке стоят плитки-заглушки; статичные разделы из шаблона показываем
    // только гостю или если API не ответил — иначе они мелькают перед реальными данными.
    function done(html) { root.innerHTML = html; root.removeAttribute('aria-busy'); }
    function showGuest() {
      var tpl = document.querySelector('template[data-guest-sections]');
      done(tpl ? tpl.innerHTML : '');
    }
    orderConfig().then(function (cfg) {
      var tiles = (cfg.categories || []).filter(Boolean).map(function (c, i) {
        return '<li><a class="section-tile" href="' + categoryHref(c) + '">' +
          categoryIcon(c) + '<span class="section-tile__name">' + esc(c) + '</span></a></li>';
      });
      if (tiles.length) done(tiles.join('')); else showGuest();
    }).catch(showGuest);
  }

  /* ---------- Список товаров с фильтром ---------- */
  function initListing(root) {
    var results = root.querySelector('[data-listing-results]');
    var pager = root.querySelector('[data-pager]');
    var count = root.querySelector('[data-listing-count]');
    var form = root.querySelector('[data-listing-filter]');
    var category = param('category'), brand = param('brand'), search = param('search');
    var onlyStock = param('stock') === '1', onlyOrder = param('order') === '1';
    // Backend умеет только inStock=true («в наличии» + «под заказ» вместе). Если отмечен один пункт,
    // берём этот набор с сервера и уточняем на странице.
    var refine = onlyStock !== onlyOrder;
    var inStock = onlyStock || onlyOrder || param('inStock') === 'true' ? 'true' : '';
    var page = parseInt(param('page'), 10) || 1;

    var h1 = document.querySelector('.pagehead__title');
    var crumb = document.querySelector('.crumbs [aria-current]');
    var title = category || (search ? 'Поиск: ' + search : 'Все товары');
    if (h1) h1.textContent = title;
    if (crumb) crumb.textContent = title;
    document.title = category && !search ? category + ' — купить в Перми, цены и наличие | АвтоТерра' : title + ' — АвтоТерра';

    if (form) {
      form.elements.stock.checked = onlyStock;
      form.elements.order.checked = onlyOrder;
      form.addEventListener('submit', function (e) {
        e.preventDefault();
        var cat = form.querySelector('input[name="category"]:checked');
        var br = form.querySelector('input[name="brand"]:checked');
        location.href = withParams({
          category: cat ? cat.value : '', brand: br ? br.value : '',
          stock: form.elements.stock.checked ? '1' : '', order: form.elements.order.checked ? '1' : '', inStock: '', page: ''
        });
      });
      orderConfig().then(function (cfg) {
        function radios(name, list, current) {
          return ['<label class="check"><input type="radio" name="' + name + '" value=""' + (current ? '' : ' checked') + '><span>Все</span></label>']
            .concat((list || []).filter(Boolean).map(function (v) {
              return '<label class="check"><input type="radio" name="' + name + '" value="' + esc(v) + '"' + (v === current ? ' checked' : '') + '><span>' + esc(v) + '</span></label>';
            })).join('');
        }
        form.querySelector('[data-category-list]').innerHTML = radios('category', cfg.categories, category);
        var brandList = form.querySelector('[data-brand-list]');
        // Справочник брендов гостю недоступен — группу «Производитель» не показываем, если бренд не выбран ссылкой.
        if (!(cfg.brands || []).length && !brand) brandList.closest('fieldset').hidden = true;
        else brandList.innerHTML = radios('brand', (cfg.brands || []).length ? cfg.brands : [brand], brand);
      }).catch(function () { /* фильтр без справочников */ });
    }

    results.innerHTML = loading();
    catalogGet('products/' + qs({ page: page, page_size: refine ? 100 : 24, category: category, brand: brand, inStock: inStock, search: search }))
      .then(function (data) {
        var list = data.results || [];
        if (refine) list = list.filter(function (p) { return (p.status === 'onOrder') === onlyOrder; });
        remember(list);
        // При уточнении на странице общее число с сервера неточное — показываем, сколько видно.
        if (count) count.textContent = refine ? (list.length ? 'Показано: ' + list.length : '') : (data.count ? 'Найдено: ' + data.count : '');
        results.innerHTML = list.length
          ? '<ul class="products">' + list.map(productCard).join('') + '</ul>'
          : emptyBlock('Ничего не нашлось', 'Попробуйте другой раздел или снимите фильтры.', '<a class="btn btn--dark" href="catalog-abrazivy.html">Сбросить фильтры</a>');
        if (pager) { pager.innerHTML = pagerHtml(data.pagination, function (n) { return withParams({ page: n > 1 ? String(n) : '' }); }); pager.hidden = !pager.innerHTML; }
      })
      .catch(function (err) { results.innerHTML = errorBlock(err); });
  }

  /* ---------- Поиск ---------- */
  // Backend ищет запрос целиком как одну подстроку: «шлифблок мягкий», «P800 3M», «230x280» с латинской x
  // или «1310» вместо «13-10» у него не находятся. Если он ничего не вернул, ищем по одному слову
  // и проверяем все слова на странице, без учёта порядка, знаков и похожих русских/латинских букв.
  var CYR = 'авекмнорстух', LAT = 'abekmhopctyx';
  function swapChars(s, from, to) { return s.replace(/./g, function (c) { var i = from.indexOf(c); return i < 0 ? c : to[i]; }); }
  function searchKey(s) { return swapChars(String(s || '').toLowerCase().replace(/ё/g, 'е'), CYR, LAT).replace(/[^0-9a-zа-я]+/g, ''); }

  function looseSearch(q, maxPages) {
    var words = q.toLowerCase().replace(/ё/g, 'е').split(/\s+/).map(function (w) { return w.replace(/^[^0-9a-zа-я]+|[^0-9a-zа-я]+$/g, ''); }).filter(Boolean);
    var keys = words.map(searchKey).filter(Boolean);
    if (!keys.length) return Promise.resolve([]);
    var anchor = words.slice().sort(function (a, b) { return b.length - a.length; })[0];
    // Варианты одного слова для сервера: как ввели, с русскими и с латинскими буквами, самая длинная часть из одних букв или цифр.
    var parts = anchor.match(/[a-zа-я]+|[0-9]+/g) || [];
    var longest = parts.sort(function (a, b) { return b.length - a.length; })[0] || '';
    var variants = [anchor, swapChars(anchor, LAT, CYR), swapChars(anchor, CYR, LAT)];
    if (longest.length >= 3) variants.push(longest);
    variants = variants.filter(function (v, i) { return variants.indexOf(v) === i; });

    var found = {}, order = [];
    function take(list) {
      list.forEach(function (p) {
        var hay = [p.name, p.sku, p.brand, p.category].map(searchKey).join('|');
        if (!found[p.id] && keys.every(function (k) { return hay.indexOf(k) >= 0; })) { found[p.id] = p; order.push(p); }
      });
    }
    function fetchVariant(v, page) {
      return catalogGet('products/' + qs({ search: v, page: page, page_size: 100 })).then(function (data) {
        take(data.results || []);
        if (data.pagination && data.pagination.hasNext && page < (maxPages || 3)) return fetchVariant(v, page + 1);
      });
    }
    return variants.reduce(function (chain, v) { return chain.then(function () { return fetchVariant(v, 1); }); }, Promise.resolve())
      .then(function () {
        // Точное совпадение артикула — первым.
        var k = searchKey(q);
        return order.sort(function (a, b) { return (searchKey(b.sku) === k) - (searchKey(a.sku) === k); });
      });
  }

  function initSearch(root) {
    var q = param('q').trim();
    var input = document.getElementById('search-q');
    if (input) input.value = q;
    if (!q) return;
    var page = parseInt(param('page'), 10) || 1;
    var PER = 24;
    var hrefFor = function (n) { return withParams({ page: n > 1 ? String(n) : '' }); };
    function show(list, count, pagination) {
      remember(list);
      root.innerHTML = list.length
        ? '<p class="toolbar__count">Найдено: ' + count + '</p><ul class="products">' + list.map(productCard).join('') + '</ul>' +
          '<nav class="pager" aria-label="Страницы">' + pagerHtml(pagination, hrefFor) + '</nav>'
        : emptyBlock('По запросу «' + q + '» ничего нет', 'Проверьте артикул или попробуйте другое название.', '<a class="btn btn--dark" href="catalog.html">В каталог</a>');
    }
    root.innerHTML = loading('Ищем «' + q + '»…');
    catalogGet('products/' + qs({ search: q, page: page, page_size: PER })).then(function (data) {
      var list = data.results || [];
      if (list.length || page > 1 && data.count) return show(list, data.count, data.pagination);
      return looseSearch(q).then(function (all) {
        var total = Math.max(1, Math.ceil(all.length / PER)), cur = Math.min(page, total);
        show(all.slice((cur - 1) * PER, cur * PER), all.length, { page: cur, totalPages: total, hasNext: cur < total, hasPrevious: cur > 1 });
      });
    }).catch(function (err) { root.innerHTML = errorBlock(err); });
  }

  /* ---------- Подсказки в строке поиска ---------- */
  function initSuggest(input) {
    var form = input.closest('form');
    var box = document.createElement('div');
    box.className = 'suggest';
    box.id = input.id + '-suggest';
    box.setAttribute('role', 'listbox');
    box.hidden = true;
    form.appendChild(box);
    input.setAttribute('autocomplete', 'off');
    input.setAttribute('aria-controls', box.id);
    input.setAttribute('aria-autocomplete', 'list');
    var timer, seq = 0, active = -1;

    function close() { box.hidden = true; active = -1; }
    function items() { return box.querySelectorAll('.suggest__item'); }
    function highlight(i) {
      var list = items();
      if (!list.length) return;
      active = (i + list.length) % list.length;
      list.forEach(function (a, n) { a.classList.toggle('is-active', n === active); });
      list[active].scrollIntoView({ block: 'nearest' });
    }
    function render(q, list) {
      var all = 'search.html?q=' + encodeURIComponent(q);
      box.innerHTML = list.length
        ? list.slice(0, 8).map(function (p) {
            return '<a class="suggest__item" role="option" href="' + esc(productHref(p)) + '">' +
              '<span class="suggest__img">' + productImage(p) + '</span>' +
              '<span class="suggest__text"><b>' + esc(p.name) + '</b><small>Арт. ' + esc(p.sku) + (p.brand ? ' · ' + esc(p.brand) : '') + '</small></span>' +
              (p.price == null ? '' : '<span class="suggest__price">' + money(p.price) + '</span>') + '</a>';
          }).join('') + '<a class="suggest__all" href="' + all + '">Все результаты</a>'
        : '<p class="suggest__empty">Ничего не нашлось. Проверьте артикул или напишите название короче.</p>';
      box.hidden = false;
      active = -1;
    }

    input.addEventListener('input', function () {
      clearTimeout(timer);
      var q = input.value.trim();
      if (q.length < 2) { close(); return; }
      timer = setTimeout(function () {
        var my = ++seq;
        catalogGet('products/' + qs({ search: q, page_size: 8 }))
          .then(function (data) { return (data.results || []).length ? data.results : looseSearch(q, 1); })
          .then(function (list) { if (my === seq) { remember(list); render(q, list); } })
          .catch(function () { if (my === seq) close(); });
      }, 250);
    });
    input.addEventListener('keydown', function (e) {
      if (box.hidden) return;
      if (e.key === 'ArrowDown') { e.preventDefault(); highlight(active + 1); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); highlight(active - 1); }
      else if (e.key === 'Escape') close();
      else if (e.key === 'Enter' && active >= 0) { e.preventDefault(); location.href = items()[active].href; }
    });
    input.addEventListener('focus', function () { if (box.innerHTML && input.value.trim().length >= 2) box.hidden = false; });
    document.addEventListener('click', function (e) { if (!form.contains(e.target)) close(); });
  }

  /* ---------- Карточка товара ---------- */
  function initProduct(root) {
    var id = param('id');
    if (!/^\d+$/.test(id)) { root.innerHTML = emptyBlock('Товар не выбран', 'Откройте товар из каталога.', '<a class="btn btn--red" href="catalog.html">В каталог</a>'); return; }
    root.innerHTML = loading();
    var sku = param('sku');
    function guestLoad() {
      return sku ? request('products/' + qs({ search: sku, page_size: 50 }), { auth: false }) : Promise.reject(new ApiError(401, null));
    }
    var load = session.token()
      ? request('products/quote/?ids=' + id).catch(function (err) {
        if (err.status === 401 && !session.token()) return guestLoad(); // вход истёк — карточка как гостю
        throw err;
      })
      : guestLoad();
    load.then(function (data) {
      var p = (data.results || []).filter(function (x) { return String(x.id) === String(id); })[0];
      if (!p) { root.innerHTML = emptyBlock('Товар недоступен', 'Возможно, его сняли с продажи.', '<a class="btn btn--red" href="catalog.html">В каталог</a>'); return; }
      remember([p]);
      renderProduct(root, p);
    }).catch(function (err) { root.innerHTML = errorBlock(err); });
  }

  function renderProduct(root, p) {
    var st = stockInfo(p);
    document.title = p.seoTitle || p.name + ' — купить в Перми | АвтоТерра';
    // Описание для поисковиков и мессенджеров — из описания товара или из названия, артикула и бренда.
    var about = p.seoDescription || (p.description ? String(p.description).replace(/\s+/g, ' ') : p.name + ' — купить в Перми в АвтоТерра. Артикул ' + p.sku + (p.brand ? ', ' + p.brand : '') + '.').slice(0, 160);
    [['name', 'description'], ['property', 'og:description']].forEach(function (m) {
      var el = document.head.querySelector('meta[' + m[0] + '="' + m[1] + '"]');
      if (!el) { el = document.createElement('meta'); el.setAttribute(m[0], m[1]); document.head.appendChild(el); }
      el.setAttribute('content', about);
    });
    var ogTitle = document.head.querySelector('meta[property="og:title"]');
    if (!ogTitle) { ogTitle = document.createElement('meta'); ogTitle.setAttribute('property', 'og:title'); document.head.appendChild(ogTitle); }
    ogTitle.setAttribute('content', document.title);
    var ogImage = document.head.querySelector('meta[property="og:image"]');
    if (ogImage && p.images && p.images[0]) ogImage.setAttribute('content', p.images[0]);
    var canonicalUrl = new URL('/product.html', location.origin);
    canonicalUrl.searchParams.set('id', p.id);
    canonicalUrl.searchParams.set('sku', p.sku);
    var canonical = document.head.querySelector('link[rel="canonical"]');
    if (!canonical) { canonical = document.createElement('link'); canonical.rel = 'canonical'; document.head.appendChild(canonical); }
    canonical.href = canonicalUrl.href;
    var structured = document.getElementById('at-product-schema');
    if (!structured) { structured = document.createElement('script'); structured.id = 'at-product-schema'; structured.type = 'application/ld+json'; document.head.appendChild(structured); }
    var schema = {'@context': 'https://schema.org', '@type': 'Product', name: p.name,
      sku: p.sku, description: p.description || about, url: canonicalUrl.href};
    if (p.brand) schema.brand = {'@type': 'Brand', name: p.brand};
    if (p.images && p.images.length) schema.image = p.images;
    structured.textContent = JSON.stringify(schema);
    var h1 = document.querySelector('.pagehead__title');
    if (h1) h1.textContent = p.name;
    var crumbs = document.querySelector('.crumbs ol');
    if (crumbs) {
      crumbs.innerHTML = '<li><a href="index.html">Главная</a></li><li><a href="catalog.html">Каталог</a></li>' +
        (p.category ? '<li><a href="' + categoryHref(p.category) + '">' + esc(p.category) + '</a></li>' : '') +
        '<li><span aria-current="page">' + esc(p.name) + '</span></li>';
    }

    var images = (p.images || []).slice(0, 15);
    var thumbs = images.length > 1
      ? '<div class="pcard__thumbs">' + images.map(function (src, i) {
          return '<button type="button" class="pcard__thumb' + (i ? '' : ' is-active') + '" data-thumb="' + esc(src) + '"><img src="' + esc(src) + '" alt="" loading="lazy"></button>';
        }).join('') + '</div>'
      : '';

    var specs = [
      ['Артикул', p.sku], ['Доп. артикул', p.wbArticle], ['Бренд', p.brand], ['Раздел', p.category], ['Группа', p.groupName],
      ['Цвет', p.color], ['Объём', p.volume ? p.volume : ''], ['Вес', p.weight ? p.weight + ' кг' : ''], ['Штрихкод', p.barcode]
    ].filter(function (r) { return r[1]; });

    root.innerHTML =
      '<div class="pcard" data-buy>' +
        '<div class="pcard__gallery"><div class="pcard__main">' +
          (images[0] ? '<img data-gallery-main src="' + esc(images[0]) + '" alt="' + esc(p.name) + '">' : ICON_NOIMG) +
        '</div>' + thumbs + '</div>' +
        '<div class="pcard__info">' +
          '<div class="pcard__meta"><span>Артикул: <b>' + esc(p.sku) + '</b></span><span class="stock ' + st.cls + '">' + st.text + '</span>' +
            (p.brand ? '<span>Бренд: <b>' + esc(p.brand) + '</b></span>' : '') + '</div>' +
          '<div class="pcard__buybox"><span class="corner corner--tr" aria-hidden="true"></span>' +
            '<div class="pcard__price">' + priceHtml(p) + '</div>' +
            (p.hasDiscount && p.discountPercent ? '<p class="pcard__discount">Ваша скидка: ' + esc(p.discountPercent) + '%</p>' : '') +
            buyHtml(p, true) +
            (session.token() ? '<a class="btn btn--line-dark btn--block" href="basket.html">Перейти в корзину</a>'
              : '<p class="pcard__guest">Цена розничная. Цены для вашей компании и заказ — после входа. <a href="login.html?tab=register">Регистрация</a></p>') +
          '</div>' +
          '<div class="pcard__advice pcard__advice--plain"><p>Не уверены, что подойдёт? Подскажем по совместимости и расходу.</p>' +
            '<button class="link-btn" type="button" data-callback="Консультация: ' + esc(p.sku + ' ' + p.name) + '">Спросить мастера</button></div>' +
        '</div>' +
      '</div>' +
      '<div class="ptabs"><div class="ptabs__nav" role="tablist">' +
        '<button type="button" class="ptabs__tab is-active" role="tab" aria-selected="true" data-tab="desc">Описание</button>' +
        '<button type="button" class="ptabs__tab" role="tab" aria-selected="false" data-tab="specs">Характеристики</button>' +
        '<button type="button" class="ptabs__tab" role="tab" aria-selected="false" data-tab="delivery">Оплата и доставка</button>' +
      '</div>' +
      '<div class="ptabs__pane content" data-pane="desc" role="tabpanel">' +
        (p.description ? '<p>' + esc(p.description).replace(/\n+/g, '</p><p>') + '</p>' : '<p>Описание готовим. Позвоните или оставьте заявку — расскажем о товаре подробно.</p>') +
        (p.videoUrl ? '<p><a href="' + esc(p.videoUrl) + '" target="_blank" rel="noopener">Смотреть видео о товаре</a></p>' : '') +
      '</div>' +
      '<div class="ptabs__pane" data-pane="specs" role="tabpanel" hidden><dl class="specs">' +
        specs.map(function (r) { return '<div><dt>' + esc(r[0]) + '</dt><dd>' + esc(r[1]) + '</dd></div>'; }).join('') +
      '</dl></div>' +
      '<div class="ptabs__pane content" data-pane="delivery" role="tabpanel" hidden>' +
        '<p>Заказ подтверждает оператор: проверяет остатки и цену, после этого заказ можно оплатить онлайн. Забрать заказ можно в магазине в Перми (ул. Героев Хасана, 37Б или ул. Лодыгина, 26) Доставляем по Перми штатными водителями, в другие города — транспортными компаниями.</p>' +
        '<p>Подробнее: <a href="delivery.html">условия доставки</a>, <a href="payment.html">способы оплаты</a>, <a href="warranty.html">гарантия и возврат</a>.</p>' +
      '</div></div>' +
      '<section class="related" data-related hidden><h2 class="related__title">Ещё в этом разделе</h2><ul class="products products--compact"></ul></section>';

    if (!p.category) return;
    catalogGet('products/' + qs({ category: p.category, page_size: 5 })).then(function (data) {
      var list = (data.results || []).filter(function (x) { return String(x.id) !== String(p.id); }).slice(0, 4);
      if (!list.length) return;
      remember(list);
      var sec = root.querySelector('[data-related]');
      sec.querySelector('ul').innerHTML = list.map(productCard).join('');
      sec.hidden = false;
    }).catch(function () { /* блок «Ещё» необязателен */ });
  }

  /* ---------- Корзина и оформление заказа ---------- */
  function initBasket(root) {
    if (!session.token()) { root.innerHTML = loginPrompt('Войдите, чтобы оформить заказ по вашим ценам.'); return; }
    var items = cart.items();
    if (!items.length) {
      root.innerHTML = emptyBlock('Ваша корзина пуста', 'Добавьте товары из каталога — цены и остатки показываем для вашей компании.', '<a class="btn btn--red" href="catalog.html">Перейти в каталог</a>');
      return;
    }
    root.innerHTML = loading('Обновляем цены и остатки…');
    // Цены могли измениться с момента добавления: перед оформлением берём актуальные с сервера.
    var ids = items.map(function (i) { return i.id; }).slice(0, 200).join(',');
    Promise.all([request('products/quote/?ids=' + ids), orderConfig()]).then(function (res) {
      var products = {};
      (res[0].results || []).forEach(function (p) { products[String(p.id)] = p; });
      remember(res[0].results);
      renderBasket(root, products, res[1]);
    }).catch(function (err) { root.innerHTML = errorBlock(err); });
  }

  function renderBasket(root, products, cfg) {
    var items = cart.items();
    var gone = items.filter(function (i) { return !products[i.id]; });
    if (gone.length) { gone.forEach(function (i) { cart.remove(i.id); }); items = cart.items(); }
    if (!items.length) { initBasket(root); return; }

    var client = cfg.client || {};
    var stores = cfg.stores || [];
    var total = 0;
    var rows = items.map(function (i) {
      var p = products[i.id];
      var sum = p.price * i.qty;
      total += sum;
      var st = stockInfo(p);
      var short = p.status !== 'onOrder' && (p.status === 'outOfStock' || p.quantity < i.qty);
      return '<li class="cart__row" data-id="' + esc(p.id) + '">' +
        '<a class="cart__img" href="' + esc(productHref(p)) + '">' + productImage(p) + '</a>' +
        '<div class="cart__info"><a class="product__name" href="' + esc(productHref(p)) + '">' + esc(p.name) + '</a>' +
          '<div class="product__meta"><span>Арт. ' + esc(p.sku) + '</span><span class="stock ' + st.cls + '">' + st.text + '</span>' +
          (short ? '<span class="cart__warn">Доступно: ' + esc(p.quantity) + ' шт.</span>' : '') + '</div></div>' +
        '<div class="cart__price">' + money(p.price) + '<small>/шт</small></div>' +
        '<div class="qty"><button type="button" data-cart-step="-1" aria-label="Меньше">−</button>' +
          '<input type="number" min="1" step="1" value="' + i.qty + '" data-cart-qty aria-label="Количество">' +
          '<button type="button" data-cart-step="1" aria-label="Больше">+</button></div>' +
        '<div class="cart__sum">' + money(sum) + '</div>' +
        '<button class="cart__del" type="button" data-cart-del aria-label="Удалить">×</button>' +
        '</li>';
    }).join('');

    var cashAllowed = !!client.cashPaymentAllowed;
    root.innerHTML =
      '<div class="cart">' +
        '<ul class="cart__list">' + rows + '</ul>' +
        '<form class="checkout form form--light" data-checkout novalidate>' +
          '<p class="checkout__title">Оформление заказа</p>' +
          '<div class="checkout__total"><span>Итого</span><b>' + money(total) + '</b></div>' +
          '<p class="form__note">Итоговую цену фиксирует сервер при оформлении. Оператор проверит наличие и подтвердит заказ — после этого его можно оплатить.</p>' +
          '<label class="field"><span>Получение</span><select name="delivery">' +
            '<option value="city">Доставка по Перми штатным водителем</option>' +
            '<option value="tk">Транспортной компанией (в другие города)</option>' +
            '<option value="self_pickup">Самовывоз из магазина</option></select></label>' +
          '<label class="field" data-pickup hidden><span>Магазин для самовывоза</span><select name="pickupPoint">' +
            SHOPS.map(function (a) { return '<option>' + esc(a) + '</option>'; }).join('') + '</select></label>' +
          (stores.length ? '<label class="field" data-delivery-point><span>Точка / адрес доставки</span><select name="storeId">' +
            stores.map(function (s) { return '<option value="' + esc(s.id) + '">' + esc(s.name + (s.address ? ' — ' + s.address : '')) + '</option>'; }).join('') +
            '</select></label>' : '') +
          '<label class="field"><span>Оплата</span><select name="paymentMethod">' +
            '<option value="online">Онлайн после подтверждения (ЮKassa)</option>' +
            (cashAllowed ? '<option value="cash">Наличными водителю</option>' : '') + '</select></label>' +
          '<label class="field"><span>Комментарий</span><textarea name="comment" rows="3" placeholder="Например: позвонить за час"></textarea></label>' +
          '<button class="btn btn--red btn--block" type="submit">Оформить заказ</button>' +
          '<p class="form__status" data-status role="status"></p>' +
        '</form>' +
      '</div>';

    root.querySelectorAll('[data-cart-step]').forEach(function (b) {
      b.addEventListener('click', function () {
        var row = b.closest('.cart__row');
        var input = row.querySelector('[data-cart-qty]');
        var v = Math.max(1, (parseInt(input.value, 10) || 1) + parseInt(b.getAttribute('data-cart-step'), 10));
        cart.setQty(row.getAttribute('data-id'), v);
        renderBasket(root, products, cfg);
      });
    });
    root.querySelectorAll('[data-cart-qty]').forEach(function (input) {
      input.addEventListener('change', function () {
        cart.setQty(input.closest('.cart__row').getAttribute('data-id'), Math.max(1, parseInt(input.value, 10) || 1));
        renderBasket(root, products, cfg);
      });
    });
    root.querySelectorAll('[data-cart-del]').forEach(function (b) {
      b.addEventListener('click', function () { cart.remove(b.closest('.cart__row').getAttribute('data-id')); renderBasket(root, products, cfg); });
    });

    var form = root.querySelector('[data-checkout]');
    var payment = form.elements.paymentMethod;
    form.elements.delivery.addEventListener('change', function () {
      // Наличные — только водителю при доставке по Перми.
      var city = form.elements.delivery.value === 'city';
      if (!city && payment.value === 'cash') payment.value = 'online';
      Array.prototype.forEach.call(payment.options, function (o) { if (o.value === 'cash') o.disabled = !city; });
      var pickup = form.elements.delivery.value === 'self_pickup';
      form.querySelector('[data-pickup]').hidden = !pickup;
      var point = form.querySelector('[data-delivery-point]');
      if (point) point.hidden = pickup;
    });
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var status = form.querySelector('[data-status]');
      var btn = form.querySelector('[type="submit"]');
      btn.disabled = true;
      status.className = 'form__status';
      status.textContent = 'Отправляем заказ…';
      // В API два способа получения: courier и self_pickup. Транспортная компания — это courier
      // с пометкой для оператора; магазин самовывоза тоже передаём в комментарии.
      var delivery = form.elements.delivery.value;
      var note = delivery === 'self_pickup' ? 'Самовывоз: ' + form.elements.pickupPoint.value + '. '
        : delivery === 'tk' ? 'Отправка транспортной компанией. ' : '';
      var body = {
        deliveryMethod: delivery === 'self_pickup' ? 'self_pickup' : 'courier',
        paymentMethod: payment.value,
        comment: note + form.elements.comment.value.trim(),
        items: cart.items().map(function (i) { return { productId: i.id, quantity: i.qty }; })
      };
      if (form.elements.storeId && body.deliveryMethod === 'courier') body.storeId = form.elements.storeId.value;
      request('orders/create/', { method: 'POST', body: body }).then(function (res) {
        cart.clear();
        location.href = 'account.html?order=' + encodeURIComponent(res.order.id) + '&created=1';
      }).catch(function (err) {
        btn.disabled = false;
        status.className = 'form__status is-err';
        var msg = err.message;
        if (err.data && err.data.shortages) {
          msg += ' ' + err.data.shortages.map(function (s) { return s.name + ': доступно ' + s.available; }).join('; ');
        }
        status.textContent = msg;
      });
    });
  }

  /* ---------- Вход и регистрация ---------- */
  function initLogin(root) {
    var next = param('next');
    if (!/^(?:[\w-]+\/)?[\w.-]+\.html(\?.*)?$/.test(next)) next = 'account.html';
    var tabs = root.querySelectorAll('[data-auth-tab]');
    function show(name) {
      tabs.forEach(function (t) { var on = t.getAttribute('data-auth-tab') === name; t.classList.toggle('is-active', on); t.setAttribute('aria-selected', on); });
      root.querySelectorAll('[data-auth-pane]').forEach(function (p) { p.hidden = p.getAttribute('data-auth-pane') !== name; });
    }
    tabs.forEach(function (t) { t.addEventListener('click', function () { show(t.getAttribute('data-auth-tab')); }); });
    show(param('tab') === 'register' ? 'register' : 'login');

    function setStatus(form, text, ok) {
      var s = form.querySelector('[data-status]');
      s.textContent = text;
      s.className = 'form__status ' + (ok ? 'is-ok' : 'is-err');
    }

    var loginForm = root.querySelector('[data-login-form]');
    // CMS may restore the old manager-only note; replace it after CMS initialization.
    var recoveryNote = loginForm.querySelector('.form__note');
    if (recoveryNote) {
      recoveryNote.textContent = '';
      var recoveryLink = document.createElement('a');
      recoveryLink.href = '/reset-password.html';
      recoveryLink.textContent = 'Забыли пароль?';
      recoveryNote.appendChild(recoveryLink);
    }
    loginForm.addEventListener('submit', function (e) {
      e.preventDefault();
      var btn = loginForm.querySelector('[type="submit"]');
      var login = loginForm.elements.login.value.trim();
      if (!login || !loginForm.elements.password.value) { setStatus(loginForm, 'Введите телефон, email или логин и пароль.', false); return; }
      // Похоже на телефон — приводим к +7XXXXXXXXXX; email и логин отправляем как есть: backend сам пробует оба варианта.
      if (/^[\d\s()+-]+$/.test(login) && login.replace(/\D/g, '').length >= 10) login = normalizePhone(login);
      btn.disabled = true;
      setStatus(loginForm, 'Входим…', true);
      request('login/', { method: 'POST', auth: false, body: { phone: login, password: loginForm.elements.password.value } })
        .then(function (res) {
          if (res.user.role !== 'autoservice' && res.user.role !== 'client') {
            throw new ApiError(403, { detail: 'На сайте работает кабинет клиента. Для роли «' + res.user.role + '» используйте приложение АвтоТерра.' });
          }
          session.save(res.token, res.user);
          return request('auth/me/').then(function (me) { session.save(res.token, me); }, function () { /* профиль догрузится в кабинете */ });
        })
        .then(function () { location.href = next; })
        .catch(function (err) { btn.disabled = false; setStatus(loginForm, err.message, false); });
    });

    var regForm = root.querySelector('[data-register-form]');
    var region = regForm.elements.region_id;
    request('regions/', { auth: false }).then(function (data) {
      region.innerHTML = '<option value="">Выберите регион</option>' + (data.results || []).filter(function (r) { return r.active !== false; })
        .map(function (r) { return '<option value="' + esc(r.id) + '">' + esc(r.name) + '</option>'; }).join('');
    }).catch(function () { region.innerHTML = '<option value="">Не удалось загрузить регионы</option>'; });
    if (param('ref')) regForm.elements.referralCode.value = param('ref');

    regForm.addEventListener('submit', function (e) {
      e.preventDefault();
      var f = regForm.elements;
      var btn = regForm.querySelector('[type="submit"]');
      var body = {
        username: normalizePhone(f.phone.value), password: f.password.value, inn: f.inn.value.replace(/\D/g, ''),
        region_id: f.region_id.value, company_name: f.company_name.value.trim(), contact_name: f.contact_name.value.trim(),
        store_address: f.store_address.value.trim(), email: f.email.value.trim(), category: f.category.value,
        termsAccepted: f.termsAccepted.checked, personalDataConsent: f.personalDataConsent.checked
      };
      if (f.referralCode.value.trim()) body.referralCode = f.referralCode.value.trim();
      var problem =
        body.username.length < 12 ? 'Укажите телефон полностью: +7 и 10 цифр.' :
        body.password.length < 8 ? 'Пароль — не меньше 8 символов.' :
        [10, 12].indexOf(body.inn.length) < 0 ? 'ИНН должен состоять из 10 или 12 цифр.' :
        !body.region_id ? 'Выберите регион.' :
        !body.termsAccepted || !body.personalDataConsent ? 'Нужно согласие с условиями и на обработку персональных данных.' : '';
      if (problem) { setStatus(regForm, problem, false); return; }
      btn.disabled = true;
      setStatus(regForm, 'Отправляем заявку…', true);
      request('auth/register/', { method: 'POST', auth: false, body: body })
        .then(function (res) {
          session.save(res.token, { phone: body.username, role: 'autoservice', status: res.client && res.client.status, client: res.client });
          location.href = 'account.html' + (res.requires_approval ? '?registered=1' : '');
        })
        .catch(function (err) { btn.disabled = false; setStatus(regForm, err.message, false); });
    });
  }

  /* ---------- Личный кабинет ---------- */
  function initAccount(root) {
    if (!session.token()) { location.replace(loginUrl()); return; }
    root.innerHTML = loading();
    request('auth/me/').then(function (me) {
      session.save(session.token(), me);
      updateHeader();
      renderAccount(root, me);
    }).catch(function (err) { root.innerHTML = errorBlock(err); });
  }

  function renderAccount(root, me) {
    var c = me.client || {};
    var d = me.distributor || {};
    var notice = '';
    if (param('paid')) notice = '<p class="notice">Проверяем оплату в ЮKassa. Статус заказа ниже — если он ещё не «Оплачен», обновите страницу через минуту.</p>';
    if (param('created')) notice = '<p class="notice notice--ok">Заказ оформлен. Оператор проверит наличие и подтвердит его — статус обновится здесь.</p>';
    if (me.status && me.status !== 'active') {
      notice += '<p class="notice">' + esc(CLIENT_STATUS[me.status] || 'Аккаунт не активен') +
        '. После проверки менеджер откроет доступ к каталогу и заказам. Вопросы — по телефону <a href="tel:+73422072790">+7 (342) 207-27-90</a>.</p>';
    }
    root.innerHTML =
      notice +
      '<div class="acc">' +
        '<div class="acc__side"><section class="acc__card"><p class="eyebrow eyebrow--red">Компания</p>' +
          '<p class="acc__name">' + esc(c.name || me.phone) + '</p>' +
          '<dl class="specs">' +
            (c.inn ? '<div><dt>ИНН</dt><dd>' + esc(c.inn) + '</dd></div>' : '') +
            (c.contact ? '<div><dt>Контакт</dt><dd>' + esc(c.contact) + '</dd></div>' : '') +
            '<div><dt>Телефон</dt><dd>' + esc(me.phone) + '</dd></div>' +
            (c.region ? '<div><dt>Регион</dt><dd>' + esc(c.region) + '</dd></div>' : '') +
            (d.name ? '<div><dt>Дистрибьютор</dt><dd>' + esc(d.name) + '</dd></div>' : '') +
            (c.partnerStatus ? '<div><dt>Статус партнёра</dt><dd>' + esc(c.partnerStatus) + '</dd></div>' : '') +
          '</dl>' +
          '<div class="acc__actions"><a class="btn btn--red" href="catalog.html">Каталог</a><button class="btn btn--dark" type="button" data-logout>Выйти</button></div>' +
        '</section>' +
          appCard() + '</div>' +
        '<section class="acc__orders"><h2>Заказы</h2><div data-orders>' + loading() + '</div></section>' +
      '</div>';
    if (me.status === 'active') loadOrders(root.querySelector('[data-orders]'));
    else root.querySelector('[data-orders]').innerHTML = '<p class="filter__empty">Заказы станут доступны после проверки аккаунта.</p>';
  }

  // Баннер приложения: бейджи магазинов копируем из подвала, чтобы ссылки жили в одном месте.
  function appCard() {
    var stores = document.querySelector('.ftr .stores');
    if (!stores) return '';
    return '<aside class="app-card"><div class="app-card__head"><img src="/img/app/app-icon.png" alt="" width="48" height="48">' +
      '<p class="app-card__title">Заказы и подбор цвета — в приложении</p></div>' +
      '<p>Тот же логин и пароль. Уведомления о статусах заказов приходят на телефон.</p>' + stores.outerHTML + '</aside>';
  }

  function loadOrders(box) {
    var page = parseInt(param('page'), 10) || 1;
    var focus = param('order');
    box.innerHTML = loading();
    // Карточка конкретного заказа запрашивается отдельно: так backend сверяет статус платежа с ЮKassa.
    var detail = /^\d+$/.test(focus) ? request('orders/' + focus + '/').catch(function () { return null; }) : Promise.resolve(null);
    detail.then(function () { return request('orders/' + qs({ page: page, page_size: 10 })); }).then(function (data) {
      var list = data.results || [];
      if (!list.length) { box.innerHTML = '<p class="filter__empty">Заказов пока нет.</p>'; return; }
      box.innerHTML = '<ul class="orders">' + list.map(function (o) { return orderHtml(o, String(o.id) === focus); }).join('') + '</ul>' +
        '<nav class="pager" aria-label="Страницы">' + pagerHtml(data.pagination, function (n) { return withParams({ page: n > 1 ? String(n) : '', order: '', created: '' }); }) + '</nav>';
      bindOrderActions(box);
    }).catch(function (err) { box.innerHTML = errorBlock(err); });
  }

  function orderHtml(o, open) {
    var actions = [];
    if (o.pendingPayment && o.pendingPayment.confirmationUrl) {
      actions.push('<a class="btn btn--red" href="' + esc(o.pendingPayment.confirmationUrl) + '">Продолжить оплату</a>');
    } else if (o.isPayable) {
      actions.push('<button class="btn btn--red" type="button" data-order-pay="' + esc(o.id) + '">Оплатить ' + money(o.totalAmount - (o.bonusApplied || 0)) + '</button>');
      if (o.bonusAvailable > 0) actions.push('<label class="check"><input type="checkbox" data-use-bonus><span>Списать бонусы (доступно ' + money(o.bonusAvailable) + ')</span></label>');
    }
    if (o.status === 'adjusted') actions.push('<button class="btn btn--red" type="button" data-order-accept="' + esc(o.id) + '">Согласиться с изменениями</button>');
    if (o.canChooseCash) actions.push('<button class="btn btn--dark" type="button" data-order-cash="' + esc(o.id) + '">Оплачу наличными водителю</button>');
    if (['new', 'confirmed', 'adjusted'].indexOf(o.status) >= 0) actions.push('<button class="link-btn" type="button" data-order-cancel="' + esc(o.id) + '">Отменить заказ</button>');

    return '<li class="order' + (open ? ' is-open' : '') + '" data-order="' + esc(o.id) + '">' +
      '<button class="order__head" type="button" data-order-toggle aria-expanded="' + (open ? 'true' : 'false') + '">' +
        '<span class="order__num">' + esc(o.documentNumber) + '</span>' +
        '<span class="order__date">' + dateRu(o.createdAt) + '</span>' +
        '<span class="order__status order__status--' + esc(o.status) + '">' + esc(ORDER_STATUS[o.status] || o.status) + '</span>' +
        '<b class="order__total">' + money(o.totalAmount) + '</b>' +
      '</button>' +
      '<div class="order__body">' +
        '<table><thead><tr><th>Товар</th><th>Кол-во</th><th>Цена</th><th>Сумма</th></tr></thead><tbody>' +
          (o.items || []).map(function (i) {
            return '<tr><td>' + esc(i.name) + '<br><small>Арт. ' + esc(i.sku) + '</small></td><td>' + esc(i.quantity) + '</td><td>' + money(i.price) + '</td><td>' + money(i.price * i.quantity) + '</td></tr>';
          }).join('') +
        '</tbody></table>' +
        '<dl class="specs">' +
          '<div><dt>Получение</dt><dd>' + (o.deliveryMethod === 'self_pickup' ? 'Самовывоз' : (/^Отправка транспортной компанией/.test(o.comment || '') ? 'Транспортная компания' : 'Доставка водителем') + (o.storeAddress ? ' — ' + esc(o.storeAddress) : '')) + '</dd></div>' +
          '<div><dt>Оплата</dt><dd>' + (o.paymentMethod === 'cash' ? 'Наличными водителю' : 'Онлайн') + (o.paidAt ? ', оплачен ' + dateRu(o.paidAt) : '') + '</dd></div>' +
          (o.bonusApplied ? '<div><dt>Списано бонусов</dt><dd>' + money(o.bonusApplied) + '</dd></div>' : '') +
          (o.estimatedDeliveryDate ? '<div><dt>Доставка</dt><dd>' + dateRu(o.estimatedDeliveryDate) + '</dd></div>' : '') +
          (o.comment ? '<div><dt>Комментарий</dt><dd>' + esc(o.comment) + '</dd></div>' : '') +
          (o.rejectionReason ? '<div><dt>Причина</dt><dd>' + esc(o.rejectionReason) + '</dd></div>' : '') +
        '</dl>' +
        (actions.length ? '<div class="order__actions">' + actions.join('') + '</div>' : '') +
        '<p class="form__status" data-status role="status"></p>' +
      '</div></li>';
  }

  function bindOrderActions(box) {
    function act(btn, path, body, done) {
      var li = btn.closest('[data-order]');
      var status = li.querySelector('[data-status]');
      btn.disabled = true;
      status.className = 'form__status';
      status.textContent = 'Секунду…';
      request(path, { method: 'POST', body: body || {} }).catch(function (err) {
        // Если на backend не разрешён домен сайта (YOOKASSA_WEB_RETURN_ORIGINS), платёж отклоняется
        // до создания и списания бонусов — повторяем без returnUrl, ЮKassa вернёт на страницу по умолчанию.
        if (body && body.returnUrl && err.status === 400 && /адрес возврата/i.test(err.message)) {
          var retry = {};
          Object.keys(body).forEach(function (k) { if (k !== 'returnUrl') retry[k] = body[k]; });
          return request(path, { method: 'POST', body: retry });
        }
        throw err;
      }).then(done).catch(function (err) {
        btn.disabled = false;
        status.className = 'form__status is-err';
        status.textContent = err.message;
        // Текст под кнопкой легко не заметить — дублируем ошибку всплывающим сообщением.
        if (window.ATtoast) window.ATtoast(err.message, false);
      });
    }
    function reload(id) { location.href = withParams({ order: id, created: '' }); }

    box.addEventListener('click', function (e) {
      var t;
      if ((t = e.target.closest('[data-order-toggle]'))) {
        var li = t.closest('[data-order]');
        var open = li.classList.toggle('is-open');
        t.setAttribute('aria-expanded', open);
        return;
      }
      if ((t = e.target.closest('[data-order-pay]'))) {
        var id = t.getAttribute('data-order-pay');
        var bonus = t.closest('[data-order]').querySelector('[data-use-bonus]');
        // returnUrl — куда ЮKassa вернёт клиента; backend принимает только адреса из своего белого списка.
        var payBody = { returnUrl: location.origin + location.pathname.replace(/[^/]*$/, '') + 'account.html?order=' + encodeURIComponent(id) + '&paid=1' };
        if (bonus && bonus.checked) payBody.useBonus = true;
        act(t, 'orders/' + id + '/pay/', payBody, function (res) {
          var url = res.payment && res.payment.confirmationUrl;
          // Возврат из ЮKassa не подтверждает оплату — статус всегда берём из GET /orders/{id}/.
          if (url) { location.href = url; return; }
          var st = res.payment && res.payment.status;
          // succeeded — заказ закрыт бонусами; иначе ЮKassa ещё не выдала ссылку, её покажет «Продолжить оплату».
          if (st !== 'succeeded' && window.ATtoast) window.ATtoast('ЮKassa ещё готовит ссылку на оплату. Обновите страницу через несколько секунд.', false);
          setTimeout(function () { reload(id); }, st === 'succeeded' ? 0 : 2500);
        });
        return;
      }
      if ((t = e.target.closest('[data-order-accept]'))) {
        act(t, 'orders/' + t.getAttribute('data-order-accept') + '/accept-adjustment/', {}, function () { reload(t.getAttribute('data-order-accept')); });
        return;
      }
      if ((t = e.target.closest('[data-order-cash]'))) {
        act(t, 'orders/' + t.getAttribute('data-order-cash') + '/cash/', {}, function () { reload(t.getAttribute('data-order-cash')); });
        return;
      }
      if ((t = e.target.closest('[data-order-cancel]'))) {
        if (!confirm('Отменить заказ?')) return;
        act(t, 'orders/' + t.getAttribute('data-order-cancel') + '/cancel/', {}, function () { reload(t.getAttribute('data-order-cancel')); });
      }
    });
  }

  /* ---------- Запуск ---------- */
  window.AT = window.AT || {};
  window.AT.addToBasket = addToBasket;
  window.AT.api = request;

  // Запуск после того, как CMS подставит сохранённый контент (см. cms.js).
  (window.ATCMS ? window.ATCMS.ready : function (fn) { document.addEventListener('DOMContentLoaded', fn); })(function () {
    updateHeader();

    // Внешние фото товаров могут не открыться — показываем заглушку.
    document.addEventListener('error', function (e) {
      var img = e.target;
      if (img.tagName === 'IMG' && (img.hasAttribute('data-pimg') || img.hasAttribute('data-gallery-main'))) img.outerHTML = ICON_NOIMG;
    }, true);

    document.addEventListener('click', function (e) {
      if (!e.target.closest('[data-logout]')) return;
      // Отдельного logout-метода у backend нет — забываем токен на клиенте.
      session.clear();
      cart.clear();
      location.href = 'index.html';
    });

    var el;
    if ((el = document.querySelector('[data-api-sections]'))) initCatalogRoot(el);
    if ((el = document.querySelector('[data-api-listing]'))) initListing(el);
    if ((el = document.querySelector('[data-api-search]'))) initSearch(el);
    document.querySelectorAll('.cat-search input[type="search"]').forEach(initSuggest);
    if ((el = document.querySelector('[data-api-product]'))) initProduct(el);
    if ((el = document.querySelector('[data-api-basket]'))) initBasket(el);
    if ((el = document.querySelector('[data-api-login]'))) initLogin(el);
    if ((el = document.querySelector('[data-api-account]'))) initAccount(el);
  });
})();
