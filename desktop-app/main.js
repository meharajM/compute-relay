const { app, autoUpdater, BrowserWindow, dialog, ipcMain } = require("electron");
const { spawn } = require("child_process");
const crypto = require("crypto");
const fs = require("fs");
const path = require("path");
const { buildIdentity, installedBuildIdentity } = require("./build-identity");
const { reusableBackendPort } = require("./backend-lifecycle");

let backend = null;
let mainWindow = null;
let backendPort = null;
let backendToken = null;
let startupError = "";
let stderrTail = "";
let starting = null;
const linuxUpdate = process.platform === "linux" && process.arch === "x64" &&
  process.resourcesPath === "/opt/Compute Relay/resources";
const macUpdate = process.platform === "darwin" && process.arch === "arm64";
const updatesSupported = app.isPackaged && (linuxUpdate || macUpdate);
let update = { phase: updatesSupported ? "idle" : "unsupported", message: "" };

const runningBuild = linuxUpdate
  ? buildIdentity(app.getVersion(), require("./package.json").computeRelayBuildCommit)
  : null;
let promptedBuildIdentity = "";
let checkingInstalledBuild = false;

async function checkInstalledBuild() {
  if (!linuxUpdate || !runningBuild || !mainWindow || mainWindow.isDestroyed() || checkingInstalledBuild ||
      ["installing", "restarting"].includes(update.phase)) return;
  const installedBuild = installedBuildIdentity(process.resourcesPath, require("original-fs"));
  if (!installedBuild || installedBuild.identity === runningBuild.identity) return;
  mainWindow.setTitle("Compute Relay — restart required");
  if (promptedBuildIdentity === installedBuild.identity) return;
  promptedBuildIdentity = installedBuild.identity;
  checkingInstalledBuild = true;
  try {
    const { response } = await dialog.showMessageBox(mainWindow, {
      type: "info",
      title: "Compute Relay was updated",
      message: "A new Compute Relay build is installed on this computer.",
      detail: `This window is running ${runningBuild.version} (${runningBuild.commit.slice(0, 12)}); the installed build is ${installedBuild.version} (${installedBuild.commit.slice(0, 12)}). Relaunch Compute Relay to load the installed version and keep Worker controls in sync.`,
      buttons: ["Relaunch now", "Later"],
      defaultId: 0,
      cancelId: 1,
      noLink: true,
    });
    if (response === 0) {
      try {
        relaunchLinuxApp();
      } catch (error) {
        dialog.showErrorBox("Could not relaunch Compute Relay", `${error.message}\nQuit and reopen Compute Relay from the application menu.`);
      }
    }
  } catch {
    // A closing window will be checked again by the next app launch.
  } finally {
    checkingInstalledBuild = false;
  }
}

if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on("second-instance", () => {
    if (!mainWindow) return createWindow();
    if (mainWindow.isMinimized()) mainWindow.restore();
    mainWindow.show();
    mainWindow.focus();
  });

  app.whenReady().then(() => {
    createWindow();
    if (linuxUpdate) {
      const timer = setInterval(() => { checkInstalledBuild(); }, 5000);
      timer.unref();
    }
  });
  app.on("activate", () => {
    if (!mainWindow) createWindow();
  });
  app.on("before-quit", (event) => {
    if (linuxUpdate && update.phase === "installing") {
      event.preventDefault();
      return;
    }
    app.isQuitting = true;
    stopBackend();
  });
  app.on("window-all-closed", () => {
    // The backend stays available while the app is closed to its window.
  });
}

ipcMain.handle("compute-relay:retry", async () => {
  stopBackend();
  try {
    const port = await startBackend();
    await loadRelayDocument(port);
    return { ok: true };
  } catch (error) {
    startupError = error.message;
    await showStartupError(error);
    return { ok: false };
  }
});

const API_ROUTES = new Map([
  ["GET /api/state", true], ["GET /api/workers", true], ["GET /api/status", true],
  ["GET /api/worker-credentials", true], ["GET /api/pair/requests", true], ["GET /api/pair/review-code", true],
  ["GET /api/host-identity", true], ["GET /api/setup/check", true],
  ["GET /api/integrations/status", true],
  ["GET /api/setup/plan", true], ["POST /api/setup/start", true],
  ["POST /api/setup/status", true], ["POST /api/setup/cancel", true],
  ["GET /api/worker-runtime/offer", true], ["POST /api/worker-runtime/install", true],
  ["POST /api/worker-runtime/status", true], ["POST /api/worker-runtime/cancel", true],
  ["GET /api/processes", true], ["GET /api/tasks", true], ["GET /api/gpu", true], ["GET /api/local-models", true],
  ["GET /api/worker-models", true],
  ["POST /api/mode", true], ["POST /api/role/stop", true],
  ["POST /api/connect", true], ["POST /api/pair/prepare", true], ["POST /api/pair/request", true], ["POST /api/pair/share-start", true],
  ["POST /api/pair/fetch-host-key", true], ["POST /api/pair/inspect-host-key", true],
  ["POST /api/pair/review", true], ["POST /api/pair/approve", true], ["POST /api/pair/verify", true],
  ["POST /api/doctor", true], ["POST /api/integrate", true],
  ["POST /api/worker-credentials/enroll", true], ["POST /api/worker-credentials/revoke", true],
  ["POST /api/worker-credentials/inference", true],
  ["POST /api/local-agent", true], ["POST /api/worker-runtime/open", true],
]);

