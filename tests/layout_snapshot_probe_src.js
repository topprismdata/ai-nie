// Domain-neutral LayoutSnapshot collector (PR-1c).
//
// Works in ANY browser context without Bun/Playwright/Orca globals:
//   - Playwright / Puppeteer / CDP: page.evaluate(LAYOUT_SNAPSHOT_PROBE_SRC)
//   - DevTools Console (SSO / CAPTCHA / intranet apps): paste the expression inside
//     LAYOUT_SNAPSHOT_PROBE_SRC, then run copy(JSON.stringify(result, null, 2))
//
// Privacy / Honesty contract:
//   - Never collects <input>/<textarea>/<select>.value, data-* attributes, full document.title,
//     or unredacted URLs/tokens/hosts.
//   - Cross-origin iframes are recorded as CROSS_ORIGIN_UNREACHABLE (never silently counted as 0).
//   - TIER_1B anchored metrics are populated ONLY when explicit `data-ainie-aoi` attributes or
//     `window.__AINIE_AOI_MAP__` selectors are present; otherwise `anchor_source: "NONE"` and all
//     metrics are `null` (never guessed).
//   - Output strictly matches shared/schemas/LayoutSnapshot.schema.json.

export const LAYOUT_SNAPSHOT_PROBE_SRC = `
(() => {
  const ZERO_WIDTH_RE = /[\\u200B-\\u200F\\u2060\\u00AD\\u034F\\u180E\\uFEFF]/g;
  const EMPTY_RE = /(?:(?:暂|当[ \\t\\u3000]*前)?[ \\t\\u3000]*无[ \\t\\u3000]*数[ \\t\\u3000]*据)(?![ \\t\\u3000]*(?:异常|错误|问题|丢失|延迟|差异|差额|偏差|波动|缺失|泄露|风险|故障|冲突|重复|权限))|\\b(?:no[ \\t\\u3000]+data|no[ \\t\\u3000]+results|empty[ \\t\\u3000]+state)\\b/gi;
  const SAFE_HOST_RE = /^(localhost|127\\.0\\.0\\.1|\\[::1\\])(:\\d+)?$/i;
  const SECRET_KEY_RE = /(token|auth|secret|passwd|password|pwd|pass|pin|otp|totp|mfa|bearer|credential|access_?key|private_?key|ticket|session|cookie|user|email|phone|mobile|account|api_?key|^key$|jwt|code|(?:^|[_-])sid\\d*(?:$|[_-])|jsessionid|openid|unionid|tenant|org|dealer|name|id_?card|ssn|csrf|nonce|^sig$|signature)/i;
  const SAFE_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{1,63}$/;
  const VALID_ROLES = {
    PRIMARY_KPI: true,
    FILTER_BAR: true,
    PRIMARY_VISUAL: true,
    COMPANION_VIEW: true,
    DETAIL_PANE: true,
    NAV_CHROME: true,
    NOISE_CHROME: true,
    OTHER: true,
  };

  const sanitizeId = function (raw, fallback) {
    const s = String(raw || "").replace(/[^A-Za-z0-9._-]/g, "-").slice(0, 64);
    return SAFE_ID_RE.test(s) ? s : fallback;
  };
  const safeDecode = function (s) {
    let cur = String(s || "");
    for (let i = 0; i < 2; i++) {
      const next = cur.replace(/(%[0-9A-Fa-f]{2})+/g, function (seq) {
        try { return decodeURIComponent(seq); } catch (e) { return seq; }
      });
      if (next === cur) break;
      cur = next;
    }
    return cur;
  };
  const redactPath = function (p) {
    return safeDecode(String(p || "")).replace(ZERO_WIDTH_RE, "")
      .replace(/eyJ[A-Za-z0-9_-]{6,}(?:\\.[A-Za-z0-9_-]{6,}){1,2}/g, "<jwt-redacted>")
      .replace(/(\\/(?:t|tenant|org|cust|customer|user|users|dealer|account)s?\\/)[^/?#;]+(?=\\/|;|$)/gi, "$1<id-redacted>")
      .replace(/\\/[^/?#\\s@;]+@[^/?#\\s;]+(?=\\/|;|(?:\\.[A-Za-z0-9]{1,8})*(?:\\/|;|$)|$)/g, "/<email-redacted>")
      .replace(/\\/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}(?=\\/|;|(?:\\.[A-Za-z0-9]{1,8})*(?:\\/|;|$)|$)/gi, "/<uuid-redacted>")
      .replace(/\\/(?:\\+?86)?1[3-9]\\d{9}(?=\\/|;|(?:\\.[A-Za-z0-9]{1,8})*(?:\\/|;|$)|$)/g, "/<phone-redacted>")
      .replace(/\\/\\d{6,}(?=\\/|;|(?:\\.[A-Za-z0-9]{1,8})*(?:\\/|;|$)|$)/g, "/<id-redacted>")
      .replace(/\\/[A-Za-z0-9_+=-]{48,}(?=\\/|;|(?:\\.[A-Za-z0-9]{1,8})*(?:\\/|;|$)|$)/g, "/<path-token-redacted>")
      .replace(/;[^/?#;=]+=[^/?;#]*/g, ";<matrix-redacted>");
  };
  const sanitizeUrl = function (raw) {
    const trimmed = String(raw || "").trim();
    if (!trimmed) return "/<unknown>";
    if (/^file:/i.test(trimmed)) return "local://<file-redacted>";
    if (/^(?:javascript|data|vbscript):/i.test(trimmed)) return "/<scheme-redacted>";
    let prefix = "";
    let body = trimmed;
    const blobMatch = trimmed.match(/^((?:blob|filesystem):)(.*)$/i);
    if (blobMatch) {
      prefix = blobMatch[1].toLowerCase();
      body = blobMatch[2];
      if (/^file:/i.test(body)) return prefix + "local://<file-redacted>";
      if (/^(?:javascript|data|vbscript):/i.test(body)) return "/<scheme-redacted>";
    }
    const noHash = body.split("#", 1)[0];
    const qIdx = noHash.indexOf("?");
    const base = (qIdx === -1 ? noHash : noHash.slice(0, qIdx))
      .replace(/^((?:https?|wss?|ftp):\\/\\/|\\/\\/)([^/?#]+)/i, function (_, sch, host) {
        return SAFE_HOST_RE.test(host) ? sch + host : sch + "<host-redacted>";
      });
    const clean = redactPath(base)
      .replace(/(?:token|secret|passwd|password|jwt|access_token)=[^/?#&;]*/gi, "<param-redacted>")
      .replace(/[\\s\\x00-\\x1f]/g, "%20");
    return (prefix + (clean || "/<unknown>")).slice(0, 200);
  };

  const parseColor = function (s) {
    const m = String(s || "").match(/[\\d.]+/g);
    return m && m.length >= 3 ? { r: +m[0], g: +m[1], b: +m[2], a: m[3] !== undefined ? +m[3] : 1 } : null;
  };
  const comp = function (f, b) {
    return { r: f.r * f.a + b.r * (1 - f.a), g: f.g * f.a + b.g * (1 - f.a), b: f.b * f.a + b.b * (1 - f.a), a: 1 };
  };
  const lum = function (c) {
    const v = [c.r, c.g, c.b].map(function (x) {
      x /= 255;
      return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  };
  const contrastRatio = function (f, b) {
    const a = lum(f), c = lum(b);
    return (Math.max(a, c) + 0.05) / (Math.min(a, c) + 0.05);
  };
  const bgOf = function (el, win, doc) {
    const stack = [];
    let p = el;
    while (p && p !== doc.documentElement) {
      const c = parseColor(win.getComputedStyle(p).backgroundColor);
      if (c && c.a > 0) stack.push(c);
      if (c && c.a === 1) break;
      p = p.parentElement;
    }
    let bg = { r: 255, g: 255, b: 255, a: 1 };
    for (let i = stack.length - 1; i >= 0; i--) bg = comp(stack[i], bg);
    return bg;
  };
  const scanCssRules = function (rules, st) {
    if (!rules) return;
    for (let i = 0; i < rules.length; i++) {
      const r = rules[i];
      if (!r) continue;
      if (r.selectorText && /:focus-visible/.test(r.selectorText)) st.hasFocusVisible = true;
      if (r.style && (r.style.outlineStyle === "none" || r.style.outline === "none")) st.outlineNone++;
      if (r.cssRules && r.cssRules.length) scanCssRules(r.cssRules, st);
    }
  };

  const inaccessible = [];
  let maxDepth = 0;
  let stickyH = 0;
  let stickyOverlap = 0;
  let contrastFail = 0;
  let nontextContrastFail = 0;
  let smallTargetCount = 0;
  let focusGaps = 0;
  let emptyHits = 0;
  let canvases = 0;
  let svgs = 0;
  let overflowX = false;

  const visited = typeof Set !== "undefined" ? new Set() : null;
  function walk(win, label, depth) {
    if (depth > 8) return;
    if (visited) {
      if (visited.has(win)) return;
      visited.add(win);
    }
    try {
      const doc = win.document;
      if (!doc || !doc.body) return;
      if (depth > maxDepth) maxDepth = depth;
      const vw = win.innerWidth || 0;
      const se = doc.scrollingElement || doc.documentElement;
      const sw = se ? se.scrollWidth : vw;
      if (sw > vw + 2) overflowX = true;
      canvases += doc.querySelectorAll("canvas").length;
      svgs += doc.querySelectorAll("svg").length;

      const text = (doc.body.innerText || "").replace(new RegExp(ZERO_WIDTH_RE.source + "+", "g"), function (m, idx, str) {
        const prev = str[idx - 1] || "", next = str[idx + m.length] || "";
        return (/[A-Za-z]/.test(prev) && /[A-Za-z]/.test(next)) ? " " : "";
      }).replace(/[ \\t]+/g, " ");
      emptyHits += (text.match(EMPTY_RE) || []).length;

      const fState = { hasFocusVisible: false, outlineNone: 0 };
      const sheets = doc.styleSheets || [];
      for (let i = 0; i < sheets.length; i++) {
        let rules;
        try { rules = sheets[i].cssRules; } catch (e) { continue; }
        scanCssRules(rules, fState);
      }
      if (!fState.hasFocusVisible && fState.outlineNone > 0) focusGaps++;

      const allEls = doc.querySelectorAll("body *");
      const stickies = [];
      for (let i = 0; i < allEls.length; i++) {
        const el = allEls[i];
        if (!el.getBoundingClientRect) continue;
        const rect = el.getBoundingClientRect();
        if (rect.width <= 0 || rect.height <= 0) continue;
        const cs = win.getComputedStyle(el);
        if (cs.position === "sticky") {
          if (rect.height > stickyH) stickyH = Math.round(rect.height);
          stickies.push(rect);
        }
        if ((!el.children || el.children.length === 0) && el.textContent && el.textContent.trim().length >= 2) {
          const bi = cs.backgroundImage;
          if (bi && bi !== "none") continue;
          const fg0 = parseColor(cs.color);
          if (!fg0) continue;
          const bg = bgOf(el, win, doc);
          const fg = fg0.a < 1 ? comp(fg0, bg) : fg0;
          const fs = parseFloat(cs.fontSize) || 14;
          const large = fs >= 24 || (fs >= 18.66 && (+cs.fontWeight || 400) >= 700);
          if (contrastRatio(fg, bg) < (large ? 3.0 : 4.5)) contrastFail++;
        }
        // WCAG 1.4.11 non-text graphic contrast (>=3:1) for progress/data bars
        var clsStr = (typeof el.className === "string") ? el.className : (el.getAttribute ? (el.getAttribute("class") || "") : "");
        if (cs.opacity !== "0" && el.getAttribute && (el.getAttribute("role") === "progressbar" || el.getAttribute("data-ainie-graphic") === "bar" || /\\b(?:bar-fill|div-bar|uni-bar)\\b/.test(clsStr))) {
          const fc0 = parseColor(cs.backgroundColor);
          if (fc0 && fc0.a > 0 && el.parentElement) {
            const pbg = bgOf(el.parentElement, win, doc);
            const fc = fc0.a < 1 ? comp(fc0, pbg) : fc0;
            if (contrastRatio(fc, pbg) < 3.0) nontextContrastFail++;
          }
        }
        // WCAG 2.5.8 target size floor (<24x24 CSS px) for visible interactive controls (skip inline prose links per SC 2.5.8 exception)
        const tag = el.tagName ? el.tagName.toUpperCase() : "";
        const roleAttr = el.getAttribute ? (el.getAttribute("role") || "") : "";
        const isInlineLink = tag === "A" && cs.display === "inline";
        const isInteractive = !isInlineLink && (tag === "BUTTON" || tag === "SELECT" || (tag === "A" && el.getAttribute && el.getAttribute("href")) || (tag === "INPUT" && (el.getAttribute("type") || "text").toLowerCase() !== "hidden") || roleAttr === "tab" || roleAttr === "button");
        if (isInteractive && cs.visibility !== "hidden" && cs.display !== "none" && cs.opacity !== "0" && !el.disabled) {
          if (rect.width < 24 || rect.height < 24) smallTargetCount++;
        }
      }
      if (stickies.length > 0 && win.document.querySelectorAll) {
        const headings = doc.querySelectorAll("h1, h2, h3, h4");
        for (let hi = 0; hi < headings.length; hi++) {
          const hr = headings[hi].getBoundingClientRect ? headings[hi].getBoundingClientRect() : null;
          if (!hr || hr.height <= 0) continue;
          for (let si = 0; si < stickies.length; si++) {
            const sr = stickies[si];
            if (hr.top < sr.bottom && hr.bottom > sr.top && hr.left < sr.right && hr.right > sr.left) {
              stickyOverlap++;
              break;
            }
          }
        }
      }

      const frames = doc.querySelectorAll("iframe");
      for (let i = 0; i < frames.length; i++) {
        if (frames[i].contentWindow) walk(frames[i].contentWindow, label + "/iframe[" + i + "]", depth + 1);
      }
    } catch (e) {
      inaccessible.push({ frame_label: label, status: "CROSS_ORIGIN_UNREACHABLE" });
    }
  }

  walk(window, "top", 0);

  const vw = window.innerWidth || 1280;
  const vh = window.innerHeight || 720;
  const se = document.scrollingElement || document.documentElement;
  const sw = se ? se.scrollWidth : vw;
  const sh = se ? se.scrollHeight : vh;
  const scrollY = window.scrollY || 0;

  // Explicit anchor collection only (no guessing!)
  const aois = [];
  const seenAoi = {};
  let anchorSource = "NONE";
  const addAoi = function (id, role, el, labelText) {
    if (!el || !el.getBoundingClientRect) return;
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) return;
    let aid = sanitizeId(id, "aoi-" + (aois.length + 1));
    if (seenAoi[aid]) {
      const base = aid.slice(0, 58);
      let n = 2;
      while (seenAoi[base + "-" + n]) n++;
      aid = base + "-" + n;
    }
    seenAoi[aid] = true;
    const normRole = VALID_ROLES[role] ? role : "OTHER";
    const pos = window.getComputedStyle ? window.getComputedStyle(el).position : "";
    const isFixed = pos === "fixed";
    const rawDocY = isFixed ? r.top : (r.top + scrollY);
    const inFold = rawDocY >= (isFixed ? 0 : scrollY) - 2 && (rawDocY + r.height) <= (isFixed ? vh : (scrollY + vh)) + 2;
    const scrollTarget = inFold ? 0 : (r.height > vh ? Math.max(0, Math.round(rawDocY)) : Math.max(0, Math.round(rawDocY + r.height - vh)));
    aois.push({
      aoi_id: aid,
      role: normRole,
      label: String(labelText || normRole).slice(0, 80),
      bbox: {
        x: Math.round(r.left * 10) / 10,
        y: Math.round(rawDocY * 10) / 10,
        w: Math.round(r.width * 10) / 10,
        h: Math.round(r.height * 10) / 10,
      },
      in_fold: inFold,
      scroll_y_to_view: scrollTarget,
    });
  };

  if (window.__AINIE_AOI_MAP__ && Array.isArray(window.__AINIE_AOI_MAP__)) {
    anchorSource = "AOI_MAP_JSON";
    for (let i = 0; i < window.__AINIE_AOI_MAP__.length; i++) {
      const cfg = window.__AINIE_AOI_MAP__[i];
      if (!cfg || !cfg.selector) continue;
      let el = null;
      try { el = document.querySelector(cfg.selector); } catch (e) { el = null; }
      if (el) addAoi(cfg.aoi_id || ("aoi-" + (i + 1)), cfg.role || "OTHER", el, cfg.label || cfg.role);
    }
  } else {
    const tagged = document.querySelectorAll("[data-ainie-aoi]");
    if (tagged && tagged.length > 0) {
      anchorSource = "DATA_ATTR";
      for (let i = 0; i < tagged.length; i++) {
        const el = tagged[i];
        const role = (el.getAttribute && el.getAttribute("data-ainie-aoi")) || "OTHER";
        const id = (el.getAttribute && el.getAttribute("data-ainie-aoi-id")) || ("aoi-" + role.toLowerCase() + "-" + (i + 1));
        const lbl = (el.getAttribute && el.getAttribute("data-ainie-aoi-label")) || role;
        addAoi(id, String(role).toUpperCase(), el, lbl);
      }
    }
  }

  let metrics = {
    primary_kpi_y_px: null,
    scroll_to_primary_px: null,
    cross_view_distance_px: null,
    distractor_nav_count: null,
    primary_views_in_fold: null,
  };
  if (anchorSource !== "NONE" && aois.length > 0) {
    const kpis = aois.filter(function (a) { return a.role === "PRIMARY_KPI"; });
    const primaries = aois.filter(function (a) { return a.role === "PRIMARY_VISUAL"; });
    const companions = aois.filter(function (a) { return a.role === "COMPANION_VIEW"; });
    const noise = aois.filter(function (a) { return a.role === "NOISE_CHROME"; });
    if (kpis.length > 0) {
      const topKpi = kpis.reduce(function (m, a) { return a.bbox.y < m.bbox.y ? a : m; }, kpis[0]);
      metrics.primary_kpi_y_px = Math.max(0, topKpi.bbox.y);
      metrics.scroll_to_primary_px = topKpi.scroll_y_to_view;
    }
    if (primaries.length > 0 && companions.length > 0) {
      const p = primaries[0].bbox, c = companions[0].bbox;
      const dx = Math.max(0, Math.max(p.x - (c.x + c.w), c.x - (p.x + p.w)));
      const dy = Math.max(0, Math.max(p.y - (c.y + c.h), c.y - (p.y + p.h)));
      metrics.cross_view_distance_px = Math.round(Math.hypot(dx, dy));
    }
    metrics.distractor_nav_count = noise.length;
    metrics.primary_views_in_fold = aois.filter(function (a) {
      return (a.role === "PRIMARY_KPI" || a.role === "PRIMARY_VISUAL" || a.role === "COMPANION_VIEW") && a.in_fold;
    }).length;
  }

  return {
    schema_version: "1.0.0",
    snapshot_id: sanitizeId("snap-" + vw + "x" + vh, "snap-default"),
    label: "Captured DOM Snapshot (" + vw + "x" + vh + ")",
    source_kind: /^https?:/i.test(String(window.location && window.location.href || "")) ? "LIVE_URL" : "LOCAL_HTML",
    captured_at_utc: new Date().toISOString().replace(/\\.\\d{3}Z$/, "Z"),
    sanitized_url: sanitizeUrl(window.location && window.location.href || ""),
    share_safe: true,
    redaction_notes: [
      "Collected via layout_snapshot_probe_src.js: omits input values, data-* payloads, document.title, and query secrets.",
    ],
    viewport: {
      w: vw,
      h: vh,
      inner_w: vw,
      inner_h: vh,
      scroll_w: sw,
      scroll_h: sh,
      device_pixel_ratio: window.devicePixelRatio || 1,
      scrollbar_px: Math.max(0, vw - (document.documentElement ? (document.documentElement.clientWidth || vw) : vw)),
    },
    inaccessible_frames: inaccessible,
    tier_1a_zero_contract: {
      overflow_x: overflowX,
      sticky_bar_height_px: stickyH,
      sticky_overlap_count: stickyOverlap,
      contrast_violations: contrastFail,
      nontext_contrast_violations: nontextContrastFail,
      small_target_count: smallTargetCount,
      focus_visible_gaps: focusGaps,
      false_empty_count: emptyHits,
      iframe_depth: maxDepth,
      canvas_count: canvases,
      svg_count: svgs,
    },
    tier_1b_anchored_dom: {
      anchor_source: anchorSource,
      metrics: metrics,
    },
    aois: aois,
    screenshot_ref: null,
    saliency_ref: null,
  };
})()
`;

// One-line helper note for manual DevTools Console capture on SSO/CAPTCHA apps:
export const DEVTOOLS_CAPTURE_GUIDE =
  "1) Open target page & log in manually. " +
  "2) Optional: define window.__AINIE_AOI_MAP__ = [{aoi_id, role, selector, label}]. " +
  "3) Run: const result = <paste body of LAYOUT_SNAPSHOT_PROBE_SRC>; copy(JSON.stringify(result, null, 2)).";
