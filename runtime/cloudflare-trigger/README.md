# Lévy Quant daily-digest trigger (Cloudflare Worker)

GitHub `schedule` events are best effort. For this repository most of them never fire
(the hourly subscription-mail schedule ran 1–3 times a day on 2026-11-26..28, and the
07:00 New York digest schedule did not fire on any of those mornings; the 2026-11-28
edition went out from a schedule run that started at 14:29 New York).

This Worker (`levyquant-digest-trigger`) uses Cloudflare Cron Triggers to start
`.github/workflows/daily-digest.yml` with `workflow_dispatch` (`run_mode=send`):

| New York time | Action |
| --- | --- |
| 06:45 | Dispatch the workflow (off the hour, so the briefing lands before 07:00). |
| 07:25, 08:20 | Dispatch only if no run that can send today (a dispatch from 06:45, or a GitHub schedule run from 07:00) is still running or succeeded. |

Cloudflare cron is UTC, so each slot has an EDT and an EST twin
(`45 10,11`, `25 11,12`, `20 12,13`); the Worker reads the New York clock and ignores
the twin that does not match. GitHub's own three schedules stay as a fallback. Duplicate
starts are safe: the workflow freezes one edition per New York date and never resends to
recipients that are accepted, reserved or uncertain. `DIGEST_ENABLED` still gates sending.

The Worker has no public route (`workersDev: false`, `fetch` returns 404) and never
sends mail itself.

Keep-awake: every cron invocation (six a day, including the skipped daylight-saving
twins) also loads `https://daily.levyquant.ai/` once, so the Hugging Face Space never
reaches its 48-hour sleep timeout. A failed ping is logged (`keep-awake: ...`) and
never blocks or fails the dispatch.

## Secret

`GITHUB_DISPATCH_TOKEN`: a fine-grained GitHub token owned by `Rexmiao`, limited to
`Rexmiao/levyquant-digest`, with **Actions: Read and write** only. The workflow only
accepts dispatches from `Rexmiao`. Add it in the Cloudflare dashboard
(Workers & Pages → `levyquant-digest-trigger` → Settings → Variables and Secrets → Add →
type **Secret**). Never put the value in this folder or in chat.

## Failures

Before dispatching, the Worker checks that the workflow is `active` (GitHub disables
scheduled workflows in public repositories after 60 days without activity). Any failure
writes one log line starting with `LEVYQUANT_TRIGGER_FAILED`, with a fix hint:

| Cause | Hint in the log |
| --- | --- |
| HTTP 401 | Token invalid or expired: create a new one and replace `GITHUB_DISPATCH_TOKEN`. |
| HTTP 403 | Token lacks Actions write on this repository, or rate limiting. |
| HTTP 404 | Token does not include `Rexmiao/levyquant-digest`. |
| HTTP 422 / state not `active` | Workflow disabled: re-enable it on the Actions page (link in the log). |
| 5xx / network | GitHub trouble: the 07:25 and 08:20 slots retry. |
| Missing secret | `GITHUB_DISPATCH_TOKEN secret is not set`. |

The error is rethrown, so the cron invocation shows as failed. Logs are persisted
(`observability.logs.persist`) and failures appear under the Worker's **Observability /
Issues** tab in the dashboard; search for `LEVYQUANT_TRIGGER_FAILED`. The secret is
declared with `bindings.secret()` so redeploys keep it.

## Develop and deploy

```powershell
npm install
npm test            # node --test (12): DST twins, catch-up, disabled workflow, HTTP hints, network, missing secret, keep-awake
cf deploy --dry-run
cf deploy
```

Logs: Cloudflare dashboard → the Worker → Logs, or `cf workers tail`-style live logs.
