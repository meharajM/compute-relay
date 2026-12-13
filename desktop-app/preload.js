const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("computeRelay", {
  request: (path, options) => ipcRenderer.invoke("compute-relay:api", {
    path,
    method: options?.method,
    body: options?.body,
  }),
  retry: () => ipcRenderer.invoke("compute-relay:retry"),
  update: (action) => ipcRenderer.invoke("compute-relay:update", action),
});
