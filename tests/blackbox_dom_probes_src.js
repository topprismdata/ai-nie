// Black-box DOM & runtime telemetry probes for live third-party enterprise web apps / BI dashboards.
//
// Why this exists alongside tests/attention_probes_src.js:
//   - attention_probes_src.js verifies AI-NIE-generated prototypes against SPEC_CONFIG.attention_contract
//     and checks SVG-based charts inside the top document.
//   - Real enterprise BI sites (e.g., GoGeo/Davinci, Superset, PowerBI embeds) often lack SPEC_CONFIG,
//     render charts on <canvas>, and nest multiple cross-framework same-origin <iframe>s.
//
// This module runs in zero-contract mode across all accessible same-origin frames and produces
// structured evidence for:
//   1. blackbox.contrast_floor          (alpha-composited WCAG 2.2 AA across every frame)
//   2. blackbox.focus_visible           (per-frame :focus-visible rule + outline:none count, incl. @media)
//   3. blackbox.loading_vs_empty        (Nielsen 1993: empty placeholders + TTFB latency + per-frame lazy risk)
//   4. blackbox.multi_frame_duplication (nested iframes, duplicate API/bundles, dirty query params)
//   5. blackbox.responsive_clipping     (horizontal overflow, unscrollable clipped forms, tall sticky bars)
//   6. blackbox.canvas_inventory        (canvas/ECharts/SVG chart inventory per frame; never SVG-blind)
//
// Pure browser JS expression — no Bun/Playwright/host coupling. Works with eval in Orca, Playwright,
// Puppeteer, CDP, or DevTools console. Sensitive query values (tokens, usernames, etc.) are redacted.

