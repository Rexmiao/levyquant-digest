import { bindings, defineConfig, triggers } from "cf/config";

// Cloudflare cron is UTC. Each New York slot has two UTC twins (EDT and EST);
// the Worker checks the New York clock and ignores the twin that does not match.
export default defineConfig({
  worker: {
    name: "levyquant-digest-trigger",
    entrypoint: "./src/index.js",
    compatibilityDate: "2026-11-01",
    workersDev: false,
    previewUrls: false,
    // Declared so new versions inherit the dashboard secret instead of dropping it.
    env: { GITHUB_DISPATCH_TOKEN: bindings.secret() },
    // Keep every cron invocation and its log lines (including LEVYQUANT_TRIGGER_FAILED)
    // queryable in the dashboard, and surface failures as real-time Issues.
    observability: { enabled: true, logs: { enabled: true, invocationLogs: true, persist: true }, issues: { enabled: true } },
    triggers: [
      triggers.scheduled({ schedule: "45 10,11 * * *" }), // 06:45 New York (EDT 10:45 UTC, EST 11:45 UTC)
      triggers.scheduled({ schedule: "25 11,12 * * *" }), // 07:25 New York catch-up
      triggers.scheduled({ schedule: "20 12,13 * * *" }), // 08:20 New York catch-up
    ],
  },
});