function authorizeRelayDocument(event) {
  const pageUrl = `http://127.0.0.1:${backendPort}/`;
  if (!mainWindow || event.sender !== mainWindow.webContents ||
      event.senderFrame?.url !== pageUrl || mainWindow.webContents.getURL() !== pageUrl) {
    throw new Error("This app request is not authorized.");
  }
}

async function requestBackend(route, method, body) {
  const response = await fetch(`http://127.0.0.1:${backendPort}${route}`, {
    method,
    headers: { "X-Compute-Relay-Token": backendToken, ...(method === "POST" ? { "Content-Type": "application/json" } : {}) },
    ...(method === "POST" ? { body } : {}),
  });
  return { ok: response.ok, status: response.status, body: await response.json() };
}

ipcMain.handle("compute-relay:api", async (event, request) => {
  authorizeRelayDocument(event);
  const method = request?.method === "POST" ? "POST" : "GET";
  const route = typeof request?.path === "string" ? request.path : "";
  if (!API_ROUTES.has(`${method} ${route}`)) throw new Error("This app action is not available.");
  if (method === "POST" && (typeof request.body !== "string" || Buffer.byteLength(request.body) > 65536)) {
    throw new Error("This app request is invalid or too large.");
  }
  return requestBackend(route, method, request.body);
});

function updateFailed(error) {
  update = { phase: "error", message: error.message };
}

function relaunchLinuxApp() {
  const executable = path.join(path.dirname(process.resourcesPath), "compute-relay-desktop");
  fs.accessSync(executable, fs.constants.X_OK);
  app.relaunch({ execPath: executable });
  app.quit();
}

if (updatesSupported && macUpdate) {
  autoUpdater.on("error", updateFailed);
  autoUpdater.on("update-not-available", () => {
    update = { phase: "idle", message: "Compute Relay is up to date." };
  });
  autoUpdater.on("update-downloaded", () => {
    update.message = "Installing update and reopening Compute Relay…";
    try {
      autoUpdater.quitAndInstall();
    } catch (error) {
      updateFailed(error);
    }
  });
}

async function checkForDesktopUpdate() {
  const { ok, body } = await requestBackend("/api/update/check", "GET");
  if (!ok) throw new Error(body.error);
  update = body.version
    ? { phase: "available", message: `Compute Relay ${body.version} is available.` }
    : { phase: "idle", message: "Compute Relay is up to date." };
}

async function installDesktopUpdate() {
  if (macUpdate) {
    autoUpdater.setFeedURL({ url: `http://127.0.0.1:${backendPort}/api/update/mac-feed` });
    autoUpdater.checkForUpdates();
    return;
  }
  const { ok, body } = await requestBackend("/api/update/install", "POST", "{}");
  if (!ok) throw new Error(body.message || body.error);
  update = { phase: "restarting", message: "Reopening Compute Relay…" };
  if (body.message) {
    await dialog.showMessageBox({ type: "warning", title: "Compute Relay update", message: body.message });
  }
  relaunchLinuxApp();
}

ipcMain.handle("compute-relay:update", (event, action) => {
  authorizeRelayDocument(event);
  if (!updatesSupported || ["checking", "installing", "restarting"].includes(update.phase)) return update;
  if (action === "check") {
    update = { phase: "checking", message: "Checking for updates…" };
    checkForDesktopUpdate().catch(updateFailed);
  } else if (action === "install" && update.phase === "available") {
    update = {
      phase: "installing",
      message: linuxUpdate
        ? "Approve the system prompt to download and install the update. An active Worker will restart."
        : "Downloading the update. Compute Relay will reopen after installation.",
    };
    installDesktopUpdate().catch(updateFailed);
  }
  return update;
});

function loadRelayDocument(port) {
  return mainWindow.loadURL(`http://127.0.0.1:${port}/`, {
    extraHeaders: `X-Compute-Relay-Token: ${backendToken}\r\n`,
  });
}

function getRelayRoot() {
  return app.isPackaged
    ? path.join(process.resourcesPath, "relay")
    : path.resolve(__dirname, "..");
}

function getPythonBin() {
  if (!app.isPackaged) {
    return process.env.COMPUTE_RELAY_PYTHON || "python3";
  }
  const bundled = process.platform === "win32"
    ? path.join(getRelayRoot(), "runtime", "python.exe")
    : path.join(getRelayRoot(), "runtime", "bin", "python3");
  if (!fs.existsSync(bundled)) {
    throw new Error("The installed Python runtime is missing. Reinstall Compute Relay to restore the app runtime.");
  }
  return bundled;
}

