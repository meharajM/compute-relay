const test = require("node:test");
const assert = require("node:assert/strict");
const fs = process.versions.electron ? require("original-fs") : require("node:fs");
const os = require("node:os");
const path = require("node:path");
const crypto = require("node:crypto");
const { buildIdentity, installedBuildIdentity } = require("./build-identity");
const { reusableBackendPort } = require("./backend-lifecycle");

test("a live desktop backend is reused when its window reopens", () => {
  const child = { exitCode: null, signalCode: null };
  assert.equal(reusableBackendPort(child, 8765), 8765);
});

test("an exited desktop backend is not reused", () => {
  assert.equal(reusableBackendPort({ exitCode: 0, signalCode: null }, 8765), null);
  assert.equal(reusableBackendPort({ exitCode: null, signalCode: "SIGTERM" }, 8765), null);
});

test("backend reuse requires a valid listener port", () => {
  const child = { exitCode: null, signalCode: null };
  for (const port of [null, 0, -1, 65536, "8765"]) {
    assert.equal(reusableBackendPort(child, port), null);
  }
});

test("only matching installed archives can trigger a restart", (t) => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "relay-identity-"));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  fs.mkdirSync(path.join(root, "relay"));
  const archive = path.join(root, "app.asar");
  const manifest = path.join(root, "relay", "build-info.json");
  const commit = "a".repeat(40);
  const digest = value => crypto.createHash("sha256").update(value).digest("hex");
  fs.writeFileSync(archive, "current archive");
  fs.writeFileSync(manifest, JSON.stringify({ version: "0.2.19", commit, desktop_asar_sha256: digest("current archive") }));
  assert.deepEqual(installedBuildIdentity(root, fs), buildIdentity("0.2.19", commit));
  assert.deepEqual(installedBuildIdentity(root, fs), buildIdentity("0.2.19", commit));
  fs.writeFileSync(archive, "previous archive");
  assert.equal(installedBuildIdentity(root, fs), null);
  fs.unlinkSync(archive);
  assert.equal(installedBuildIdentity(root, fs), null);
  assert.equal(buildIdentity("0.2.19", "invalid"), null);
  assert.notEqual(buildIdentity("0.2.19", commit).identity, buildIdentity("0.2.19", "b".repeat(40)).identity);
});
