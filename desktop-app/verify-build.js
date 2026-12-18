const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { extractFile } = require("@electron/asar");

const resources = process.argv[2];
const archive = path.join(resources, "app.asar");
const manifest = JSON.parse(fs.readFileSync(path.join(resources, "relay", "build-info.json"), "utf8"));
const packaged = JSON.parse(extractFile(archive, "package.json").toString());
assert.equal(packaged.version, manifest.version);
assert.equal(packaged.computeRelayBuildCommit, process.env.GITHUB_SHA);
assert.equal(manifest.commit, process.env.GITHUB_SHA);
assert.equal(crypto.createHash("sha256").update(fs.readFileSync(archive)).digest("hex"), manifest.desktop_asar_sha256);
assert.ok(extractFile(archive, "build-identity.js").length);
assert.ok(extractFile(archive, "backend-lifecycle.js").length);
