/* AI-NIE B2B AppShell Runtime (single source of truth, zero external deps)
 * Backwards-compatible: completely inert when SPEC_CONFIG.app_shell_contract
 * is missing or lacks shell_mode. Never uses innerHTML with untrusted text.
 */
(function (root) {
  "use strict";

  var VALID_MODES = {
    FULL_COLLAPSIBLE: true,
    FULL_FIXED: true,
    EMBEDDED_PORTAL: true,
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

  var _state = {
    mounted: false,
    shell_mode: null,
    collapsed: false,
    density_mode: "STANDARD",
    host_sidebar_px: 0,
    persistent_right_drawer_px: 0,
    budget: Object.assign({}, DEFAULT_BUDGET),
    rootEl: null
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
    if (m === "EMBEDDED_PORTAL") return _state.host_sidebar_px || 0;
    return 0;
  }

  function checkWidthBudget(viewportWidth) {
    var vw = Number(viewportWidth || (root && root.innerWidth) || 1440);
    var sb = effectiveSidebarPx();
    var dr = _state.persistent_right_drawer_px || 0;
    var minCanvas = _state.budget.min_canvas_px || 900;
    var canvas = vw - sb - dr;
    return {
      ok: canvas >= minCanvas,
      viewport_width: vw,
      effective_sidebar_px: sb,
      persistent_right_drawer_px: dr,
      canvas_px: canvas,
      min_canvas_px: minCanvas
    };
  }

  function emitResize() {
    var detail = {
      shell_mode: _state.shell_mode,
      collapsed: _state.collapsed,
      budget: checkWidthBudget(root.innerWidth)
    };
    if (typeof root.CustomEvent === "function" && typeof root.dispatchEvent === "function") {
      root.dispatchEvent(new root.CustomEvent("ainie:shell-resize", { detail: detail }));
    }
    return detail;
  }

  function setCollapsed(nextCollapsed, toggleBtn) {
    if (_state.shell_mode !== "FULL_COLLAPSIBLE") return false;
    _state.collapsed = !!nextCollapsed;
    document.documentElement.setAttribute("data-shell-collapsed", _state.collapsed ? "true" : "false");
    if (toggleBtn) {
      toggleBtn.setAttribute("aria-expanded", _state.collapsed ? "false" : "true");
      toggleBtn.textContent = _state.collapsed ? "▸" : "◂ 收起";
      toggleBtn.setAttribute("aria-label", _state.collapsed ? "展开侧边菜单" : "收起侧边菜单");
    }
    emitResize();
    return _state.collapsed;
  }

  function setDensity(mode) {
    var norm = VALID_DENSITIES[mode] ? mode : "STANDARD";
    _state.density_mode = norm;
    document.documentElement.setAttribute("data-density", norm);
    return norm;
  }

  function renderHonestState(container, stateKind, opts) {
    if (!container) return null;
    var o = opts || {};
    container.textContent = "";
    var wrap = el("div", "ainie-honest-state");
    wrap.setAttribute("data-honest-state", String(stateKind || "UNKNOWN"));

    if (stateKind === "SKELETON" || stateKind === "LAZY_UNLOADED") {
      wrap.classList.add(stateKind === "SKELETON" ? "ainie-honest-skeleton" : "ainie-honest-lazy");
      wrap.setAttribute("role", "status");
      wrap.setAttribute("aria-busy", "true");
      var msg = o.message || (stateKind === "LAZY_UNLOADED" ? "模块待进入视口后加载" : "正在加载数据…");
      // Strictly never emit "暂无数据" for unloaded or skeleton states.
      msg = String(msg).replace(/暂无数据/g, "待加载");
      wrap.appendChild(el("span", "ainie-honest-icon", "◷"));
      wrap.appendChild(el("span", "ainie-honest-text", msg));
    } else if (stateKind === "TRUE_EMPTY") {
      wrap.classList.add("ainie-honest-empty");
      wrap.setAttribute("role", "status");
      wrap.appendChild(el("span", "ainie-honest-icon", "∅"));
      wrap.appendChild(el("span", "ainie-honest-text", o.reason || o.message || "当前筛选条件下无匹配记录"));
    } else if (stateKind === "ERROR") {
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
    } else if (stateKind === "PERMISSION_BLOCKED") {
      wrap.classList.add("ainie-honest-perm");
      wrap.setAttribute("role", "alert");
      wrap.appendChild(el("span", "ainie-honest-icon", "🔒"));
      wrap.appendChild(el("span", "ainie-honest-text", o.message || "当前角色无权查看该模块"));
    } else if (stateKind === "STALE_DATA_BADGE") {
      wrap.classList.add("ainie-honest-stale");
      wrap.setAttribute("role", "status");
      wrap.appendChild(el("span", "ainie-honest-icon", "◷"));
      var asOf = o.asOf ? "（数据截至 " + String(o.asOf) + "）" : "";
      wrap.appendChild(el("span", "ainie-honest-text", (o.message || "数据非最新") + asOf));
    } else {
      wrap.classList.add("ainie-honest-empty");
      wrap.appendChild(el("span", "ainie-honest-text", o.message || "状态未知"));
    }

    container.appendChild(wrap);
    return wrap;
  }

  function mount(specConfig) {
    var cfg = specConfig || {};
    var sc = cfg.app_shell_contract;
    if (!sc || !sc.shell_mode || !VALID_MODES[sc.shell_mode]) {
      return { mounted: false, reason: "no_app_shell_contract" };
    }
    if (_state.mounted && _state.rootEl) {
      return { mounted: true, reused: true, budget: checkWidthBudget(root.innerWidth) };
    }

    var ubShell = (cfg.ui_base && cfg.ui_base.tokens && cfg.ui_base.tokens.shell) || {};
    _state.budget = {
      sidebar_expanded_px: Number(ubShell.sidebar_expanded_px || DEFAULT_BUDGET.sidebar_expanded_px),
      sidebar_fixed_px: Number(ubShell.sidebar_fixed_px || DEFAULT_BUDGET.sidebar_fixed_px),
      sidebar_collapsed_px: Number(ubShell.sidebar_collapsed_px || DEFAULT_BUDGET.sidebar_collapsed_px),
      right_drawer_px: Number(ubShell.right_drawer_px || DEFAULT_BUDGET.right_drawer_px),
      min_canvas_px: Number(ubShell.min_canvas_px || DEFAULT_BUDGET.min_canvas_px)
    };
    _state.shell_mode = sc.shell_mode;
    _state.collapsed = sc.left_sidebar_default === "collapsed";
    _state.host_sidebar_px = Number(sc.host_sidebar_px || 0);
    _state.persistent_right_drawer_px = Number(sc.persistent_right_drawer_px || 0);
    setDensity(sc.density_mode || "STANDARD");

    var shellRoot = el("div", "ainie-shell-root");
    shellRoot.setAttribute("data-shell-mode", sc.shell_mode);
    shellRoot.setAttribute("id", "ainie-app-shell");

    var topbar = el("header", "ainie-shell-topbar");
    var brand = el("div", "ainie-shell-brand");
    brand.appendChild(el("span", "ainie-shell-title", sc.brand_title || cfg.title || "AI-NIE"));

    var bcItems = Array.isArray(sc.breadcrumb) ? sc.breadcrumb : [];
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

    if (sc.tenant_name) {
      topbar.appendChild(el("span", "ainie-shell-tenant", sc.tenant_name));
    }
    shellRoot.appendChild(topbar);

    if (sc.shell_mode === "FULL_COLLAPSIBLE" || sc.shell_mode === "FULL_FIXED") {
      var aside = el("aside", "ainie-shell-sidebar");
      aside.setAttribute("aria-label", "主导航");
      var navList = el("ul", "ainie-shell-nav-list");
      var items = Array.isArray(sc.nav_items) ? sc.nav_items : [];
      for (var j = 0; j < items.length; j++) {
        var it = items[j] || {};
        var li = el("li", "");
        var btn = el("button", "ainie-shell-nav-item");
        btn.setAttribute("type", "button");
        btn.setAttribute("data-nav-id", String(it.id || j));
        if (it.active) btn.setAttribute("aria-current", "page");
        btn.appendChild(el("span", "ainie-shell-nav-label", it.label || it.id || ""));
        if (it.badge !== undefined && it.badge !== null && String(it.badge) !== "") {
          btn.appendChild(el("span", "ainie-shell-nav-badge", it.badge));
        }
        li.appendChild(btn);
        navList.appendChild(li);
      }
      aside.appendChild(navList);

      if (sc.shell_mode === "FULL_COLLAPSIBLE") {
        var toggle = el("button", "ainie-shell-collapse-btn", _state.collapsed ? "▸" : "◂ 收起");
        toggle.setAttribute("type", "button");
        toggle.setAttribute("aria-expanded", _state.collapsed ? "false" : "true");
        toggle.setAttribute("aria-label", _state.collapsed ? "展开侧边菜单" : "收起侧边菜单");
        toggle.addEventListener("click", function () {
          setCollapsed(!_state.collapsed, toggle);
        });
        aside.appendChild(toggle);
        document.documentElement.setAttribute("data-shell-collapsed", _state.collapsed ? "true" : "false");
      } else {
        document.documentElement.setAttribute("data-shell-collapsed", "false");
      }
      shellRoot.appendChild(aside);
    }

    var mainSlot = el("div", "ainie-shell-main");
    if (Array.isArray(sc.caveat_banners) && sc.caveat_banners.length > 0) {
      for (var k = 0; k < sc.caveat_banners.length; k++) {
        var cb = el("div", "ainie-shell-caveat-banner");
        cb.setAttribute("role", "status");
        cb.appendChild(el("span", "", "⚠"));
        cb.appendChild(el("span", "", sc.caveat_banners[k]));
        mainSlot.appendChild(cb);
      }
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
    var budget = checkWidthBudget(root.innerWidth);
    emitResize();
    return { mounted: true, shell_mode: sc.shell_mode, density_mode: _state.density_mode, budget: budget };
  }

  root.AINIE_AppShell = {
    mount: mount,
    setDensity: setDensity,
    setCollapsed: setCollapsed,
    checkWidthBudget: checkWidthBudget,
    renderHonestState: renderHonestState,
    getState: function () { return Object.assign({}, _state, { rootEl: undefined }); }
  };
})(typeof window !== "undefined" ? window : globalThis);
