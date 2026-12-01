const { app, BrowserWindow } = require("electron");
const { spawn } = require("child_process");
const path = require("path");
const http = require("http");

const PORT = 8766;
let pyProc = null;
let mainWindow = null;

function getRelayRoot() {
  if (app.isPackaged) {
    return path.join(process.resourcesPath, "relay");
  }
  return path.resolve(__dirname, "..");
}

function startBackend() {
  const relayRoot = getRelayRoot();
  const script = path.join(relayRoot, "app", "relay_app.py");
  const pythonBin = process.platform === "win32" ? "python" : "python3";
  pyProc = spawn(pythonBin, [script, "--port", String(PORT), "--no-browser"], {
    cwd: relayRoot,
    stdio: "ignore",
  });
}

function waitForServer(url, retries = 30) {
  return new Promise((resolve, reject) => {
    const attempt = (left) => {
      http
        .get(url, () => resolve())
        .on("error", () => {
          if (left <= 0) return reject(new Error("Backend did not start"));
          setTimeout(() => attempt(left - 1), 250);
        });
    };
    attempt(retries);
  });
}

async function createWindow() {
  startBackend();
  const url = `http://127.0.0.1:${PORT}`;
  try {
    await waitForServer(url);
  } catch (_) {}

  mainWindow = new BrowserWindow({
    width: 1040,
    height: 760,
    title: "Compute Relay",
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
    },
  });
  mainWindow.loadURL(url);
}

app.whenReady().then(createWindow);

app.on("window-all-closed", () => {
  if (pyProc) {
    pyProc.kill();
    pyProc = null;
  }
  app.quit();
});

app.on("before-quit", () => {
  if (pyProc) {
    pyProc.kill();
    pyProc = null;
  }
});
