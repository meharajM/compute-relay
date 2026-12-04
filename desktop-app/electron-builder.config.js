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

module.exports = {
  ...require("./package.json").build,
  afterPack: async ({ appOutDir, electronPlatformName }) => {
    if (electronPlatformName !== "linux") return;

    const resourceRoot = path.join(appOutDir, "resources");
    const helperRoot = path.join(resourceRoot, "relay");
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
