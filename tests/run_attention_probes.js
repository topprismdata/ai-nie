// Reproducible runner for the attention runtime probes.
//
// Why this exists: the probes need a browser, and hand-written single-file assets (unlike
// proto-generated ones) have no SPEC_CONFIG. Running them ad-hoc by injecting a contract
// inline is not reproducible. This runner loads the asset's contract from disk and drives
// the browser the same way every time.
//
// Usage (inside an eval JS cell, where `browser` is available):
//   const { runAttentionProbes } = await import("<repo>/tests/run_attention_probes.js");
//   const out = await runAttentionProbes(browser, {
//     assetDir: "<repo>/examples/store-opportunity-console",
//     entry: "/index.html",
//     contractPath: "<repo>/examples/store-opportunity-console/evidence/attention_contract.json",
//     configs: [{ w: 1366, h: 768, theme: "light" }, { w: 1366, h: 768, theme: "dark" }],
//   });
//
// For proto-generated assets, omit contractPath: the contract is already in SPEC_CONFIG.

import { ATTENTION_PROBES_SRC } from "./attention_probes_src.js";

const DEFAULT_CONFIGS = [
  { w: 1366, h: 768, theme: "light" },
  { w: 1366, h: 768, theme: "dark" },
  { w: 1440, h: 900, theme: "light" },
  { w: 1280, h: 720, theme: "light" },
  { w: 1920, h: 1080, theme: "light" },
];

export async function runAttentionProbes(browser, opts) {
  const { assetDir, entry = "/index.html", contractPath = null,
          configs = DEFAULT_CONFIGS, settleMs = 2800, themeToggleSel = "#themeBtn" } = opts;
  const contract = contractPath
    ? JSON.parse(await Bun.file(contractPath).text())
    : null;

  const server = Bun.serve({
    port: 0,
    fetch(req) {
      const u = new URL(req.url);
      return new Response(Bun.file(assetDir + (u.pathname === "/" ? entry : u.pathname)));
    },
  });

  const results = {};
  try {
    for (const cfg of configs) {
      const key = `${cfg.w}x${cfg.h}-${cfg.theme}`;
      const tab = await browser.open({
        name: `attn-${key}`,
        url: `http://127.0.0.1:${server.port}/`,
        app: { relay: false }, headed: false,
        viewport: { width: cfg.w, height: cfg.h },
      });
      await new Promise(r => setTimeout(r, settleMs));
      if (cfg.theme === "dark") {
        await tab.evaluate((sel) => { const b = document.querySelector(sel); if (b) b.click(); }, themeToggleSel);
        await new Promise(r => setTimeout(r, 600));
      }
      if (contract) {
        // Hand-written asset: supply the contract the same way the generator would.
        await tab.evaluate((c) => { window.SPEC_CONFIG = { attention_contract: c }; }, contract);
      }
      results[key] = await tab.evaluate("(" + ATTENTION_PROBES_SRC.trim() + ")");
      await tab.close();
    }
  } finally {
    server.stop();
  }

  const failed = Object.entries(results).filter(([, r]) => r.verdict !== "PASS");
  return {
    verdict: failed.length === 0 ? "PASS" : "FAIL",
    configs_run: Object.keys(results).length,
    probes_per_config: Object.values(results)[0]?.counts?.probes ?? 0,
    failing_configs: failed.map(([k, r]) => ({
      config: k,
      failures: r.probes.filter(p => p.status === "FAIL").map(p => ({ probe: p.probe, detail: p.detail, measured: p.measured })),
    })),
    results,
  };
}
