const crypto = require("crypto");
const path = require("path");

function buildIdentity(version, commit) {
  if (typeof version !== "string" || typeof commit !== "string" ||
      !/^\d{1,9}(?:\.\d{1,9}){2}$/.test(version) || !/^[0-9a-f]{40}$/.test(commit)) return null;
  return { identity: `${version}:${commit}`, version, commit };
}

function installedBuildIdentity(resources, rawFs) {
  try {
    const manifest = JSON.parse(rawFs.readFileSync(path.join(resources, "relay", "build-info.json"), "utf8"));
    const archive = path.join(resources, "app.asar");
    const info = rawFs.lstatSync(archive);
    if (!info.isFile() || info.size > 32 * 1024 * 1024) return null;
    const digest = crypto.createHash("sha256").update(rawFs.readFileSync(archive)).digest("hex");
    if (digest !== manifest.desktop_asar_sha256) return null;
    return buildIdentity(manifest.version, manifest.commit);
  } catch {
    return null;
  }
}

module.exports = { buildIdentity, installedBuildIdentity };
