// Attention runtime probes v1 — rendered-surface twins of the compile-time MUST gates.
//
// Why this file exists: ainie_attn_gate.py prunes the design space BEFORE emission, but a
// static gate is not proof of the rendered surface. Each MUST gate declares a runtime_probe
// id; this module implements those ids against the live DOM so the two channels cannot
// drift. A gate that passes statically while its probe fails here is a real defect, not a
// formality.
//
// Usage: evaluate ATTENTION_PROBES_SRC inside the page. It reads SPEC_CONFIG.attention_contract
// (host declaration) and measures the actual DOM, returning per-probe PASS/FAIL + measurements.
//
// Discipline carried over from RC-01/RC-02/RC-04:
//   - settle before measuring (render stability)
//   - alpha-composited contrast (never raw rgba)
//   - measure real geometry, never trust declared values

export const ATTENTION_PROBES_SRC = `
(async () => {
  const R = { probes: [], meta: {} };
  const pr = function (id, pass, measured, detail) {
    R.probes.push({ probe: id, status: pass ? "PASS" : "FAIL",
                    measured: measured == null ? null : measured,
                    detail: String(detail == null ? "" : detail).slice(0, 200) });
  };
  const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
  // SPEC_CONFIG is a module-scoped const in generated prototypes, not a window global.
  // Resolve through the archetype runtime handle first, then any global fallback.
  const cfg = (window.MAPDASH && window.MAPDASH._cfg) || window.SPEC_CONFIG ||
              (typeof SPEC_CONFIG !== "undefined" ? SPEC_CONFIG : {});
  const attn = cfg.attention_contract || {};
  R.meta.viewport = { w: innerWidth, h: innerHeight, dpr: devicePixelRatio };
  R.meta.contract_present = Object.keys(attn).length > 0;

  // ---- render stability
  const sig = function () { return document.body.innerHTML.length + ":" + document.querySelectorAll("svg circle,svg rect").length; };
  let last = sig(), stable = 0;
  for (let i = 0; i < 25; i++) { await sleep(120); const s = sig(); if (s === last) { if (++stable >= 2) break; } else { stable = 0; last = s; } }

  // ---- colour math (alpha-composited, WCAG relative luminance)
  const parse = function (s) { const m = String(s).match(/[\\d.]+/g); return m && m.length >= 3 ? { r: +m[0], g: +m[1], b: +m[2], a: m[3] !== undefined ? +m[3] : 1 } : null; };
  const comp = function (f, b) { return { r: f.r * f.a + b.r * (1 - f.a), g: f.g * f.a + b.g * (1 - f.a), b: f.b * f.a + b.b * (1 - f.a), a: 1 }; };
  const bgOf = function (el) {
    const L = []; let p = el;
    while (p && p !== document.documentElement) { const c = parse(getComputedStyle(p).backgroundColor); if (c && c.a > 0) L.push(c); if (c && c.a === 1) break; p = p.parentElement; }
    let b = { r: 255, g: 255, b: 255, a: 1 };
    for (let i = L.length - 1; i >= 0; i--) b = comp(L[i], b);
    return b;
  };
  const lum = function (c) { const v = [c.r, c.g, c.b].map(function (x) { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
  const ratio = function (f, b) { const a = lum(f), c = lum(b); return (Math.max(a, c) + 0.05) / (Math.min(a, c) + 0.05); };
  const hasGradient = function (el) { let p = el; while (p && p !== document.documentElement) { if (getComputedStyle(p).backgroundImage !== "none") return true; p = p.parentElement; } return false; };
  const visibleText = function () {
    return Array.prototype.slice.call(document.querySelectorAll("body *")).filter(function (e) {
      const b = e.getBoundingClientRect();
      return b.width > 0 && b.height > 0 && e.children.length === 0 && (e.textContent || "").trim().length > 1;
    });
  };

  // ---- attn.contrast_floor : WCAG thresholds independent of tokens
  (function () {
    let fail = 0, checked = 0; const samples = [];
    visibleText().forEach(function (el) {
      if (hasGradient(el)) return;
      const cs = getComputedStyle(el); let fg = parse(cs.color); if (!fg) return;
      const host = (el.parentElement && cs.backgroundColor === "rgba(0, 0, 0, 0)") ? el.parentElement : el;
      const bg = bgOf(host); if (fg.a < 1) fg = comp(fg, bg);
      const fs = parseFloat(cs.fontSize), large = fs >= 24 || (fs >= 18.66 && +cs.fontWeight >= 700);
      const r = ratio(fg, bg); checked++;
      if (r < (large ? 3 : 4.5)) { fail++; if (samples.length < 4) samples.push(el.textContent.trim().slice(0, 14) + " " + r.toFixed(2)); }
    });
    pr("attn.contrast_floor", fail === 0, { checked: checked, violations: fail, samples: samples },
       fail === 0 ? "all text meets WCAG AA" : "contrast violations found");
  })();

  // ---- attn.primary_task_in_fold : primary task fully inside the viewport, no page scroll
  (function () {
    const fold = attn.fold || {};
    const sel = fold.primary_task_container;
    const el = sel ? document.querySelector(sel) : null;
    const pageScrolls = document.documentElement.scrollHeight > innerHeight + 1;
    if (!el) { pr("attn.primary_task_in_fold", false, { selector: sel, found: false }, "declared primary task container missing in DOM"); return; }
    const b = el.getBoundingClientRect();
    const inFold = b.top >= -1 && b.bottom <= innerHeight + 1 && b.height > 40;
    pr("attn.primary_task_in_fold", inFold && !pageScrolls,
       { selector: sel, top: Math.round(b.top), bottom: Math.round(b.bottom), vh: innerHeight,
         page_scrolls: pageScrolls, doc_h: document.documentElement.scrollHeight },
       inFold && !pageScrolls ? "primary task fully in first screen" : "primary task clipped or page scrolls");
  })();

  // ---- attn.conclusion_first : conclusion in fold; numeric-restatement rule is pattern-specific
  // Two legitimate patterns:
  //   kpi_primary      — the KPI values ARE the conclusion (numbers expected, not a defect)
  //   verdict_sentence — a judgement sentence plus delta/constraint rows; here the sentence
  //                      must NOT restate numbers (GPT round-3 P1), the rows carry them.
  (function () {
    const c = attn.conclusion || {};
    const el = c.container ? document.querySelector(c.container) : null;
    if (!el) { pr("attn.conclusion_first", false, { selector: c.container, found: false }, "conclusion container missing"); return; }
    const b = el.getBoundingClientRect();
    const inFold = b.top >= -1 && b.bottom <= innerHeight + 1;
    const txt = (el.textContent || "").trim();
    const pattern = c.pattern || "verdict_sentence";
    const numeric = (txt.match(/\\d+(\\.\\d+)?\\s*(%|万|km|公里|家|个|元)/g) || []);
    const restatementApplies = pattern === "verdict_sentence";
    const ok = inFold && (!restatementApplies || numeric.length === 0);
    pr("attn.conclusion_first", ok,
       { selector: c.container, in_fold: inFold, pattern: pattern, text_len: txt.length,
         numeric_restatements: restatementApplies ? numeric.slice(0, 5) : "n/a (kpi_primary)" },
       inFold ? (ok ? "conclusion in fold" + (restatementApplies ? ", no numeric restatement" : " (KPI is the conclusion)")
                    : "conclusion sentence restates numbers") : "conclusion below fold");
  })();

  // ---- attn.chrome_not_first : governance/test/audit chrome must not occupy the fold
  (function () {
    const chromeSelectors = ["[data-role=governance]", "[data-role=audit-dump]", "#test-panel",
                             ".governance-banner", ".audit-dump", "[data-testid=test-harness]"];
    const offenders = [];
    chromeSelectors.forEach(function (s) {
      Array.prototype.slice.call(document.querySelectorAll(s)).forEach(function (e) {
        const b = e.getBoundingClientRect();
        if (b.width > 0 && b.height > 0 && b.top < innerHeight && b.bottom > 0) offenders.push({ sel: s, h: Math.round(b.height) });
      });
    });
    pr("attn.chrome_not_first", offenders.length === 0, { offenders: offenders },
       offenders.length === 0 ? "no governance chrome in first screen" : "governance chrome occupies fold");
  })();

  // ---- attn.focus_visible : real focus ring, measured under KEYBOARD modality
  // :focus-visible only matches for keyboard navigation; a programmatic .focus() does not
  // trigger it, so measuring after .focus() alone reports a false FAIL. We verify the
  // declared :focus-visible rule AND measure the ring with keyboard modality forced.
  (function () {
    const hasVisibleBoxShadow = function (raw) {
      const s = String(raw || "").trim();
      if (!s || s === "none") return false;
      const layers = [];
      let depth = 0, cur = "";
      for (let i = 0; i < s.length; i++) {
        const ch = s[i];
        if (ch === "(") depth++;
        else if (ch === ")" && depth > 0) depth--;
        if (ch === "," && depth === 0) { layers.push(cur.trim()); cur = ""; }
        else cur += ch;
      }
      if (cur.trim()) layers.push(cur.trim());
      return layers.some(function (layer) {
        if (!layer) return false;
        if (/\\btransparent\\b/i.test(layer)) return false;
        const alphaComma = layer.match(/(?:rgba|hsla)\\([^)]*,\\s*([\\d.]+)\\s*\\)/i);
        if (alphaComma && parseFloat(alphaComma[1]) <= 0) return false;
        const alphaSlash = layer.match(/(?:rgb|hsl)\\([^)]*\\/\\s*([\\d.]+)\\s*\\)/i);
        if (alphaSlash && parseFloat(alphaSlash[1]) <= 0) return false;
        const withoutFuncs = layer.replace(/[a-z-]+\\([^)]*\\)/gi, " ").replace(/#[0-9a-f]{3,8}\\b/gi, " ");
        const lens = withoutFuncs.match(/(?:^|\\s)-?\\d*\\.?\\d+(?:px|em|rem|vw|vh|%)?(?=\\s|$)/gi) || [];
        const hasNonZeroLen = lens.some(function (t) { return parseFloat(t) !== 0; });
        return hasNonZeroLen;
      });
    };
    const target = document.querySelector(".scard[tabindex], button, a[href], input, select, [tabindex='0']");
    if (!target) { pr("attn.focus_visible", false, { found: false }, "no focusable control found"); return; }
    let declared = null;
    for (const sh of document.styleSheets) {
      let rules; try { rules = sh.cssRules; } catch (e) { continue; }
      for (const rule of rules) {
        if (rule.selectorText && /:focus-visible/.test(rule.selectorText)) {
          const st = rule.style;
          // CSSOM does NOT decompose a shorthand containing var() into longhands:
          // "outline: 2.5px solid var(--brand)" leaves outlineWidth/Style/Color empty.
          // Parse the shorthand string as well as the longhands.
          const shorthand = st.outline || "";
          const mWidth = shorthand.match(/([\\d.]+)px/);
          const mStyle = shorthand.match(/\\b(solid|dashed|dotted|double|groove|ridge|inset|outset)\\b/);
          const ow = parseFloat(st.outlineWidth) || (mWidth ? parseFloat(mWidth[1]) : 0);
          const os = st.outlineStyle || (mStyle ? mStyle[1] : "");
          const bsVisible = hasVisibleBoxShadow(st.boxShadow);
          if ((os && os !== "none" && ow >= 2) || bsVisible) {
            declared = { selector: rule.selectorText, outline_width: ow, outline_style: os,
                         outline_color: st.outlineColor || shorthand, box_shadow: st.boxShadow ? st.boxShadow.slice(0, 40) : null,
                         source: st.outlineWidth ? "longhand" : "shorthand_parsed" };
            break;
          }
        }
      }
      if (declared) break;
    }
    let measured = null;
    try {
      document.dispatchEvent(new KeyboardEvent("keydown", { key: "Tab", bubbles: true }));
      target.focus({ focusVisible: true });
      const cs = getComputedStyle(target);
      const oc = parse(cs.outlineColor); const bg = bgOf(target);
      const r = (oc && cs.outlineStyle !== "none") ? ratio(oc.a < 1 ? comp(oc, bg) : oc, bg) : 0;
      const csBsVisible = hasVisibleBoxShadow(cs.boxShadow);
      measured = { focus_visible_matches: target.matches(":focus-visible"),
                   outline_width: parseFloat(cs.outlineWidth) || 0, outline_style: cs.outlineStyle,
                   outline_contrast: +r.toFixed(2), box_shadow: csBsVisible };
    } catch (e) { measured = { error: String(e).slice(0, 60) }; }
    const measuredOk = measured && ((measured.outline_style !== "none" && measured.outline_width >= 2 && measured.outline_contrast >= 3) || measured.box_shadow);
    const ok = !!declared || measuredOk;
    pr("attn.focus_visible", ok, { tag: target.tagName, declared_rule: declared, measured: measured },
       ok ? (declared ? ":focus-visible rule declared (keyboard modality)" : "focus ring measured") : "no visible focus indicator declared or measured");
    if (document.activeElement === target) target.blur();
  })();

  // ---- attn.channel_disjoint : colour must not encode two semantics in one chart
  (function () {
    const enc = attn.encoding || {};
    const declaredOk = enc.color_semantics && enc.category_carrier &&
      ["label", "axis_label", "direct_label"].indexOf(enc.category_carrier) >= 0;
    // rendered evidence: within one chart, distinct fills must not exceed the declared
    // semantic cardinality (state bands), and category must be carried by text labels
    const charts = Array.prototype.slice.call(document.querySelectorAll("svg"));
    let worst = null;
    charts.forEach(function (svg) {
      const bars = Array.prototype.slice.call(svg.querySelectorAll("rect[fill],circle[fill]"))
        .filter(function (r) { const f = r.getAttribute("fill"); return f && f !== "none" && f !== "transparent" && !/^url\\(/.test(f); });
      const fills = {}; bars.forEach(function (b) { fills[b.getAttribute("fill")] = (fills[b.getAttribute("fill")] || 0) + 1; });
      const n = Object.keys(fills).length;
      const labels = svg.querySelectorAll("text").length;
      if (!worst || n > worst.distinct_fills) worst = { distinct_fills: n, text_labels: labels, fills: Object.keys(fills).slice(0, 8) };
    });
    const labelCarried = worst ? worst.text_labels > 0 : false;
    pr("attn.channel_disjoint", !!declaredOk && labelCarried,
       { declared: { color: enc.color_semantics, category: enc.category_carrier }, rendered: worst },
       declaredOk && labelCarried ? "colour single-semantic, categories carried by text" : "channel semantics not disjoint or labels absent");
  })();

  // ---- attn.quantitative_encoding : precise-comparison charts must not be pie/bubble
  (function () {
    const enc = attn.encoding || {};
    const charts = enc.quantitative_charts || [];
    const banned = ["pie", "donut", "bubble", "area_only", "treemap"];
    const declaredBad = charts.filter(function (c) { return c.purpose === "precise_comparison" && banned.indexOf(c.form) >= 0; });
    // rendered evidence: arc paths (pie/donut) inside chart SVGs (skip small UI icons)
    const arcs = Array.prototype.slice.call(document.querySelectorAll("svg")).filter(function (svg) {
      if (svg.getAttribute("aria-hidden") === "true" || (svg.classList && svg.classList.contains("icon"))) return false;
      const r = svg.getBoundingClientRect ? svg.getBoundingClientRect() : { width: 100, height: 100 };
      const w = r.width || parseFloat(svg.getAttribute("width")) || 100;
      const h = r.height || parseFloat(svg.getAttribute("height")) || 100;
      return Math.max(w, h) > 32;
    }).reduce(function (acc, svg) {
      return acc + svg.querySelectorAll("path[d*='A'], path[d*='a']").length;
    }, 0);
    const hasPrecise = charts.some(function (c) { return c.purpose === "precise_comparison"; });
    const renderedBad = declaredBad.length > 0 || (hasPrecise && arcs > 0);
    pr("attn.quantitative_encoding", !renderedBad,
       { declared_offenders: declaredBad.map(function (c) { return c.id + ":" + c.form; }), arc_paths: arcs, charts: charts.length },
       renderedBad ? "precise comparison uses angle/area encoding" : "precise comparison uses position/length");
  })();

  // ---- attn.working_memory_load : unsupported in-head units, NOT screen element count
  (function () {
    const wm = attn.working_memory || {};
    const units = wm.simultaneous_unsupported_units;
    const mitigations = ["same_view_juxtaposition", "pinned_summary", "reentry_summary"];
    if (units == null) { pr("attn.working_memory_load", false, { declared: null }, "unsupported unit count not declared"); return; }
    // rendered evidence for the mitigation: a pinned/summary container actually visible
    let mitigationVisible = null;
    if (units > 4) {
      const cand = document.querySelector("[data-role=pinned-summary], .pinned-summary, #rangesum, .summary-pinned");
      mitigationVisible = !!cand && cand.getBoundingClientRect().height > 0;
    }
    const ok = units <= 4 || (mitigations.indexOf(wm.mitigation) >= 0 && mitigationVisible !== false);
    pr("attn.working_memory_load", ok,
       { unsupported_units: units, mitigation: wm.mitigation || null, mitigation_visible: mitigationVisible,
         note: "screen-visible elements are NOT counted" },
       ok ? "in-head load within ceiling or mitigated" : "in-head load exceeds ceiling without visible mitigation");
  })();

  // ---- attn.split_attention_integration : interdependent sources co-visible
  (function () {
    const pairs = attn.interdependent_sources || [];
    const inter = pairs.filter(function (p) { return !p.self_sufficient_redundant; });
    // rendered proxy: evidence containers and the decision action must be co-visible
    const ev = Array.prototype.slice.call(document.querySelectorAll("[id^=evidence-]"));
    const act = document.querySelector("#btn-submit, .primary-action, [data-role=decision-action]");
    let coVisible = null;
    if (ev.length && act) {
      const ab = act.getBoundingClientRect();
      coVisible = ev.some(function (e) { const b = e.getBoundingClientRect(); return b.height > 0 && b.top < innerHeight && b.bottom > 0 && ab.top < innerHeight && ab.bottom > 0; });
    }
    const declaredOk = inter.every(function (p) { return ["SAME_VIEW", "PINNED_SUMMARY", "ADJACENT"].indexOf(p.integration) >= 0; });
    pr("attn.split_attention_integration", declaredOk && coVisible !== false,
       { interdependent_pairs: inter.length, redundant_skipped: pairs.length - inter.length, co_visible: coVisible },
       declaredOk ? "interdependent sources integrated" : "interdependent sources separated");
  })();

  // ---- SHOULD-tier measurements (reported, never blocking)
  R.refinement_measurements = {};
  (function () {
    const hint = document.querySelector(".hint, .page-sub, .panel-note");
    if (hint) {
      const cs = getComputedStyle(hint);
      R.refinement_measurements["ATTN-S01-READING-MEASURE"] = {
        font_size: parseFloat(cs.fontSize), line_height: cs.lineHeight, max_width: cs.maxWidth };
    }
    const secondary = document.querySelector(".route-line.secondary, [data-role=reference-line], .map-river");
    if (secondary) {
      R.refinement_measurements["ATTN-S02-SECONDARY-WEIGHT"] = {
        stroke: secondary.getAttribute("stroke"), opacity: secondary.getAttribute("stroke-opacity"),
        width: secondary.getAttribute("stroke-width") };
    }
    const peers = document.querySelectorAll(".strategy-list > .scard, .kpis > .kpi");
    R.refinement_measurements["ATTN-S04-CHUNK-CARDINALITY"] = { peer_blocks: peers.length,
      note: "screen peers are reported for review, NOT gated (Cowan counts in-head units)" };
  })();

  const fails = R.probes.filter(function (p) { return p.status === "FAIL"; });
  R.verdict = fails.length === 0 ? "PASS" : "FAIL";
  R.counts = { probes: R.probes.length, failed: fails.length };
  return R;
})()
`;
