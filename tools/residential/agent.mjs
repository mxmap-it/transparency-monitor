// Residential agent (ROADMAP-AT A6, PROBING-METHOD §2, decisions of Fabio 6/11).
// Runs on the desktop (home line) WHENEVER needed (Fabio, 6/11 late: no night window; just never
// overload the PC — tens of parallel requests are fine, thousands of instances are not), with the
// usual redundancy logic: cases grouped per host, one worker per group, >=5 s between requests to
// the same host. Pulls the SIGNED case_list from the server, measures each case with a DEDICATED
// stealth Chromium (temporary profile, standard UA, no login, no CAPTCHA solved), pushes results back.
//
//   node agent.mjs [--limit N] [--parallel N]   (default parallel 8, hard cap 32)
//
// Server paths: lavoro/residential/case_list.json + case_list.sha256 (built by build_case_list.py);
// results land in lavoro/residential/incoming/<night>/ on the server (results.jsonl + screenshots).
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { chromium } from "playwright-extra";
import stealth from "puppeteer-extra-plugin-stealth";

const SERVER = "mxmap.it@51.158.36.151";
const REMOTE = "visibilita-pa/lavoro/residential";
const HOST_INTERVAL_MS = 5000;
const NAV_TIMEOUT = 45000;
const CHALLENGE_WAIT = 10000; // long enough for a non-interactive JS challenge (Fabio: stealth on)

const arg = (name, dflt) => {
  const i = process.argv.indexOf(name);
  return i > 0 ? parseInt(process.argv[i + 1], 10) : dflt;
};
const limit = arg("--limit", 0);
const parallel = Math.min(arg("--parallel", 8), 32); // tens are fine, never thousands (Fabio, 6/11)

const night = new Date().toISOString().slice(0, 10);
const work = join(tmpdir(), `vpa-residential-${night}`);
mkdirSync(join(work, "shots"), { recursive: true });

const sha256 = (b) => createHash("sha256").update(b).digest("hex");
const ssh = (args, input) => execFileSync(args[0], args.slice(1), { input, timeout: 900000 }); // screenshots can take minutes

// 1. signed case_list
ssh(["scp", "-q", `${SERVER}:${REMOTE}/case_list.json`, `${SERVER}:${REMOTE}/case_list.sha256`, work]);
const raw = readFileSync(join(work, "case_list.json"));
const want = readFileSync(join(work, "case_list.sha256"), "utf8").trim().split(/\s+/)[0];
if (sha256(raw) !== want) {
  console.error("case_list signature mismatch: refusing to run");
  process.exit(1);
}
let cases = JSON.parse(raw.toString("utf8")).cases ?? [];
if (limit) cases = cases.slice(0, limit);

// 2. origin snapshot (public IP + ASN, recorded per PROBING-METHOD §2)
async function snapshot() {
  const s = { origin_id: "residential", ts: new Date().toISOString(), host: process.env.COMPUTERNAME ?? "" };
  try {
    s.ip = (await (await fetch("https://api.ipify.org?format=json")).json()).ip;
    const ni = await (await fetch(`https://stat.ripe.net/data/network-info/data.json?resource=${s.ip}`)).json();
    const asn = (ni.data.asns ?? [])[0];
    s.asn = asn ? `AS${asn}` : "";
  } catch (e) { s.snapshot_error = String(e).slice(0, 200); }
  return s;
}

const RX_BLOCK_TITLE = /access denied|accesso negato|forbidden|403|request rejected|attention required|just a moment|blocked|bloccat|not acceptable|errore 50\d|service unavailable|anti-robot/i;

chromium.use(stealth());

const lastHit = new Map();
async function pace(host) {
  const wait = (lastHit.get(host) ?? 0) + HOST_INTERVAL_MS - Date.now();
  if (wait > 0) await new Promise((r) => setTimeout(r, wait));
  lastHit.set(host, Date.now());
}

async function measure(browser, c) {
  const out = { case_id: c.case_id, url: c.url, client: "chromium_stealth_headless", ts: new Date().toISOString() };
  const ctx = await browser.newContext({ locale: "it-IT", viewport: { width: 1280, height: 800 } });
  ctx.setDefaultTimeout(NAV_TIMEOUT);
  const page = await ctx.newPage();
  try {
    await pace(new URL(c.url).hostname);
    const resp = await page.goto(c.url, { waitUntil: "domcontentloaded", timeout: NAV_TIMEOUT });
    await page.waitForTimeout(CHALLENGE_WAIT);
    const html = await page.content();
    out.status = resp ? resp.status() : null;
    out.final_url = page.url();
    out.title = (await page.title()).slice(0, 160);
    out.bytes = Buffer.byteLength(html);
    out.body_sha256 = sha256(Buffer.from(html));
    out.trasparen_occurrences = (html.match(/trasparen/gi) ?? []).length;
    out.block_title = RX_BLOCK_TITLE.test(out.title) && out.bytes < 30000;
    out.accepted = !!out.status && out.status >= 200 && out.status < 300 && !out.block_title;
    if (c.take_screenshot || !out.accepted) {
      const shot = join(work, "shots", `${c.case_id}.png`);
      await page.screenshot({ path: shot, fullPage: false });
      out.screenshot = `shots/${c.case_id}.png`;
      out.screenshot_sha256 = sha256(readFileSync(shot));
    }
  } catch (e) {
    out.error = String(e).slice(0, 300);
    out.accepted = false;
  } finally {
    await ctx.close();
  }
  return out;
}

const snap = await snapshot();
// redundancy logic: one queue per host, tens of workers at most, pacing inside each host
const groups = new Map();
for (const c of cases) {
  const host = new URL(c.url).hostname;
  if (!groups.has(host)) groups.set(host, []);
  groups.get(host).push(c);
}
const queues = [...groups.values()].sort((a, b) => b.length - a.length);
console.log(`${snap.ts} residential agent: ${cases.length} cases, ${queues.length} hosts, parallel ${parallel}, ip ${snap.ip ?? "?"} ${snap.asn ?? ""}`);
const browser = await chromium.launch({ headless: true });
const results = [];
let qi = 0;
async function worker() {
  for (;;) {
    const q = queues[qi++];
    if (!q) return;
    for (const c of q) {
      const r = await measure(browser, c);
      results.push({ ...snap, ...r });
      console.log(`${r.ts} ${r.case_id} ${r.status ?? "ERR"} accepted=${r.accepted} ${r.title ?? ""}`);
    }
  }
}
await Promise.all(Array.from({ length: Math.min(parallel, queues.length) }, worker));
await browser.close();

writeFileSync(join(work, "results.jsonl"), results.map((r) => JSON.stringify(r)).join("\n") + "\n");
writeFileSync(join(work, "results.sha256"), sha256(readFileSync(join(work, "results.jsonl"))) + "  results.jsonl\n");

// 3. push back to the server (no service exposed on the desktop: we only push)
ssh(["ssh", SERVER, `mkdir -p ${REMOTE}/incoming/${night}`]);
ssh(["scp", "-q", "-r", join(work, "results.jsonl"), join(work, "results.sha256"), join(work, "shots"),
     `${SERVER}:${REMOTE}/incoming/${night}/`]);
console.log(`done: ${results.length} results pushed to ${REMOTE}/incoming/${night}/`);
