// Lévy Quant daily-digest trigger.
//
// GitHub's own `schedule` events are best effort and, for this repository,
// most of them never fire. This Worker runs on Cloudflare Cron Triggers and
// starts the existing GitHub workflow with `workflow_dispatch` at 06:45
// America/New_York (off the hour, so the briefing lands before 07:00), with two
// catch-up checks at 07:25 and 08:20.
//
// Safety:
// - It only starts the workflow; it never sends mail or touches state itself.
// - Duplicate starts are harmless: the workflow freezes one edition per New York
//   date and skips recipients that were already accepted, reserved or uncertain.
// - Catch-up slots start the workflow only when no run that can send today
//   (a dispatch from 06:45, or a GitHub schedule run from 07:00) is still
//   running or finished successfully.
// - The GitHub token lives only in the Worker secret GITHUB_DISPATCH_TOKEN and
//   is never logged.

const REPO = "Rexmiao/levyquant-digest";
const WORKFLOW = "daily-digest.yml";
const API = "https://api.github.com/repos/" + REPO;
const PRIMARY = 6 * 60 + 45; // 06:45 New York, off the hour; mail lands a few minutes later
const SCHEDULE_WINDOW_OPENS = 7 * 60; // GitHub schedule runs before 07:00 exit without sending
const CATCH_UP = [7 * 60 + 25, 8 * 60 + 20]; // 07:25 and 08:20 New York
const SLOT_WIDTH_MINUTES = 10;

function newYorkParts(date) {
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat("en-US", {
      timeZone: "America/New_York", hourCycle: "h23",
      year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit",
    }).formatToParts(date).map(part => [part.type, part.value]),
  );
  return { date: `${parts.year}-${parts.month}-${parts.day}`, minutes: Number(parts.hour) * 60 + Number(parts.minute) };
}

function headers(env) {
  const token = env.GITHUB_DISPATCH_TOKEN;
  if (typeof token !== "string" || !token.trim()) throw new Error("GITHUB_DISPATCH_TOKEN secret is not set");
  return {
    Authorization: "Bearer " + token.trim(),
    Accept: "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "levyquant-digest-trigger",
  };
}

const ACTIONS_PAGE = `https://github.com/${REPO}/actions/workflows/${WORKFLOW}`;
const HINTS = {
  401: "the GitHub token is invalid or expired: create a new fine-grained token (this repository only, Actions: Read and write) and replace the Worker secret GITHUB_DISPATCH_TOKEN",
  403: "the GitHub token lacks Actions write access to this repository, or GitHub is rate limiting: check the token's repository and permissions",
  404: "the repository or workflow was not found for this token: check that the token includes Rexmiao/levyquant-digest",
  422: "GitHub refused the dispatch, usually because the workflow is disabled (for example after 60 days without repository activity): re-enable it at " + ACTIONS_PAGE,
};

export class TriggerFailure extends Error {
  constructor(step, status, detail) {
    const hint = HINTS[status] || (status >= 500 ? "GitHub is having problems; the catch-up slots will retry" : "unexpected response");
    super(`${step} failed${status ? " with HTTP " + status : ""}: ${detail || hint}`);
    this.name = "TriggerFailure";
    this.step = step;
    this.status = status;
  }
}

async function github(step, url, env, init = {}) {
  const requestHeaders = { ...headers(env), ...(init.headers || {}) }; // a missing secret fails here, not as a network error
  let response;
  try {
    response = await fetch(url, { ...init, headers: requestHeaders });
  } catch (error) {
    throw new TriggerFailure(step, 0, "network error reaching GitHub (" + (error?.message || "unknown") + "); the catch-up slots will retry");
  }
  return response;
}

async function ensureWorkflowActive(env) {
  const response = await github("Reading the workflow state", `${API}/actions/workflows/${WORKFLOW}`, env);
  if (!response.ok) throw new TriggerFailure("Reading the workflow state", response.status);
  const workflow = await response.json();
  if (workflow.state !== "active") {
    throw new TriggerFailure("Checking the workflow state", 0,
      `the workflow is "${workflow.state}", so it cannot start; re-enable it at ${ACTIONS_PAGE}`);
  }
}

async function morningRunExists(env, nyDate) {
  const response = await github("Listing workflow runs", `${API}/actions/workflows/${WORKFLOW}/runs?per_page=30`, env);
  if (!response.ok) throw new TriggerFailure("Listing workflow runs", response.status);
  const data = await response.json();
  return (data.workflow_runs || []).some(run => {
    const started = newYorkParts(new Date(run.run_started_at || run.created_at));
    // A dispatched run from 06:45 really sends; a GitHub schedule run only does after 07:00.
    const opens = run.event === "workflow_dispatch" ? PRIMARY : SCHEDULE_WINDOW_OPENS;
    const morning = started.date === nyDate && started.minutes >= opens;
    const alive = run.status !== "completed" || run.conclusion === "success";
    return morning && alive;
  });
}

async function dispatch(env) {
  const response = await github("Starting the daily-digest workflow", `${API}/actions/workflows/${WORKFLOW}/dispatches`, env, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ref: "main", inputs: { run_mode: "send" } }),
  });
  if (response.status !== 204) throw new TriggerFailure("Starting the daily-digest workflow", response.status);
}

export async function handleSchedule(scheduledTime, env, log = console.log, logError = console.error) {
  const now = newYorkParts(new Date(scheduledTime));
  const slot = [PRIMARY, ...CATCH_UP].find(start => now.minutes >= start && now.minutes < start + SLOT_WIDTH_MINUTES);
  if (slot === undefined) {
    log(`skip: ${now.date} ${now.minutes} min is outside the New York send windows (daylight-saving twin trigger)`);
    return "outside_window";
  }
  try {
    await ensureWorkflowActive(env);
    if (slot !== PRIMARY && await morningRunExists(env, now.date)) {
      log(`skip: a morning run already exists for ${now.date}`);
      return "already_running_or_done";
    }
    await dispatch(env);
  } catch (error) {
    // One searchable line per failure; the rethrow marks the cron invocation as failed in Cloudflare.
    logError(`LEVYQUANT_TRIGGER_FAILED ${now.date} New York minute ${now.minutes}: ${error?.message || error}`);
    throw error;
  }
  log(`dispatched daily digest for ${now.date} at New York minute ${now.minutes}`);
  return "dispatched";
}

// Keep-awake: the Hugging Face Space sleeps after 48 hours without a visit and
// then needs 1-2 minutes to wake. Every cron invocation (six a day) loads the
// public landing page once. Failures are logged and never block the dispatch.
export const SPACE_URL = "https://daily.levyquant.ai/";

export async function pingSpace(log = console.log, fetchImpl = fetch) {
  try {
    const response = await fetchImpl(SPACE_URL, {
      headers: { "User-Agent": "levyquant-digest-trigger keep-awake" },
      signal: AbortSignal.timeout(20000),
    });
    await response.body?.cancel();
    log(`keep-awake: Space answered HTTP ${response.status}`);
    return response.status;
  } catch (error) {
    log(`keep-awake: Space did not answer (${error?.name || "error"})`);
    return 0;
  }
}

export default {
  async scheduled(controller, env, ctx) {
    ctx.waitUntil(pingSpace());
    await handleSchedule(controller.scheduledTime, env);
  },
  async fetch() {
    return new Response("Not found", { status: 404 });
  },
};
