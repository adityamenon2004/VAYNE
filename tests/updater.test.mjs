/**
 * Updates (electron/updater.ts): reading GitHub's latest-release redirect, comparing versions, and
 * the check: quiet when automatic, a notification once per version, Download on a Mac.
 * Electron, persist and electron-updater are stubbed; fetch is replaced per test.
 */
import test from "node:test";
import assert from "node:assert/strict";
import * as fs from "node:fs";
import * as path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";

const require = createRequire(import.meta.url);

const STUBS = {
  electron: `
    export const app = { get isPackaged() { return globalThis.__packaged === true; }, getVersion: () => "1.2.0" };
    export const shell = { openExternal: (url) => { globalThis.__opened.push(url); return Promise.resolve(); } };
    export class Notification {
      static isSupported() { return true; }
      constructor(o) { this.o = o; globalThis.__notes.push(o); }
      on() {}
      show() {}
    }`,
  "./persist": `
    export function readData(name) { return globalThis.__store[name] ?? null; }
    export async function writeData(name, data) { globalThis.__store[name] = data; }`,
  "electron-updater": `
    export const autoUpdater = {
      autoDownload: true,
      autoInstallOnAppQuit: true,
      setFeedURL(cfg) { globalThis.__feed = cfg; },
      on(ev, fn) { globalThis.__listeners[ev] = fn; },
      checkForUpdates() { return globalThis.__checkForUpdates(); },
      downloadUpdate() { return globalThis.__downloadUpdate(); },
      quitAndInstall(silent, forceRun) { globalThis.__quitAndInstall.push({ silent, forceRun }); },
    };`,
};

async function load() {
  const { outputFiles } = await build({
    entryPoints: [fileURLToPath(new URL("../electron/updater.ts", import.meta.url))],
    bundle: true, platform: "node", format: "cjs", write: false,
    plugins: [{ name: "stub", setup(b) {
      b.onResolve({ filter: /^(electron|electron-updater|\.\/persist)$/ }, (a) => ({ path: a.path, namespace: "stub" }));
      b.onLoad({ filter: /.*/, namespace: "stub" }, (a) => ({ contents: STUBS[a.path], loader: "js" }));
    } }],
  });
  fs.mkdirSync(".test-build", { recursive: true });
  const outfile = path.resolve(".test-build", "updater.cjs");
  fs.writeFileSync(outfile, outputFiles[0].text);
  return require(outfile);
}

process.env.VAYNE_UPDATE_TEST_VERSION = "1.0.1";
globalThis.__packaged = false;
globalThis.__opened = [];
globalThis.__notes = [];
globalThis.__store = {};
globalThis.__feed = null;
globalThis.__listeners = {};
globalThis.__quitAndInstall = [];
globalThis.__checkForUpdates = async () => ({ isUpdateAvailable: false });
globalThis.__downloadUpdate = async () => undefined;
const updater = await load();
const seen = [];
updater.startUpdates((s) => seen.push(s), () => undefined);

/** GitHub's /releases/latest, as fetch sees it with redirect: "manual". */
const github = (location, status = 302) => async () => ({ status, headers: { get: (h) => (h === "location" ? location : null) } });
const TAG = (v) => `https://github.com/adityamenon2004/VAYNE/releases/tag/${v}`;

test("versions: only a newer x.y.z counts", () => {
  assert.equal(updater.newerVersion("v1.1.0", "1.0.1"), "1.1.0");
  assert.equal(updater.newerVersion("1.0.10", "1.0.9"), "1.0.10", "numbers, not text");
  assert.equal(updater.newerVersion("v2.0.0", "1.9.9"), "2.0.0");
  assert.equal(updater.newerVersion("v1.0.1", "1.0.1"), null, "the same version");
  assert.equal(updater.newerVersion("v1.0.0", "1.0.1"), null, "an older one");
  assert.equal(updater.newerVersion("v1.1.0-beta.1", "1.0.1"), null, "not a release version");
  assert.equal(updater.newerVersion("latest", "1.0.1"), null);
});

test("the latest release's tag comes from where GitHub redirects", () => {
  assert.equal(updater.RELEASES, "https://github.com/adityamenon2004/VAYNE/releases");
  assert.equal(updater.DOWNLOAD_PAGE, "https://github.com/adityamenon2004/VAYNE/releases");
  assert.equal(updater.tagFromLocation(TAG("v1.2.0")), "v1.2.0");
  assert.equal(updater.tagFromLocation(`${TAG("v1.2.0")}/`), "v1.2.0");
  assert.equal(updater.tagFromLocation("https://github.com/adityamenon2004/VAYNE/releases"), null, "no release yet");
  assert.equal(updater.tagFromLocation(null), null);
});

