import { test } from "node:test";
import assert from "node:assert/strict";
import worker, { handleSchedule, pingSpace, SPACE_URL } from "../src/index.js";

const env = { GITHUB_DISPATCH_TOKEN: "test-token" };
const quiet = () => {};

function mockGitHub({ runs = [], state = "active", dispatchStatus = 204, workflowStatus = 200 } = {}) {
  const calls = [];
  globalThis.fetch = async (url, options = {}) => {
    calls.push({ url, method: options.method || "GET", auth: options.headers?.Authorization });
    if (url.endsWith("/dispatches")) return new Response(null, { status: dispatchStatus });
    if (url.endsWith("/daily-digest.yml")) {
      return new Response(JSON.stringify({ state }), { status: workflowStatus });
    }
    return new Response(JSON.stringify({ workflow_runs: runs }), { status: 200 });
  };
  return calls;
}
const dispatches = calls => calls.filter(c => c.url.endsWith("/dispatches")).length;

test("winter (EST): 11:45 UTC is 06:45 New York and dispatches; 10:45 UTC twin is skipped", async () => {
  let calls = mockGitHub();
  assert.equal(await handleSchedule(Date.parse("2026-12-01T11:45:00Z"), env, quiet), "dispatched");
  assert.equal(dispatches(calls), 1);
  assert.ok(calls.every(c => c.auth === "Bearer test-token"));
  calls = mockGitHub();
  assert.equal(await handleSchedule(Date.parse("2026-12-01T10:45:00Z"), env, quiet), "outside_window");
  assert.equal(calls.length, 0);
});

test("summer (EDT): 10:45 UTC is 06:45 New York and dispatches; 11:45 UTC twin is skipped", async () => {
  mockGitHub();
  assert.equal(await handleSchedule(Date.parse("2027-07-01T10:45:00Z"), env, quiet), "dispatched");
  const calls = mockGitHub();
  assert.equal(await handleSchedule(Date.parse("2027-07-01T11:45:00Z"), env, quiet), "outside_window");
  assert.equal(calls.length, 0);
});

test("catch-up skips when a morning run is running or succeeded", async () => {
  for (const run of [
    { run_started_at: "2026-12-01T12:01:00Z", status: "in_progress", conclusion: null },
    { run_started_at: "2026-12-01T12:03:00Z", status: "completed", conclusion: "success" },
  ]) {
    const calls = mockGitHub({ runs: [run] });
    assert.equal(await handleSchedule(Date.parse("2026-12-01T12:25:00Z"), env, quiet), "already_running_or_done");
    assert.equal(dispatches(calls), 0);
  }
});

test("catch-up dispatches when the morning run failed or only an early pre-07:00 run exists", async () => {
  for (const run of [
    { run_started_at: "2026-12-01T12:01:00Z", status: "completed", conclusion: "failure" },
    { run_started_at: "2026-12-01T10:30:00Z", status: "completed", conclusion: "success" },
    { run_started_at: "2026-11-30T19:00:00Z", status: "completed", conclusion: "success" },
  ]) {
    const calls = mockGitHub({ runs: [run] });
    assert.equal(await handleSchedule(Date.parse("2026-12-01T13:20:00Z"), env, quiet), "dispatched");
    assert.equal(dispatches(calls), 1);
  }
});

test("catch-up counts a 06:45 dispatch but not a pre-07:00 GitHub schedule no-op", async () => {
  let calls = mockGitHub({ runs: [{ event: "workflow_dispatch", run_started_at: "2026-12-01T11:46:00Z", status: "completed", conclusion: "success" }] });
  assert.equal(await handleSchedule(Date.parse("2026-12-01T12:25:00Z"), env, quiet), "already_running_or_done");
  assert.equal(dispatches(calls), 0);
  calls = mockGitHub({ runs: [{ event: "schedule", run_started_at: "2026-12-01T11:50:00Z", status: "completed", conclusion: "success" }] });
  assert.equal(await handleSchedule(Date.parse("2026-12-01T12:25:00Z"), env, quiet), "dispatched");
  assert.equal(dispatches(calls), 1);
});

test("the old 07:00 slot no longer dispatches", async () => {
  const calls = mockGitHub();
  assert.equal(await handleSchedule(Date.parse("2026-12-01T12:00:00Z"), env, quiet), "outside_window");
  assert.equal(calls.length, 0);
});

test("missing secret fails loudly without calling GitHub", async () => {
  const calls = mockGitHub();
  const errors = [];
  await assert.rejects(handleSchedule(Date.parse("2026-12-01T11:45:00Z"), {}, quiet, m => errors.push(m)), /GITHUB_DISPATCH_TOKEN/);
  assert.equal(calls.length, 0);
  assert.match(errors[0], /^LEVYQUANT_TRIGGER_FAILED 2026-12-01 .*GITHUB_DISPATCH_TOKEN/);
});

test("a disabled workflow is reported with the re-enable link and is not dispatched", async () => {
  const calls = mockGitHub({ state: "disabled_inactivity" });
  const errors = [];
  await assert.rejects(handleSchedule(Date.parse("2026-12-01T11:45:00Z"), env, quiet, m => errors.push(m)),
    /disabled_inactivity.*re-enable it at https:\/\/github\.com\/Rexmiao\/levyquant-digest\/actions\/workflows\/daily-digest\.yml/);
  assert.equal(dispatches(calls), 0);
  assert.match(errors[0], /^LEVYQUANT_TRIGGER_FAILED/);
});

test("HTTP failures carry an actionable hint and are logged once", async () => {
  for (const [options, pattern] of [
    [{ workflowStatus: 401 }, /HTTP 401: the GitHub token is invalid or expired/],
    [{ dispatchStatus: 403 }, /HTTP 403: the GitHub token lacks Actions write access/],
    [{ dispatchStatus: 422 }, /HTTP 422: .*re-enable it at/],
    [{ dispatchStatus: 503 }, /HTTP 503: GitHub is having problems/],
  ]) {
    mockGitHub(options);
    const errors = [];
    await assert.rejects(handleSchedule(Date.parse("2026-12-01T11:45:00Z"), env, quiet, m => errors.push(m)), pattern);
    assert.equal(errors.length, 1);
    assert.doesNotMatch(errors[0], /test-token/);
  }
});

test("keep-awake pings the public Space and never throws", async () => {
  const seen = [];
  assert.equal(await pingSpace(quiet, async url => { seen.push(url); return new Response("ok", { status: 200 }); }), 200);
  assert.deepEqual(seen, [SPACE_URL]);
  assert.equal(await pingSpace(quiet, async () => { throw new TypeError("fetch failed"); }), 0);
});

test("every cron invocation, even outside the send windows, schedules a keep-awake ping", async () => {
  const urls = [];
  globalThis.fetch = async url => { urls.push(url); return new Response("ok", { status: 200 }); };
  const waits = [];
  await worker.scheduled({ scheduledTime: Date.parse("2026-12-01T10:45:00Z") }, env, { waitUntil: p => waits.push(p) });
  await Promise.all(waits);
  assert.deepEqual(urls, [SPACE_URL]);
});

test("a network error is reported as such", async () => {
  globalThis.fetch = async () => { throw new TypeError("fetch failed"); };
  await assert.rejects(handleSchedule(Date.parse("2026-12-01T11:45:00Z"), env, quiet, quiet), /network error reaching GitHub/);
});
