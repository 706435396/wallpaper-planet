/* ============================================================
   壁纸星球 · 多语言交互逻辑（原生 JS，零依赖，英文默认）
   ============================================================ */
(function () {
  "use strict";

  var DATA = window.WALLPAPER_DATA || [];
  var CATEGORIES = window.WALLPAPER_CATEGORIES || [];
  var I18N = window.WALLPAPER_I18N;
  var FAV_KEY = "wallpaper-planet-favorites";
  var THEME_KEY = "wallpaper-planet-theme";
  var LANG_KEY = "wallpaper-planet-lang";

  var $ = function (id) { return document.getElementById(id); };
  var grid = $("wallpaperGrid");
  var categoryBar = $("categoryBar");
  var searchInput = $("searchInput");
  var emptyState = $("emptyState");
  var lightbox = $("lightbox");

  var lang = "en";
  var state = {
    category: "all",
    query: "",
    favorites: loadFavorites(),
    visible: [],
    current: -1,
    heroIndex: 0
  };

  /* ---------------- 国际化基础 ---------------- */
  function t(key, vars) {
    var table = (I18N && I18N.ui[lang]) || {};
    var value = table[key] != null ? table[key] : ((I18N && I18N.ui.en[key]) || key);
    if (vars) {
      Object.keys(vars).forEach(function (k) {
        value = String(value).split("%" + k + "%").join(vars[k]);
      });
    }
    return value;
  }

  function detectLanguage() {
    /* 分享链接可用 ?lang=ja 直接指定语言 */
    try {
      var requested = new URLSearchParams(location.search).get("lang");
      if (requested && I18N.ui[requested]) return requested;
    } catch (e) { /* ignore */ }
    try {
      var saved = localStorage.getItem(LANG_KEY);
      if (saved && I18N.ui[saved]) return saved;
    } catch (e) { /* ignore */ }
    /* 首次访问按浏览器语言自动选择，未命中则回退英文 */
    try {
      var nav = (navigator.language || navigator.userLanguage || "en").toLowerCase();
      var code = nav.split("-")[0];
      if (I18N.ui[code]) return code;
    } catch (e) { /* ignore */ }
    return "en";
  }

  function categoryName(index, code) {
    var list = I18N.categories[code || lang] || I18N.categories.en;
    return list[index] || (CATEGORIES[index] && CATEGORIES[index].name) || "";
  }

  function categoryIndexOf(item) {
    for (var i = 0; i < CATEGORIES.length; i++) if (CATEGORIES[i].id === item.category) return i;
    return 0;
  }

  function localizedTitle(item) {
    var table = I18N.titles[lang];
    return (table && table[item.id]) || item.en;
  }

  function localizedTags(item) {
    if (lang === "zh") return item.tags || [];
    return (item.tags || []).map(function (tag) { return I18N.tagEn[tag] || tag; });
  }

  function englishTags(item) {
    return (item.tags || []).map(function (tag) { return I18N.tagEn[tag] || tag; });
  }

  function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, function (ch) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch];
    });
  }

  function loadFavorites() {
    try {
      var list = JSON.parse(localStorage.getItem(FAV_KEY) || "[]");
      return new Set(Array.isArray(list) ? list : []);
    } catch (e) {
      return new Set();
    }
  }

  function saveFavorites() {
    try { localStorage.setItem(FAV_KEY, JSON.stringify(Array.from(state.favorites))); } catch (e) { /* ignore */ }
  }

  /* ---------------- 主题 ---------------- */
  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    try { localStorage.setItem(THEME_KEY, theme); } catch (e) { /* ignore */ }
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", theme === "dark" ? "#070a17" : "#f6f7fc");
  }
  try { applyTheme(localStorage.getItem(THEME_KEY) || "dark"); } catch (e) { applyTheme("dark"); }
  $("themeToggle").addEventListener("click", function () {
    applyTheme(document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark");
  });

  /* ---------------- 语言切换 ---------------- */
  function buildLanguageSelect() {
    var select = $("langSelect");
    select.innerHTML = I18N.languages.map(function (item) {
      return '<option value="' + item.code + '">' + escapeHTML(item.label) + "</option>";
    }).join("");
    select.value = lang;
    select.addEventListener("change", function () { applyLanguage(select.value); });
  }

  function applyLanguage(code) {
    if (!I18N.ui[code]) code = "en";
    lang = code;
    document.documentElement.lang = code === "zh" ? "zh-CN" : code;
    try { localStorage.setItem(LANG_KEY, code); } catch (e) { /* ignore */ }

    document.title = t("siteTitle");
    var meta = $("metaDescription");
    if (meta) meta.setAttribute("content", t("metaDescription"));

    Array.prototype.forEach.call(document.querySelectorAll("[data-i18n]"), function (el) {
      el.textContent = t(el.getAttribute("data-i18n"));
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-i18n-html]"), function (el) {
      el.innerHTML = t(el.getAttribute("data-i18n-html"));
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-i18n-placeholder]"), function (el) {
      el.setAttribute("placeholder", t(el.getAttribute("data-i18n-placeholder")));
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-i18n-title]"), function (el) {
      el.setAttribute("title", t(el.getAttribute("data-i18n-title")));
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-i18n-aria]"), function (el) {
      el.setAttribute("aria-label", t(el.getAttribute("data-i18n-aria")));
    });

    var eyebrow = document.querySelector('[data-i18n="heroEyebrow"]');
    if (eyebrow) eyebrow.textContent = t("heroEyebrow", { n: DATA.length });
    $("langSelect").value = code;

    renderChips();
    renderGrid();
    updateHeroText();
    if (!lightbox.hidden) updateLightbox();
  }

  /* ---------------- 分类筛选条 ---------------- */
  function renderChips() {
    var counts = {};
    DATA.forEach(function (item) { counts[item.category] = (counts[item.category] || 0) + 1; });
    var html = '<button class="chip" type="button" data-category="all">' + escapeHTML(t("all")) +
      ' <span class="chip-count">' + DATA.length + "</span></button>";
    CATEGORIES.forEach(function (cat, index) {
      html += '<button class="chip" type="button" data-category="' + cat.id + '">' +
        '<span class="chip-dot" style="--chip-color:' + cat.color + '"></span>' + escapeHTML(categoryName(index)) +
        ' <span class="chip-count">' + (counts[cat.id] || 0) + "</span></button>";
    });
    html += '<button class="chip" type="button" data-category="fav">' +
      '<span class="chip-dot" style="--chip-color:#ff90b6"></span>' + escapeHTML(t("favorites")) +
      ' <span class="chip-count" id="favCount">' + state.favorites.size + "</span></button>";
    categoryBar.innerHTML = html;
    Array.prototype.forEach.call(categoryBar.querySelectorAll(".chip"), function (chip) {
      chip.classList.toggle("is-active", chip.dataset.category === state.category);
    });
  }

  function updateFavCount() {
    var el = $("favCount");
    if (el) el.textContent = state.favorites.size;
  }

  categoryBar.addEventListener("click", function (e) {
    var chip = e.target.closest(".chip");
    if (!chip) return;
    state.category = chip.dataset.category;
    Array.prototype.forEach.call(categoryBar.querySelectorAll(".chip"), function (c) {
      c.classList.toggle("is-active", c === chip);
    });
    renderGrid();
  });

  /* ---------------- 搜索 ---------------- */
  var searchTimer = null;
  searchInput.addEventListener("input", function () {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(function () {
      state.query = searchInput.value.trim().toLowerCase();
      renderGrid();
    }, 120);
  });

  /* ---------------- 壁纸网格 ---------------- */
  var HEART_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5S3.5 15 3.5 9.2A4.7 4.7 0 0112 6.4a4.7 4.7 0 018.5 2.8C20.5 15 12 20.5 12 20.5z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>';
  var DOWNLOAD_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12m-5-5l5 5 5-5M4 20h16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';

  function getVisible() {
    var q = state.query;
    return DATA.filter(function (item) {
      if (state.category === "fav" && !state.favorites.has(item.id)) return false;
      if (state.category !== "all" && state.category !== "fav" && item.category !== state.category) return false;
      if (!q) return true;
      var idx = categoryIndexOf(item);
      var haystack = [
        item.en,
        item.title,
        localizedTitle(item),
        categoryName(idx),
        categoryName(idx, "en"),
        (item.tags || []).join(" "),
        englishTags(item).join(" ")
      ].join(" ").toLowerCase();
      return haystack.indexOf(q) !== -1;
    });
  }

  function renderGrid() {
    state.visible = getVisible();
    $("resultCount").textContent = state.visible.length;
    emptyState.hidden = state.visible.length > 0;

    grid.innerHTML = state.visible.map(function (item, index) {
      var isFav = state.favorites.has(item.id);
      return '<article class="card" data-id="' + escapeHTML(item.id) + '" tabindex="0" role="button" aria-label="' + escapeHTML(t("previewLabel") + ": " + localizedTitle(item)) + '" style="animation-delay:' + Math.min(index * 28, 420) + 'ms">' +
        '<img src="' + escapeHTML(item.thumb) + '" alt="' + escapeHTML(localizedTitle(item)) + '" loading="lazy">' +
        '<span class="card-overlay"></span>' +
        '<span class="card-tag">' + escapeHTML(categoryName(categoryIndexOf(item))) + "</span>" +
        '<div class="card-actions">' +
        '<button class="card-icon" type="button" data-download="' + escapeHTML(item.id) + '" title="' + escapeHTML(t("cardDownload")) + '" aria-label="' + escapeHTML(t("cardDownload")) + '">' + DOWNLOAD_ICON + "</button>" +
        '<button class="card-icon fav-btn' + (isFav ? " is-active" : "") + '" type="button" data-fav="' + escapeHTML(item.id) + '" title="' + escapeHTML(t("cardFavorite")) + '" aria-label="' + escapeHTML(t("cardFavorite")) + '">' + HEART_ICON + "</button>" +
        "</div>" +
        '<div class="card-info"><div class="card-info-text"><strong>' + escapeHTML(localizedTitle(item)) + "</strong><span>" +
        escapeHTML(item.en) + " · 1920 × 1080</span></div></div>" +
        "</article>";
    }).join("");
  }

  grid.addEventListener("click", function (e) {
    var favBtn = e.target.closest("[data-fav]");
    if (favBtn) { e.stopPropagation(); toggleFavorite(favBtn.dataset.fav); return; }
    var dlBtn = e.target.closest("[data-download]");
    if (dlBtn) { e.stopPropagation(); download(dlBtn.dataset.download); return; }
    var card = e.target.closest(".card");
    if (card) openLightbox(card.dataset.id);
  });

  grid.addEventListener("keydown", function (e) {
    if (e.key !== "Enter" && e.key !== " ") return;
    var card = e.target.closest(".card");
    if (card && e.target === card) { e.preventDefault(); openLightbox(card.dataset.id); }
  });

  function toggleFavorite(id) {
    if (state.favorites.has(id)) state.favorites.delete(id);
    else state.favorites.add(id);
    saveFavorites();
    updateFavCount();

    Array.prototype.forEach.call(grid.querySelectorAll("[data-fav]"), function (btn) {
      if (btn.dataset.fav === id) btn.classList.toggle("is-active", state.favorites.has(id));
    });
    if (!lightbox.hidden && state.current === id) updateLightboxFavorite();
    if (state.category === "fav") renderGrid();
  }

  function download(id) {
    var item = DATA.find(function (x) { return x.id === id; });
    if (!item) return;
    var a = document.createElement("a");
    a.href = item.full;
    a.download = item.en + "-1920x1080.jpg";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    showToast(t("toastDownload") + localizedTitle(item));
  }

  /* ---------------- 灯箱 ---------------- */
  function openLightbox(id) {
    if (state.visible.findIndex(function (x) { return x.id === id; }) === -1) return;
    state.current = id;
    updateLightbox();
    lightbox.hidden = false;
    document.body.classList.add("is-locked");
  }

  function closeLightbox() {
    lightbox.hidden = true;
    state.current = -1;
    document.body.classList.remove("is-locked");
  }

  function stepLightbox(delta) {
    if (!state.visible.length) return;
    var index = state.visible.findIndex(function (x) { return x.id === state.current; });
    var next = (index + delta + state.visible.length) % state.visible.length;
    state.current = state.visible[next].id;
    updateLightbox();
  }

  function updateLightbox() {
    var item = DATA.find(function (x) { return x.id === state.current; });
    if (!item) return;
    var img = $("lightboxImage");
    img.src = item.full;
    img.alt = localizedTitle(item);
    $("lightboxTitle").textContent = localizedTitle(item);
    $("lightboxEn").textContent = item.en;
    $("lightboxCategory").textContent = categoryName(categoryIndexOf(item)) + " · " + t("detailSuffix");
    $("lightboxTags").innerHTML = localizedTags(item).map(function (tag) {
      return "<span>#" + escapeHTML(tag) + "</span>";
    }).join("");
    $("lightboxSize").textContent = t("localOriginal");
    var dl = $("downloadBtn");
    dl.href = item.full;
    dl.setAttribute("download", item.en + "-1920x1080.jpg");
    updateLightboxFavorite();
  }

  function updateLightboxFavorite() {
    var btn = $("favoriteBtn");
    btn.textContent = state.favorites.has(state.current) ? t("unfavorite") : t("favorite");
    btn.style.borderColor = state.favorites.has(state.current) ? "var(--border-strong)" : "";
  }

  lightbox.addEventListener("click", function (e) {
    if (e.target.closest("[data-close]")) closeLightbox();
  });
  $("prevBtn").addEventListener("click", function () { stepLightbox(-1); });
  $("nextBtn").addEventListener("click", function () { stepLightbox(1); });
  $("downloadBtn").addEventListener("click", function (e) { e.preventDefault(); download(state.current); });
  $("favoriteBtn").addEventListener("click", function () { toggleFavorite(state.current); });
  $("copyBtn").addEventListener("click", copyLink);

  function copyLink() {
    var item = DATA.find(function (x) { return x.id === state.current; });
    if (!item) return;
    var url = new URL(item.full, location.href).href;
    var done = function () { showToast(t("toastCopy")); };
    var fallback = function () {
      var ta = document.createElement("textarea");
      ta.value = url;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand("copy"); done(); } catch (e) { showToast(t("toastCopyFail")); }
      document.body.removeChild(ta);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(done).catch(fallback);
    } else fallback();
  }

  /* ---------------- 提示条 ---------------- */
  function showToast(message) {
    var toast = $("toast");
    if (!toast) {
      toast = document.createElement("div");
      toast.id = "toast";
      document.body.appendChild(toast);
    }
    toast.textContent = message;
    toast.classList.add("is-visible");
    clearTimeout(showToast.timer);
    showToast.timer = setTimeout(function () { toast.classList.remove("is-visible"); }, 2000);
  }

  /* ---------------- 随机 / 重置 / 键盘 ---------------- */
  $("randomBtn").addEventListener("click", function () {
    var pool = state.visible.length ? state.visible : DATA;
    if (pool.length) openLightbox(pool[Math.floor(Math.random() * pool.length)].id);
  });

  $("resetBtn").addEventListener("click", function () {
    state.category = "all";
    state.query = "";
    searchInput.value = "";
    renderChips();
    renderGrid();
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "/" && document.activeElement !== searchInput && lightbox.hidden) {
      e.preventDefault();
      searchInput.focus();
      return;
    }
    if (e.key === "Escape") {
      if (!lightbox.hidden) { closeLightbox(); return; }
      if (searchInput.value) {
        searchInput.value = "";
        state.query = "";
        renderGrid();
        searchInput.blur();
      }
      return;
    }
    if (!lightbox.hidden) {
      if (e.key === "ArrowLeft") { e.preventDefault(); stepLightbox(-1); }
      if (e.key === "ArrowRight") { e.preventDefault(); stepLightbox(1); }
    }
  });

  /* ---------------- Hero 轮播 ---------------- */
  var heroPicks = DATA.slice(0, 6);

  function updateHeroText() {
    var item = heroPicks[state.heroIndex];
    if (!item) return;
    $("heroTitle").textContent = localizedTitle(item);
    $("heroSub").textContent = categoryName(categoryIndexOf(item)) + " · 1920 × 1080";
    $("heroImage").alt = localizedTitle(item);
  }

  if (heroPicks.length > 1) {
    setInterval(function () {
      state.heroIndex = (state.heroIndex + 1) % heroPicks.length;
      var item = heroPicks[state.heroIndex];
      var img = $("heroImage");
      img.style.opacity = "0";
      setTimeout(function () {
        img.src = item.full;
        updateHeroText();
        img.style.opacity = "1";
      }, 260);
    }, 6500);
  }

  /* ---------------- 初始化 ---------------- */
  lang = detectLanguage();
  buildLanguageSelect();
  $("statCount").textContent = DATA.length;
  applyLanguage(lang);
})();