function startBackend() {
  if (starting) return starting;
  const runningPort = reusableBackendPort(backend, backendPort);
  if (runningPort) return Promise.resolve(runningPort);
  starting = new Promise((resolve, reject) => {
    const relayRoot = getRelayRoot();
    const script = path.join(relayRoot, "app", "relay_app.py");
    const token = crypto.randomBytes(32).toString("hex");
    backendToken = token;
    const child = spawn(getPythonBin(), [script, "--port", "0", "--no-browser"], {
      cwd: relayRoot,
      env: {
        ...process.env,
        PYTHONDONTWRITEBYTECODE: "1",
        COMPUTE_RELAY_SESSION_TOKEN: token,
        COMPUTE_RELAY_APP_VERSION: app.getVersion(),
        COMPUTE_RELAY_PARENT_PID: String(process.pid),
      },
      stdio: ["ignore", "pipe", "pipe"],
      windowsHide: true,
    });
    backend = child;
    let stdoutBuffer = "";
    let settled = false;
    const finish = (error, port) => {
      if (settled) return;
      settled = true;
      clearTimeout(timeout);
      starting = null;
      if (error) reject(error);
      else {
        backendPort = port;
        resolve(port);
      }
    };
    const timeout = setTimeout(() => {
      child.kill();
      finish(new Error(`The local service did not become ready. ${stderrTail}`.trim()));
    }, 15000);

    child.once("error", (error) => finish(new Error(`Could not start Compute Relay: ${error.message}`)));
    child.once("close", (code, signal) => {
      if (!settled) finish(new Error(`The local service exited before it was ready (${signal || code}). ${stderrTail}`.trim()));
      else if (child === backend && !app.isQuitting) {
        backend = null;
        backendPort = null;
        startupError = `The local service stopped unexpectedly (${signal || code}).`;
        if (mainWindow && !mainWindow.isDestroyed()) showStartupError(new Error(startupError));
      }
    });
    child.stdout.on("data", (chunk) => {
      stdoutBuffer += chunk.toString("utf8");
      const lines = stdoutBuffer.split(/\r?\n/);
      stdoutBuffer = lines.pop() || "";
      for (const line of lines) {
        if (!line.startsWith("COMPUTE_RELAY_READY=")) continue;
        try {
          const { port } = JSON.parse(line.slice("COMPUTE_RELAY_READY=".length));
          if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error("Invalid local service port");
          finish(null, port);
        } catch (error) {
          finish(new Error(`The local service sent an invalid ready response: ${error.message}`));
        }
      }
    });
    child.stderr.on("data", (chunk) => {
      stderrTail = (stderrTail + chunk.toString("utf8")).slice(-4000);
    });
  });
  return starting;
}

function stopBackend() {
  if (backend && !backend.killed) backend.kill();
  backend = null;
  backendPort = null;
  backendToken = null;
  starting = null;
}

async function createWindow() {
  if (mainWindow && !mainWindow.isDestroyed()) return;
  mainWindow = new BrowserWindow({
    width: 1040,
    height: 760,
    minWidth: 720,
    minHeight: 600,
    title: "Compute Relay",
    backgroundColor: "#f5f4ef",
    show: false,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true,
      webSecurity: true,
    },
  });
  mainWindow.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  mainWindow.webContents.on("will-navigate", (event, url) => {
    const isErrorPage = url.startsWith("data:text/html;charset=utf-8,");
    if (!isErrorPage && url !== `http://127.0.0.1:${backendPort}/`) event.preventDefault();
  });
  mainWindow.on("closed", () => { mainWindow = null; });
  mainWindow.on("focus", () => { checkInstalledBuild(); });

  try {
    const port = await startBackend();
    await loadRelayDocument(port);
  } catch (error) {
    startupError = error.message;
    await showStartupError(error);
  }
  if (mainWindow && !mainWindow.isDestroyed()) mainWindow.show();
}

async function showStartupError(error) {
  if (!mainWindow || mainWindow.isDestroyed()) return;
  const message = String(error.message || error).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;",
  })[character]);
  const page = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Compute Relay needs attention</title><style>body{margin:0;background:#f5f4ef;color:#232721;font:16px -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}.card{max-width:520px;margin:15vh auto;padding:36px;background:#fff;border:1px solid #deded5;border-radius:18px;box-shadow:0 12px 34px #26302012}h1{font-size:24px;margin:0 0 12px}p{line-height:1.55;color:#62685e}button{font:inherit;font-weight:600;color:#fff;background:#315e49;border:0;border-radius:10px;padding:11px 18px;cursor:pointer}button:focus-visible{outline:3px solid #7e9e89;outline-offset:3px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}</style><main class="card"><h1>Compute Relay needs attention</h1><p>The local app service did not start. Your configuration is unchanged.</p><pre>${message}</pre><button onclick="window.computeRelay.retry()">Retry</button></main></html>`;
  await mainWindow.loadURL(`data:text/html;charset=utf-8,${encodeURIComponent(page)}`);
}
