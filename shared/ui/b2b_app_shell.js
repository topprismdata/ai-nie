/* AI-NIE B2B AppShell Runtime (single source of truth, zero external deps)
 * Backwards-compatible: completely inert when SPEC_CONFIG.app_shell_contract
 * is missing or invalid. Never uses innerHTML with untrusted text.
 */
(function (root) {
  "use strict";

  var VALID_MODES = {
    FULL_COLLAPSIBLE: true,
    FULL_FIXED: true,
    EMBEDDED_IN_PORTAL: true,
    STANDALONE_WALL: true
  };
  var VALID_DENSITIES = {
    COMPACT: true,
    STANDARD: true,
    SPACIOUS: true
  };
  var DEFAULT_BUDGET = {
    sidebar_expanded_px: 208,
    sidebar_fixed_px: 200,
    sidebar_collapsed_px: 56,
    right_drawer_px: 332,
    min_canvas_px: 900
  };

  function hasOwn(obj, key) {
    return typeof key === "string" && Object.prototype.hasOwnProperty.call(obj, key);
  }

  function toFiniteNonNeg(val, fallback) {
    if (typeof val === "number" && Number.isFinite(val) && val >= 0) return val;
    return fallback;
  }

  function toFinitePos(val, fallback) {
    if (typeof val === "number" && Number.isFinite(val) && val > 0) return val;
    return fallback;
  }

  function sanitizeUnloadedCopy(raw, defaultMsg) {
    var msg = raw === undefined || raw === null || String(raw).trim() === "" ? defaultMsg : String(raw);
    var stripped = msg.replace(/[\u200B-\u200F\uFEFF]/g, "");
    if (/暂\s*无\s*数\s*据|当\s*前\s*无\s*数\s*据|无\s*数\s*据/.test(stripped)) {
      return stripped.replace(/暂\s*无\s*数\s*据|当\s*前\s*无\s*数\s*据|无\s*数\s*据/g, "待加载");
    }
    return msg;
  }

  var _state = {
    mounted: false,
    shell_mode: null,
    collapsed: false,
    density_mode: "STANDARD",
    host_sidebar_px: 0,
    persistent_right_drawer_px: 0,
    budget: Object.assign({}, DEFAULT_BUDGET),
    rootEl: null,
    toggleBtn: null
  };

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function effectiveSidebarPx() {
    var m = _state.shell_mode;
    if (m === "FULL_COLLAPSIBLE") {
      return _state.collapsed ? _state.budget.sidebar_collapsed_px : _state.budget.sidebar_expanded_px;
    }
    if (m === "FULL_FIXED") return _state.budget.sidebar_fixed_px;
    if (m === "EMBEDDED_IN_PORTAL") return _state.host_sidebar_px;
    return 0;
  }

  function checkWidthBudget(viewportWidth) {
    var vwRaw = viewportWidth === undefined ? (root && root.innerWidth) : viewportWidth;
    var minCanvas = toFinitePos(_state.budget.min_canvas_px, DEFAULT_BUDGET.min_canvas_px);
    var sb = effectiveSidebarPx();
    var dr = _state.persistent_right_drawer_px;
    if (typeof vwRaw !== "number" || !Number.isFinite(vwRaw) || vwRaw <= 0) {
      return {
        ok: false,
        viewport_width: null,
        effective_sidebar_px: sb,
        persistent_right_drawer_px: dr,
        canvas_px: null,
        min_canvas_px: minCanvas,
        invalid_viewport: true
      };
    }
    var canvas = vwRaw - sb - dr;
    return {
      ok: canvas >= minCanvas,
      viewport_width: vwRaw,
      effective_sidebar_px: sb,
      persistent_right_drawer_px: dr,
      canvas_px: canvas,
      min_canvas_px: minCanvas
    };
  }

  function syncToggleBtn() {
    var btn = _state.toggleBtn;
    if (!btn) return;
    btn.setAttribute("aria-expanded", _state.collapsed ? "false" : "true");
    btn.textContent = _state.collapsed ? "▸" : "◂ 收起";
    btn.setAttribute("aria-label", _state.collapsed ? "展开侧边菜单" : "收起侧边菜单");
    btn.setAttribute("title", _state.collapsed ? "展开侧边菜单" : "收起侧边菜单");
  }

  function emitResize() {
    var budget = checkWidthBudget(root.innerWidth);
    if (_state.rootEl) {
      _state.rootEl.setAttribute("data-budget-ok", budget.ok ? "true" : "false");
    }
    var detail = {
      shell_mode: _state.shell_mode,
      collapsed: _state.collapsed,
      budget: budget
    };
    if (typeof root.CustomEvent === "function" && typeof root.dispatchEvent === "function") {
      root.dispatchEvent(new root.CustomEvent("ainie:shell-resize", { detail: detail }));
    }
    return detail;
  }

  function setCollapsed(nextCollapsed) {
    if (_state.shell_mode !== "FULL_COLLAPSIBLE") return false;
    _state.collapsed = !!nextCollapsed;
    document.documentElement.setAttribute("data-shell-collapsed", _state.collapsed ? "true" : "false");
    syncToggleBtn();
    emitResize();
    return _state.collapsed;
  }

  function setDensity(mode) {
    var norm = hasOwn(VALID_DENSITIES, mode) ? mode : "STANDARD";
    _state.density_mode = norm;
    document.documentElement.setAttribute("data-density", norm);
    return norm;
  }

  function renderHonestState(container, stateKind, opts) {
    if (!container) return null;
    var o = opts || {};
    container.textContent = "";
    var wrap = el("div", "ainie-honest-state");
    var kind = String(stateKind || "UNKNOWN");
    wrap.setAttribute("data-honest-state", kind);

    if (kind === "SKELETON" || kind === "LAZY_UNLOADED") {
      wrap.classList.add(kind === "SKELETON" ? "ainie-honest-skeleton" : "ainie-honest-lazy");
      wrap.setAttribute("role", "status");
      wrap.setAttribute("aria-busy", "true");
      var defaultMsg = kind === "LAZY_UNLOADED" ? "模块待进入视口后加载" : "正在加载数据…";
      var msg = sanitizeUnloadedCopy(o.message, defaultMsg);
      wrap.appendChild(el("span", "ainie-honest-icon", "◷"));
      wrap.appendChild(el("span", "ainie-honest-text", msg));
    } else if (kind === "TRUE_EMPTY") {
      wrap.classList.add("ainie-honest-empty");
      wrap.setAttribute("role", "status");
      wrap.appendChild(el("span", "ainie-honest-icon", "∅"));
      wrap.appendChild(el("span", "ainie-honest-text", o.reason || o.message || "当前筛选条件下无匹配记录"));
    } else if (kind === "ERROR") {
      wrap.classList.add("ainie-honest-error");
      wrap.setAttribute("role", "alert");
      wrap.appendChild(el("span", "ainie-honest-icon", "✕"));
      wrap.appendChild(el("span", "ainie-honest-text", o.message || "数据加载失败"));
      if (typeof o.onRetry === "function") {
        var retry = el("button", "ainie-honest-retry", o.retryLabel || "重试");
        retry.setAttribute("type", "button");
        retry.addEventListener("click", function () { o.onRetry(); });
        wrap.appendChild(retry);
      }
    } else if (kind === "PERMISSION_BLOCKED") {
      wrap.classList.add("ainie-honest-perm");
      wrap.setAttribute("role", "alert");
      wrap.appendChild(el("span", "ainie-honest-icon", "🔒"));
      wrap.appendChild(el("span", "ainie-honest-text", o.message || "当前角色无权查看该模块"));
    } else if (kind === "STALE_DATA_BADGE") {
      wrap.classList.add("ainie-honest-stale");
      wrap.setAttribute("role", "status");
      wrap.appendChild(el("span", "ainie-honest-icon", "◷"));
      var asOf = o.asOf ? "（数据截至 " + String(o.asOf) + "）" : "";
      wrap.appendChild(el("span", "ainie-honest-text", (o.message || "数据非最新") + asOf));
    } else {
      wrap.classList.add("ainie-honest-empty");
      wrap.setAttribute("role", "status");
      wrap.appendChild(el("span", "ainie-honest-text", sanitizeUnloadedCopy(o.message, "状态未知：" + kind)));
    }

    container.appendChild(wrap);
    return wrap;
  }

  function firstGlyph(label) {
    var s = String(label || "").trim();
    if (!s) return "•";
    var chars = Array.from(s);
    return chars[0] || "•";
  }

  function mount(specConfig) {
    var cfg = specConfig || {};
    var sc = cfg.app_shell_contract;
    if (!sc || !hasOwn(VALID_MODES, sc.shell_mode)) {
      return { mounted: false, reason: "no_app_shell_contract" };
    }
    if (_state.mounted && _state.rootEl) {
      if (sc.density_mode !== undefined) setDensity(sc.density_mode);
      if (sc.host_sidebar_px !== undefined) _state.host_sidebar_px = toFiniteNonNeg(sc.host_sidebar_px, _state.host_sidebar_px);
      if (sc.persistent_right_drawer_px !== undefined) {
        _state.persistent_right_drawer_px = toFiniteNonNeg(sc.persistent_right_drawer_px, _state.persistent_right_drawer_px);
      }
      return { mounted: true, reused: true, density_mode: _state.density_mode, budget: checkWidthBudget(root.innerWidth) };
    }

    var ubShell = (cfg.ui_base && cfg.ui_base.tokens && cfg.ui_base.tokens.shell) || {};
    _state.budget = {
      sidebar_expanded_px: toFiniteNonNeg(ubShell.sidebar_expanded_px, DEFAULT_BUDGET.sidebar_expanded_px),
      sidebar_fixed_px: toFiniteNonNeg(ubShell.sidebar_fixed_px, DEFAULT_BUDGET.sidebar_fixed_px),
      sidebar_collapsed_px: toFiniteNonNeg(ubShell.sidebar_collapsed_px, DEFAULT_BUDGET.sidebar_collapsed_px),
      right_drawer_px: toFiniteNonNeg(ubShell.right_drawer_px, DEFAULT_BUDGET.right_drawer_px),
      min_canvas_px: toFinitePos(ubShell.min_canvas_px, DEFAULT_BUDGET.min_canvas_px)
    };
    _state.shell_mode = sc.shell_mode;
    _state.collapsed = sc.left_sidebar_default === "collapsed";
    _state.host_sidebar_px = toFiniteNonNeg(sc.host_sidebar_px, 0);
    _state.persistent_right_drawer_px = toFiniteNonNeg(sc.persistent_right_drawer_px, 0);
    _state.toggleBtn = null;
    setDensity(sc.density_mode);

    var autoCollapsed = false;
    if (sc.shell_mode === "FULL_COLLAPSIBLE" && !_state.collapsed && sc.auto_collapse !== false) {
      var expBudget = checkWidthBudget(root.innerWidth);
      if (!expBudget.ok && expBudget.viewport_width !== null) {
        var colCanvas = expBudget.viewport_width - _state.budget.sidebar_collapsed_px - _state.persistent_right_drawer_px;
        if (colCanvas >= _state.budget.min_canvas_px) {
          _state.collapsed = true;
          autoCollapsed = true;
        }
      }
    }

    var shellRoot = el("div", "ainie-shell-root");
    shellRoot.setAttribute("data-shell-mode", sc.shell_mode);
    shellRoot.setAttribute("id", "ainie-app-shell");

    var topbar = el("header", "ainie-shell-topbar");
    var brand = el("div", "ainie-shell-brand");
    brand.appendChild(el("span", "ainie-shell-title", sc.brand_title || cfg.title || "AI-NIE"));

    function cleanStringList(arr) {
      if (!Array.isArray(arr)) return [];
      var out = [];
      for (var n = 0; n < arr.length; n++) {
        if (typeof arr[n] === "string" && arr[n].trim() !== "") {
          out.push(arr[n]);
        }
      }
      return out;
    }
    var bcItems = cleanStringList(sc.breadcrumb);
    if (bcItems.length === 0) bcItems = cleanStringList(sc.active_nav_path);
    if (bcItems.length > 0) {
      var bcNav = el("nav", "ainie-shell-breadcrumb");
      bcNav.setAttribute("aria-label", "Breadcrumb");
      for (var i = 0; i < bcItems.length; i++) {
        if (i > 0) bcNav.appendChild(el("span", "ainie-shell-breadcrumb-sep", "/"));
        var isLast = i === bcItems.length - 1;
        var span = el("span", isLast ? "ainie-shell-breadcrumb-current" : "", bcItems[i]);
        if (isLast) span.setAttribute("aria-current", "page");
        bcNav.appendChild(span);
      }
      brand.appendChild(bcNav);
    }
    topbar.appendChild(brand);

    if (sc.tenant_name && String(sc.tenant_name).trim() !== "") {
      topbar.appendChild(el("span", "ainie-shell-tenant", sc.tenant_name));
    }
    shellRoot.appendChild(topbar);

    if (sc.shell_mode === "FULL_COLLAPSIBLE" || sc.shell_mode === "FULL_FIXED") {
      var aside = el("aside", "ainie-shell-sidebar");
      aside.setAttribute("aria-label", "主导航");
      var navList = el("ul", "ainie-shell-nav-list");
      var items = Array.isArray(sc.nav_items) ? sc.nav_items : [];
      for (var j = 0; j < items.length; j++) {
        var it = items[j];
        if (!it || typeof it !== "object") continue;
        var label = String(it.label || it.id || "").trim();
        if (!label) continue;
        var li = el("li", "");
        var btn = el("button", "ainie-shell-nav-item");
        btn.setAttribute("type", "button");
        btn.setAttribute("data-nav-id", String(it.id || j));
        btn.setAttribute("aria-label", label);
        btn.setAttribute("title", label);
        if (it.active) btn.setAttribute("aria-current", "page");
        var iconSpan = el("span", "ainie-shell-nav-icon", it.icon || firstGlyph(label));
        iconSpan.setAttribute("aria-hidden", "true");
        btn.appendChild(iconSpan);
        btn.appendChild(el("span", "ainie-shell-nav-label", label));
        if (it.badge !== undefined && it.badge !== null && String(it.badge) !== "") {
          btn.appendChild(el("span", "ainie-shell-nav-badge", it.badge));
        }
        li.appendChild(btn);
        navList.appendChild(li);
      }
      aside.appendChild(navList);

      if (sc.shell_mode === "FULL_COLLAPSIBLE") {
        var toggle = el("button", "ainie-shell-collapse-btn", "");
        toggle.setAttribute("type", "button");
        _state.toggleBtn = toggle;
        syncToggleBtn();
        toggle.addEventListener("click", function () {
          setCollapsed(!_state.collapsed);
        });
        aside.appendChild(toggle);
        document.documentElement.setAttribute("data-shell-collapsed", _state.collapsed ? "true" : "false");
      } else {
        document.documentElement.setAttribute("data-shell-collapsed", "false");
      }
      shellRoot.appendChild(aside);
    }

    var mainSlot = el("div", "ainie-shell-main");
    var rawCaveats = Array.isArray(sc.caveat_banners) ? sc.caveat_banners : [];
    var caveats = rawCaveats.filter(function (x) { return x !== null && x !== undefined && String(x).trim() !== ""; });
    for (var k = 0; k < caveats.length; k++) {
      var cb = el("div", "ainie-shell-caveat-banner");
      cb.setAttribute("role", "status");
      cb.appendChild(el("span", "", "⚠"));
      cb.appendChild(el("span", "", caveats[k]));
      mainSlot.appendChild(cb);
    }

    var existingMain = document.querySelector("main");
    if (existingMain) {
      mainSlot.appendChild(existingMain);
    }
    shellRoot.appendChild(mainSlot);
    document.body.appendChild(shellRoot);

    document.documentElement.setAttribute("data-shell-mounted", "true");
    _state.mounted = true;
    _state.rootEl = shellRoot;
    var detail = emitResize();
    return {
      mounted: true,
      shell_mode: sc.shell_mode,
      density_mode: _state.density_mode,
      auto_collapsed: autoCollapsed,
      budget: detail.budget
    };
  }

  root.AINIE_AppShell = {
    mount: mount,
    setDensity: setDensity,
    setCollapsed: setCollapsed,
    checkWidthBudget: checkWidthBudget,
    renderHonestState: renderHonestState,
    getState: function () { return Object.assign({}, _state, { rootEl: undefined, toggleBtn: undefined }); }
  };
})(typeof window !== "undefined" ? window : globalThis);
