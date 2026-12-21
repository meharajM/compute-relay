const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");

function protectRelayResources(entry) {
  const info = fs.lstatSync(entry);
  if (info.isSymbolicLink()) return;
  fs.chmodSync(entry, info.mode & 0o755);
  if (info.isDirectory()) {
    for (const name of fs.readdirSync(entry)) protectRelayResources(path.join(entry, name));
  }
}

const { build, version } = require("./package.json");
const linuxExtraResources = [...build.linux.extraResources];
const releaseKeyring = path.join(__dirname, "build/release-keyring.gpg");
if (fs.existsSync(releaseKeyring)) {
  linuxExtraResources.push({ from: releaseKeyring, to: "relay/release-keyring.gpg" });
}

module.exports = {
  ...build,
  extraMetadata: {
    ...build.extraMetadata,
    computeRelayBuildCommit: /^[0-9a-f]{40}$/.test(process.env.GITHUB_SHA || "") ? process.env.GITHUB_SHA : null,
  },
  linux: { ...build.linux, extraResources: linuxExtraResources },
  afterPack: async ({ appOutDir, arch, electronPlatformName, packager }) => {
    if (!["linux", "darwin", "win32"].includes(electronPlatformName)) return;

    const resourceRoot = electronPlatformName === "darwin"
      ? path.join(appOutDir, packager.appInfo.productFilename + ".app", "Contents", "Resources")
      : path.join(appOutDir, "resources");
    const helperRoot = path.join(resourceRoot, "relay");
    // Electron Builder's Arch enum uses 1 for x64 and 3 for arm64.
    const architecture = { 1: "x64", 3: "arm64" }[arch] ?? String(arch);
    const args = [
      path.join(__dirname, "../scripts/generate-build-info.py"),
      helperRoot, version, electronPlatformName, architecture,
      "--desktop-asar", path.join(resourceRoot, "app.asar"),
    ];
    if ([process.env.CI, process.env.GITHUB_ACTIONS, process.env.COMPUTE_RELAY_RELEASE]
        .some(value => value === "true" || value === "1")) {
      args.push("--required");
    }
    const python = electronPlatformName === "win32" ? "python" : "python3";
    execFileSync(python, ["-B", ...args], { stdio: "inherit" });

    if (electronPlatformName === "darwin" && process.env.COMPUTE_RELAY_ADHOC_SIGN === "1") {
      const app = path.join(appOutDir, packager.appInfo.productFilename + ".app");
      execFileSync("/usr/bin/codesign", ["--force", "--deep", "--sign", "-", app], { stdio: "inherit" });
    }

    if (electronPlatformName !== "linux") return;
    const helper = path.join(helperRoot, "linux_worker_helper.py");
    protectRelayResources(helperRoot);
    fs.chmodSync(helper, 0o644);
    for (const directory of [appOutDir, resourceRoot, helperRoot]) fs.chmodSync(directory, 0o755);

    if ((fs.statSync(helper).mode & 0o777) !== 0o644 ||
        [appOutDir, resourceRoot, helperRoot].some(directory => (fs.statSync(directory).mode & 0o777) !== 0o755)) {
      throw new Error("Compute Relay's protected Linux helper has unsafe package permissions.");
    }
  },
};