export const BLACKBOX_PROBES_SRC = `
(() => {
  const R = {
    mode: "BLACKBOX_DOM_AUDIT",
    contract_required: false,
    timestamp: new Date().toISOString(),
    frames: [],
    probes: [],
  };

  const pr = function (id, status, measured, detail) {
    R.probes.push({
      probe: id,
      status: status,
      measured: measured == null ? null : measured,
      detail: String(detail == null ? "" : detail).slice(0, 240),
    });
  };

  // BEGIN_SANITIZE_URL
  const ZERO_WIDTH_RE = /[\\u200B-\\u200F\\u2060\\u00AD\\u034F\\u180E\\uFEFF]/g;
  const SECRET_PARAM_RE = /(token|auth|secret|passwd|password|pwd|pass(?:word)?$|(?<![a-z])pass(?![a-z])|pin$|otp$|totp|mfa|bearer|credential|access_?key|private_?key|x-api-key|ticket|session|cookie|user|email|phone|mobile|account|api_?key|^key$|jwt|code|(?:^|[_-])sid\\d*(?:$|[_-])|jsessionid|openid|unionid|tenant|org|dealer|name|id_?card|ssn|csrf|nonce|^sig$|signature|x-amz-signature|x-oss-expires)/i;
  const NESTED_SECRET_RE = /["']?(token|auth|secret|passwd|password|pwd|pass|pin|otp|totp|mfa|bearer|credential|key|sig|signature|user|ticket|session|cookie|email|phone|mobile|account|api_?key|jwt|openid|unionid|tenant|id_?card|ssn|csrf)["']?\\s*[:=]/i;
  const JWT_RE = /eyJ[A-Za-z0-9_-]{6,}(?:\\.[A-Za-z0-9_-]{6,}){1,2}/g;
  const BEARER_RE = /\\bbearer\\s+[^\\s&#;]+/gi;
  const INLINE_EMAIL_RE = /[^/?#\\s@<>"']+@[^/?#\\s@<>"']+\\.[^/?#\\s@<>"']+/g;
  const PATH_TOKEN_RE = /\\/[A-Za-z0-9_+=-]{48,}(?=\\/|;|(?:\\.[A-Za-z0-9]{1,8})*(?:\\/|;|$)|$)/g;
  const PATH_UUID_RE = /\\/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}(?=\\/|;|(?:\\.[A-Za-z0-9]{1,8})*(?:\\/|;|$)|$)/gi;
  const PATH_EMAIL_RE = /\\/[^/?#\\s@;]+@[^/?#\\s;]+(?=\\/|;|(?:\\.[A-Za-z0-9]{1,8})*(?:\\/|;|$)|$)/g;
  const PATH_PHONE_RE = /\\/(?:\\+?86)?1[3-9]\\d{9}(?=\\/|;|(?:\\.[A-Za-z0-9]{1,8})*(?:\\/|;|$)|$)/g;
  const PATH_NUM_ID_RE = /\\/\\d{6,}(?=\\/|;|(?:\\.[A-Za-z0-9]{1,8})*(?:\\/|;|$)|$)/g;
  const PATH_TENANT_RE = /(\\/(?:t|tenant|org|cust|customer|user|users|dealer|account)s?\\/)[^/?#;]+(?=\\/|;|$)/gi;
  const URL_INLINE_RE = /(?:(?:https?|wss?|ftp):\\/\\/|(?<![A-Za-z0-9:])\\/\\/)[^\\s"'<>]+/gi;
  const SAFE_HOST_RE = /^(localhost|127\\.0\\.0\\.1|\\[::1\\])(:\\d+)?$/i;
  const shortHash = function (s) {
    let h = 2166136261;
    for (let i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return (h >>> 0).toString(16).padStart(8, "0");
  };
  const safeDecodeOnce = function (s) {
    return String(s || "").replace(/(%[0-9A-Fa-f]{2})+/g, function (seq) {
      try { return decodeURIComponent(seq); } catch (e) { return seq; }
    });
  };
  const safeDecode = function (s) {
    let cur = String(s || "");
    for (let i = 0; i < 2; i++) {
      const next = safeDecodeOnce(cur);
      if (next === cur) break;
      cur = next;
    }
    return cur;
  };
  const redactPath = function (p) {
    const dp = safeDecode(String(p || "")).replace(ZERO_WIDTH_RE, "");
    return dp
      .replace(JWT_RE, "<jwt-redacted>")
      .replace(PATH_TENANT_RE, "$1<id-redacted>")
      .replace(PATH_EMAIL_RE, "/<email-redacted>")
      .replace(PATH_UUID_RE, "/<uuid-redacted>")
      .replace(PATH_PHONE_RE, "/<phone-redacted>")
      .replace(PATH_NUM_ID_RE, "/<id-redacted>")
      .replace(PATH_TOKEN_RE, "/<path-token-redacted>")
      .replace(/;[^/?#;=]+=[^/?;#]*/g, ";<matrix-redacted>");
  };
  const maskHost = function (urlNoHash) {
    return String(urlNoHash || "").replace(/^((?:https?|wss?|ftp):\\/\\/|\\/\\/)([^/?#]+)/i, function (_, scheme, host) {
      return SAFE_HOST_RE.test(host) ? scheme + host : scheme + "<host-redacted>";
    });
  };
  const hasSecretValue = function (dv) {
    return (
      NESTED_SECRET_RE.test(dv) ||
      JWT_RE.test(dv) ||
      BEARER_RE.test(dv) ||
      /(?:^|[^0-9])(?:\\+?86)?1[3-9]\\d{9}(?:[^0-9]|$)/.test(dv) ||
      /\\d{11,}/.test(dv) ||
      /@/.test(dv)
    );
  };
  const redactPairs = function (qs) {
    const raw = String(qs || "");
    const decodedWhole = safeDecode(raw);
    const norm = (/%[0-9A-Fa-f]{2}/.test(raw) && /[&;=]/.test(decodedWhole) ? decodedWhole : raw)
      .replace(/%26/gi, "&")
      .replace(/%3B/gi, ";");
    return norm.split(/[;&]/).map(function (part) {
      if (!part) return part;
      const eq = part.indexOf("=");
      if (eq === -1) {
        const dp = safeDecode(part).replace(ZERO_WIDTH_RE, "");
        return (SECRET_PARAM_RE.test(dp) || hasSecretValue(dp)) ? "<redacted>" : part;
      }
      const kRaw = part.slice(0, eq);
      const vRaw = part.slice(eq + 1);
      const k = safeDecode(kRaw).replace(ZERO_WIDTH_RE, "");
      const dv = safeDecode(vRaw).replace(ZERO_WIDTH_RE, "");
      JWT_RE.lastIndex = 0;
      BEARER_RE.lastIndex = 0;
      if (SECRET_PARAM_RE.test(k)) return k + "=<redacted>";
      if (/%3F|%26|(?:https?|wss?|ftp):/i.test(vRaw) || /(?:https?|wss?|ftp):/i.test(dv)) return k + "=<url-redacted>";
      if (hasSecretValue(dv)) return k + "=<nested-redacted>";
      return kRaw + "=" + vRaw;
    }).join("&");
  };
  const redactHash = function (h) {
    if (!h) return "";
    return h.split("#").slice(1).map(function (rawSeg) {
      const seg = safeDecode(rawSeg).replace(ZERO_WIDTH_RE, "");
      const q = seg.indexOf("?");
      if (q !== -1) {
        return redactPath("/" + seg.slice(0, q)).slice(1) + "?" + redactPairs(seg.slice(q + 1));
      }
      if (/^[A-Za-z0-9_.-]+=/.test(seg)) {
        return redactPairs(seg);
      }
      if (seg.indexOf("=") !== -1 && seg.indexOf(";") === -1 && seg.indexOf("/") === -1) {
        return redactPairs(seg);
      }
      return redactPath("/" + seg).slice(1);
    }).map(function (s) { return "#" + s; }).join("");
  };
  const sanitizeUrl = function (raw) {
    const s = String(raw || "");
    const hashIdx = s.indexOf("#");
    const noHash = hashIdx === -1 ? s : s.slice(0, hashIdx);
    const tail = hashIdx === -1 ? "" : redactHash(s.slice(hashIdx));
    const qIdx = noHash.indexOf("?");
    const basePart = maskHost(redactPath(qIdx === -1 ? noHash : noHash.slice(0, qIdx)));
    if (qIdx === -1) return (basePart + tail).slice(0, 180);
    return (basePart + "?" + redactPairs(noHash.slice(qIdx + 1)) + tail).slice(0, 180);
  };
  const redactSampleText = function (raw) {
    const s = String(raw || "").trim();
    // Non-cryptographic fingerprint for grouping duplicate contrast violations only (never PII).
    return "<text len=" + s.length + " h=" + shortHash(s) + ">";
  };
  const redactError = function (err) {
    return String(err || "")
      .replace(URL_INLINE_RE, function (u) { return sanitizeUrl(u); })
      .replace(JWT_RE, "<jwt-redacted>")
      .replace(BEARER_RE, "Bearer <redacted>")
      .replace(INLINE_EMAIL_RE, "<email-redacted>")
      .replace(/(token|auth|secret|pass(?:wd|word)?|pwd|pin|otp|api_?key|key|sid\\d*|cookie|session)\\s*[:=]\\s*[^\\s,;&]+/gi, "$1=<redacted>")
      .replace(/\\b(?:[A-Za-z0-9-]+\\.)+(?:internal|local|corp|lan|intranet)\\b/gi, "<host-redacted>")
      .slice(0, 120);
  };
  // END_SANITIZE_URL

  const parse = function (s) {
    const m = String(s || "").match(/[\\d.]+/g);
    return m && m.length >= 3
      ? { r: +m[0], g: +m[1], b: +m[2], a: m[3] !== undefined ? +m[3] : 1 }
      : null;
  };
  const comp = function (f, b) {
    return {
      r: f.r * f.a + b.r * (1 - f.a),
      g: f.g * f.a + b.g * (1 - f.a),
      b: f.b * f.a + b.b * (1 - f.a),
      a: 1,
    };
  };
  const bgOf = function (el, win, doc) {
    const L = [];
    let p = el;
    while (p && p !== doc.documentElement) {
      const c = parse(win.getComputedStyle(p).backgroundColor);
      if (c && c.a > 0) L.push(c);
      if (c && c.a === 1) break;
      p = p.parentElement;
    }
    let b = { r: 255, g: 255, b: 255, a: 1 };
    for (let i = L.length - 1; i >= 0; i--) b = comp(L[i], b);
    return b;
  };
  const hasGradient = function (el, win, doc) {
    let p = el;
    while (p && p !== doc.documentElement) {
      const bi = win.getComputedStyle(p).backgroundImage;
      if (bi && bi !== "none") return true;
      p = p.parentElement;
    }
    return false;
  };
  const lum = function (c) {
    const v = [c.r, c.g, c.b].map(function (x) {
      x /= 255;
      return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  };
  const ratio = function (f, b) {
    const a = lum(f), c = lum(b);
    return (Math.max(a, c) + 0.05) / (Math.min(a, c) + 0.05);
  };

  const scanCssRules = function (rules, out) {
    if (!rules) return;
    for (let j = 0; j < rules.length; j++) {
      const rule = rules[j];
      if (!rule) continue;
      if (rule.selectorText && /:focus-visible/.test(rule.selectorText)) out.hasFocusVisible = true;
      if (rule.style && (rule.style.outlineStyle === "none" || rule.style.outline === "none")) out.outlineNoneCount++;
      if (rule.cssRules && rule.cssRules.length) scanCssRules(rule.cssRules, out);
    }
  };

  // Aligned with shared/ui/b2b_app_shell.js:43-44 zero-width strip + 当前无数据
  // Note: preserves line breaks so cross-line "本模块无数据\\n异常告警如下" is still detected.
  const EMPTY_RE = /(?:(?:暂|当[ \\t\\u3000]*前)?[ \\t\\u3000]*无[ \\t\\u3000]*数[ \\t\\u3000]*据)(?![ \\t\\u3000]*(?:异常|错误|问题|丢失|延迟|差异|差额|偏差|波动|缺失|泄露|风险|故障|冲突|重复|权限))|\\b(?:no[ \\t\\u3000]+data|no[ \\t\\u3000]+results|empty[ \\t\\u3000]+state)\\b/gi;
  const DIRTY_PARAM_RE = /[?&][^=&]+=(?:undefined|null|NaN)(?:&|#|$)/;
  const TILE_SKIP_RE = /(autonavi\\.com|wms\\?|tile\\?)/;
  const META_API_RE = /(auth\\/token|field_setting|tag\\/list|theme\\/setting|customize\\/table\\/detail|\\/detail\\/|configuration\\/)/i;
  const MAX_DEPTH = 8;

  const visited = typeof Set !== "undefined" ? new Set() : null;
  const allResources = [];
  let contrastChecked = 0, contrastFail = 0, contrastSkippedGradient = 0;
  const contrastSamples = [];
  const focusFailures = [];
  let totalEmptyHits = 0;
  let totalCanvases = 0, totalEcharts = 0, totalSvgs = 0, totalChartLikeSvgs = 0;
  const lazyRiskFrames = [];
  const clippingIssues = [];
  const dirtyParamUrls = [];
  const apiCounts = {};
  const bundleCounts = {};
  const oversizedAssets = [];

  function walk(win, label, depth) {
    if (depth > MAX_DEPTH) return;
    if (visited) {
      if (visited.has(win)) return;
      visited.add(win);
    }
    try {
      const doc = win.document;
      if (!doc || !doc.body) return;
      const vw = win.innerWidth || 0;
      const vh = win.innerHeight || 0;
      const scrollEl = doc.scrollingElement || doc.documentElement;
      const sw = scrollEl ? scrollEl.scrollWidth : vw;
      const sh = scrollEl ? scrollEl.scrollHeight : vh;
      const canvases = doc.querySelectorAll("canvas").length;
      const echartsCount = doc.querySelectorAll("[_echarts_instance_]").length;
      const svgs = doc.querySelectorAll("svg").length;
      const chartLikeSvgs = doc.querySelectorAll("svg rect[fill], svg circle[fill], svg path[d*='A']").length;
      totalCanvases += canvases;
      totalEcharts += echartsCount;
      totalSvgs += svgs;
      totalChartLikeSvgs += chartLikeSvgs;

      const bodyText = (doc.body.innerText || "").replace(ZERO_WIDTH_RE, function (ch, idx, str) {
        const prev = str[idx - 1] || "", next = str[idx + 1] || "";
        return (/[A-Za-z]/.test(prev) && /[A-Za-z]/.test(next)) ? " " : "";
      }).replace(/[ \\t]+/g, " ");
      const emptyHits = (bodyText.match(EMPTY_RE) || []).length;
      totalEmptyHits += emptyHits;

      // Contrast audit (alpha-composited; gradient-backed elements skipped and counted)
      let fChecked = 0, fFail = 0;
      doc.querySelectorAll("body *").forEach(function (el) {
        if (!el.getBoundingClientRect) return;
        const b = el.getBoundingClientRect();
        if (b.width <= 0 || b.height <= 0 || (el.children && el.children.length > 0)) return;
        const txt = (el.textContent || "").trim();
        if (txt.length < 2) return;
        if (hasGradient(el, win, doc)) { contrastSkippedGradient++; return; }
        const cs = win.getComputedStyle(el);
        const fg0 = parse(cs.color);
        if (!fg0) return;
        const selfBg = parse(cs.backgroundColor);
        const host = (el.parentElement && (!selfBg || selfBg.a === 0)) ? el.parentElement : el;
        const bg = bgOf(host, win, doc);
        const fg = fg0.a < 1 ? comp(fg0, bg) : fg0;
        const fs = parseFloat(cs.fontSize) || 14;
        const large = fs >= 24 || (fs >= 18.66 && (+cs.fontWeight || 400) >= 700);
        const r = ratio(fg, bg);
        fChecked++; contrastChecked++;
        if (r < (large ? 3.0 : 4.5)) {
          fFail++; contrastFail++;
          if (contrastSamples.length < 8) {
            contrastSamples.push({ frame: label, text: redactSampleText(txt), ratio: +r.toFixed(2), font_px: Math.round(fs) });
          }
        }
      });

      // Focus-visible audit (recursive across @media/@supports/@layer)
      const focusState = { hasFocusVisible: false, outlineNoneCount: 0 };
      const sheets = doc.styleSheets || [];
      for (let i = 0; i < sheets.length; i++) {
        let rules;
        try { rules = sheets[i].cssRules; } catch (e) { continue; }
        scanCssRules(rules, focusState);
      }
      if (!focusState.hasFocusVisible && focusState.outlineNoneCount > 0) {
        focusFailures.push({ frame: label, outline_none_rules: focusState.outlineNoneCount });
      }

      // Clipping / sticky header audit (check ALL forms + offscreen fixed canvases)
      const unscrollableH = sw <= vw + 2;
      if (sw > vw + 2) {
        clippingIssues.push({ frame: label, kind: "horizontal_overflow", scroll_w: sw, viewport_w: vw });
      }
      const forms = doc.querySelectorAll("form");
      for (let fi = 0; fi < forms.length; fi++) {
        const fr = forms[fi].getBoundingClientRect();
        if (fr.width > 0 && (fr.right > vw + 2 || fr.left < -2)) {
          clippingIssues.push({
            frame: label,
            kind: unscrollableH ? "form_clipped_unscrollable" : "form_outside_viewport",
            form_left: Math.round(fr.left),
            form_right: Math.round(fr.right),
            viewport_w: vw,
          });
        }
      }
      const allEls = doc.querySelectorAll("*");
      for (let ei = 0; ei < allEls.length; ei++) {
        const e = allEls[ei];
        if (!e.getBoundingClientRect) continue;
        const cs = win.getComputedStyle(e);
        if (cs.position !== "sticky" && cs.position !== "fixed") continue;
        const rect = e.getBoundingClientRect();
        if (cs.position === "sticky" && rect.height >= 64 && rect.top >= 0 && rect.top < vh && rect.height >= vh * 0.16) {
          clippingIssues.push({ frame: label, kind: "tall_sticky_bar", height: Math.round(rect.height), viewport_h: vh });
        } else if (cs.position === "fixed" && rect.height >= 100 && rect.top >= sh - 2) {
          clippingIssues.push({ frame: label, kind: "offscreen_fixed_element", tag: e.tagName || "?", top: Math.round(rect.top), scroll_h: sh });
        }
      }

      // Resource timings (APIs + large JS bundles) — sanitized URLs
      let frameDecBytes = 0, frameApiCount = 0, frameDataApiCount = 0;
      const entries = (win.performance && win.performance.getEntriesByType) ? (win.performance.getEntriesByType("resource") || []) : [];
      for (let k = 0; k < entries.length; k++) {
        const e = entries[k];
        if (!e.name || TILE_SKIP_RE.test(e.name)) continue;
        const dur = Math.round(e.duration || 0);
        const ttfb = Math.round(Math.max(0, (e.responseStart || 0) - (e.requestStart || 0)));
        const dec = e.decodedBodySize || 0;
        frameDecBytes += dec;
        if (DIRTY_PARAM_RE.test(e.name) && dirtyParamUrls.length < 20) {
          dirtyParamUrls.push({ frame: label, url: sanitizeUrl(e.name) });
        }
        if (e.initiatorType === "xmlhttprequest" || e.initiatorType === "fetch") {
          frameApiCount++;
          if (!META_API_RE.test(e.name)) frameDataApiCount++;
          const base = sanitizeUrl(e.name.split("?")[0]);
          apiCounts[base] = (apiCounts[base] || 0) + 1;
          allResources.push({ frame: label, url: sanitizeUrl(e.name), dur: dur, ttfb: ttfb, size: e.transferSize || 0 });
        } else if (dec >= 512000) {
          const cleanPath = e.name.split(/[?#]/, 1)[0];
          const fname = redactPath("/" + (cleanPath.split("/").pop() || "")).slice(1);
          bundleCounts[fname] = (bundleCounts[fname] || 0) + 1;
          oversizedAssets.push({ frame: label, file: fname, decoded_kb: Math.round(dec / 1024), dur: dur });
        }
      }

      // Per-frame lazy-load false-empty detection (avoids cross-frame API dilution)
      if (emptyHits >= 3 && canvases >= 4 && frameDataApiCount < canvases) {
        lazyRiskFrames.push({ frame: label, empty_hits: emptyHits, canvases: canvases, data_api_calls: frameDataApiCount });
      }

      const childFrames = doc.querySelectorAll("iframe");
      R.frames.push({
        label: label,
        depth: depth,
        url: sanitizeUrl(win.location && win.location.href || ""),
        viewport: { w: vw, h: vh },
        scroll: { w: sw, h: sh },
        dom_nodes: allEls.length,
        canvases: canvases,
        echarts_instances: echartsCount,
        svgs: svgs,
        empty_hits: emptyHits,
        contrast_checked: fChecked,
        contrast_fail: fFail,
        has_focus_visible: focusState.hasFocusVisible,
        outline_none_rules: focusState.outlineNoneCount,
        api_calls: frameApiCount,
        data_api_calls: frameDataApiCount,
        decoded_kb: Math.round(frameDecBytes / 1024),
        child_iframes: childFrames.length,
      });

      for (let i = 0; i < childFrames.length; i++) {
        const cw = childFrames[i].contentWindow;
        if (cw) walk(cw, label + "/iframe[" + i + "]", depth + 1);
      }
    } catch (err) {
      R.frames.push({ label: label, depth: depth, inaccessible: true, error: redactError(err) });
    }
  }

  walk(window, "top", 0);

  // 1. Contrast floor
  pr("blackbox.contrast_floor", contrastFail === 0 ? "PASS" : "FAIL",
    { checked: contrastChecked, skipped_gradient: contrastSkippedGradient, violations: contrastFail, samples: contrastSamples },
    contrastFail === 0 ? "all non-gradient frame text meets WCAG AA" : contrastFail + " contrast violations across frames");

  // 2. Focus visible
  pr("blackbox.focus_visible", focusFailures.length === 0 ? "PASS" : "FAIL",
    { failing_frames: focusFailures },
    focusFailures.length === 0 ? "no frame suppresses outline without :focus-visible" : focusFailures.length + " frame(s) suppress outline without :focus-visible");

  // 3. Loading vs empty & API latency (Nielsen 1993: 1s flow / 10s attention break)
  const slow1s = allResources.filter(function (r) { return r.dur >= 1000; });
  const slow3s = allResources.filter(function (r) { return r.dur >= 3000; });
  const slow10s = allResources.filter(function (r) { return r.dur >= 10000; });
  const backendBound = slow1s.filter(function (r) { return r.dur > 0 && r.ttfb / r.dur >= 0.85; });
  const maxDur = allResources.reduce(function (m, r) { return Math.max(m, r.dur); }, 0);
  const lazyRisk = lazyRiskFrames.length > 0;
  const loadStatus = slow10s.length > 0 ? "FAIL" : ((lazyRisk || slow1s.length > 0) ? "WARN" : "PASS");
  pr("blackbox.loading_vs_empty", loadStatus,
    {
      empty_placeholder_hits: totalEmptyHits,
      api_calls: allResources.length,
      slow_ge_1s: slow1s.length,
      slow_ge_3s: slow3s.length,
      slow_ge_10s: slow10s.length,
      backend_ttfb_bound: backendBound.length,
      max_dur_ms: maxDur,
      lazy_load_empty_risk: lazyRisk,
      lazy_risk_frames: lazyRiskFrames,
      slowest: allResources.slice().sort(function (a, b) { return b.dur - a.dur; }).slice(0, 5),
    },
    slow10s.length > 0
      ? slow10s.length + " API call(s) >= 10s (exceeds Nielsen 10s attention limit)"
      : (lazyRisk
        ? "empty placeholders coexist with fewer per-frame data API calls than canvases (possible lazy-load false empty state)"
        : (slow3s.length > 0 ? slow3s.length + " API call(s) >= 3s (TTFB-bound)" : (slow1s.length > 0 ? slow1s.length + " API call(s) >= 1s" : "loading latency within budget"))));

  // 4. Multi-frame duplication & dirty query params
  const dupApis = Object.entries(apiCounts).filter(function (kv) { return kv[1] >= 2; }).map(function (kv) { return { url: kv[0], count: kv[1] }; });
  const dupBundles = Object.entries(bundleCounts).filter(function (kv) { return kv[1] >= 2; }).map(function (kv) { return { file: kv[0], frame_loads: kv[1] }; });
  const maxDepth = R.frames.reduce(function (m, f) { return Math.max(m, f.depth || 0); }, 0);
  const dupBad = dupApis.length > 0 || dupBundles.length > 0 || dirtyParamUrls.length > 0 || maxDepth >= 2;
  pr("blackbox.multi_frame_duplication", dupBad ? "WARN" : "PASS",
    {
      frame_count: R.frames.length,
      max_iframe_depth: maxDepth,
      duplicate_apis: dupApis,
      duplicate_heavy_bundles: dupBundles,
      dirty_query_params: dirtyParamUrls,
      oversized_assets_ge_500kb: oversizedAssets.slice(0, 10),
    },
    dupBad ? "nested iframes, duplicate API/bundle loads, or dirty query params detected" : "no frame/API duplication detected");

  // 5. Responsive clipping
  pr("blackbox.responsive_clipping", clippingIssues.length === 0 ? "PASS" : "FAIL",
    { issues: clippingIssues },
    clippingIssues.length === 0 ? "no clipping or tall sticky overlap detected" : clippingIssues.length + " layout clipping issue(s) found");

  // 6. Canvas / ECharts / SVG inventory
  pr("blackbox.canvas_inventory", "INFO",
    {
      total_canvases: totalCanvases,
      total_echarts_instances: totalEcharts,
      total_svgs: totalSvgs,
      chart_like_svg_elements: totalChartLikeSvgs,
      frames: R.frames.length,
    },
    totalCanvases > 0 ? "canvas-based rendering detected; SVG-only probes would miss these charts" : "no canvas elements detected");

  const fails = R.probes.filter(function (p) { return p.status === "FAIL"; }).length;
  const warns = R.probes.filter(function (p) { return p.status === "WARN"; }).length;
  R.counts = { frames: R.frames.length, probes: R.probes.length, failed: fails, warnings: warns };
  R.verdict = fails > 0 ? "FAIL" : (warns > 0 ? "PASS_WITH_WARNINGS" : "PASS");
  return R;
})()
`;
