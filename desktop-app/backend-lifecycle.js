function reusableBackendPort(child, port) {
  if (!child || child.exitCode !== null || child.signalCode !== null) return null;
  if (!Number.isInteger(port) || port < 1 || port > 65535) return null;
  return port;
}

module.exports = { reusableBackendPort };