test("Check for updates: up to date, then a newer one, with a notification only from the automatic check", async () => {
  globalThis.fetch = github(TAG("v1.0.1"));
  await updater.checkForUpdates(false);
  assert.equal(updater.updateState().status, "current");
  assert.ok(seen.some((s) => s.status === "checking"), "a check you asked for says it's checking");

  globalThis.fetch = github(TAG("v1.1.0"));
  await updater.checkForUpdates(false);
  assert.deepEqual([updater.updateState().status, updater.updateState().version], ["available", "1.1.0"]);
  assert.equal(globalThis.__notes.length, 0, "no notification for a check you asked for");

  await updater.checkForUpdates(true);
  await updater.checkForUpdates(true);
  assert.equal(globalThis.__notes.length, 1, "once per version");
  assert.match(globalThis.__notes[0].title, /1\.1\.0/);
});

test("an automatic check that fails stays quiet; one you asked for says why", async () => {
  globalThis.fetch = async () => { throw new Error("offline"); };
  const before = updater.updateState();
  await updater.checkForUpdates(true);
  assert.equal(updater.updateState().status, before.status, "nothing changes on screen");
  await updater.checkForUpdates(false);
  assert.equal(updater.updateState().status, "error");
  assert.match(updater.updateState().error, /offline/);
});

test("where it can't install itself (a Mac, a dev run), Update opens the download page", async () => {
  globalThis.fetch = github(TAG("v1.1.0"));
  await updater.checkForUpdates(false);
  assert.equal(updater.updateState().installs, false);
  await updater.installUpdate();
  assert.deepEqual(globalThis.__opened, [updater.DOWNLOAD_PAGE]);
  assert.equal(updater.updateState().status, "available", "nothing downloads");
});

test("isVayneInstallerInfo accepts VAYNE installers and rejects ByTune/Resonance artifacts", () => {
  assert.equal(updater.isVayneInstallerInfo({ path: "VAYNE-Setup.exe", files: [{ url: "VAYNE-Setup.exe" }] }), true);
  assert.equal(updater.isVayneInstallerInfo({ path: "VAYNE-1.2.1-Setup.exe" }), true);
  assert.equal(updater.isVayneInstallerInfo({ path: "ByTune-Setup.exe", files: [{ url: "ByTune-Setup.exe" }] }), false);
  assert.equal(updater.isVayneInstallerInfo({ path: "Resonance-Setup.exe" }), false);
  assert.equal(updater.isVayneInstallerInfo({ path: "VAYNE-Setup.exe", files: [{ url: "ByTune-Setup.exe" }] }), false);
  assert.equal(updater.isVayneInstallerInfo({}), false);
});

test("packaged Windows updater pins the VAYNE GitHub feed, verifies VAYNE installer, and restarts silently", async () => {
  if (process.platform !== "win32") return;
  globalThis.__packaged = true;
  globalThis.__opened = [];
  globalThis.__feed = null;
  globalThis.__quitAndInstall = [];
  updater.startUpdates(() => undefined, () => undefined);
  assert.equal(updater.updateState().current, "1.2.0");
  assert.equal(updater.updateState().installs, true);

  let requestedUrl = null;
  globalThis.fetch = async (url) => {
    requestedUrl = url;
    return { status: 302, headers: { get: (h) => (h === "location" ? TAG("v1.2.1") : null) } };
  };
  await updater.checkForUpdates(false);
  assert.equal(requestedUrl, "https://github.com/adityamenon2004/VAYNE/releases/latest");
  assert.equal(updater.updateState().status, "available");

  // Reject a non-VAYNE installer returned in metadata without downloading it.
  let downloaded = false;
  globalThis.__checkForUpdates = async () => ({
    isUpdateAvailable: true,
    updateInfo: { path: "ByTune-Setup.exe", files: [{ url: "ByTune-Setup.exe" }] },
  });
  globalThis.__downloadUpdate = async () => { downloaded = true; };
  await updater.installUpdate();
  assert.equal(downloaded, false);
  assert.equal(updater.updateState().status, "error");
  assert.deepEqual(globalThis.__feed, { provider: "github", owner: "adityamenon2004", repo: "VAYNE" });

  // Clicking Download on error opens VAYNE releases page.
  await updater.installUpdate();
  assert.deepEqual(globalThis.__opened, ["https://github.com/adityamenon2004/VAYNE/releases"]);

  // Valid VAYNE update downloads and restarts cleanly.
  globalThis.fetch = github(TAG("v1.2.1"));
  await updater.checkForUpdates(false);
  globalThis.__checkForUpdates = async () => ({
    isUpdateAvailable: true,
    updateInfo: { path: "VAYNE-Setup.exe", files: [{ url: "VAYNE-Setup.exe" }] },
  });
  globalThis.__downloadUpdate = async () => {
    downloaded = true;
    globalThis.__listeners["download-progress"]?.({ percent: 50 });
  };
  await updater.installUpdate();
  assert.equal(downloaded, true);
  assert.equal(updater.updateState().status, "ready");
  assert.equal(updater.updateState().percent, 100);

  updater.restartToUpdate();
  assert.deepEqual(globalThis.__quitAndInstall, [{ silent: true, forceRun: true }]);
});
