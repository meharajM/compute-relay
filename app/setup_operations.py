"""Local, reviewed setup operations. Privileged changes stay in the fixed helper."""

import secrets
import subprocess
import threading
import time


class SetupOperations:
    def __init__(self):
        self.lock = threading.Lock()
        self.review = None
        self.operation = None

    def plan(self, role, inspect):
        with self.lock:
            if self.operation and self.operation["state"] in ("applying", "verifying", "canceling"):
                return {"state": "busy", "reason": "Setup is already running.", "id": self.operation["id"]}
        plan = inspect(role)
        token = secrets.token_urlsafe(24)
        with self.lock:
            if self.operation and self.operation["state"] in ("applying", "verifying", "canceling"):
                return {"state": "busy", "reason": "Setup is already running.", "id": self.operation["id"]}
            self.review = (token, role, time.monotonic() + 300, plan)
        return {**plan, "review": token}

    def start(self, token, role, inspect, apply):
        with self.lock:
            if self.operation and self.operation["state"] in ("applying", "verifying", "canceling"):
                raise ValueError("Setup is already running.")
            if not self.review or not isinstance(token, str) or not secrets.compare_digest(self.review[0], token):
                raise ValueError("Review setup again before continuing.")
            _, expected_role, deadline, plan = self.review
            if expected_role != role or time.monotonic() > deadline or plan["state"] == "blocked":
                raise ValueError("Setup changed or expired. Review it again.")
            self.review = None
            identifier = secrets.token_urlsafe(24)
            operation = {"id": identifier, "state": "applying", "message": "Applying reviewed setup."}
            self.operation = operation

        def run():
            try:
                current = inspect(role)
                with self.lock:
                    canceled = operation["state"] == "canceling"
                    if not canceled and current == plan:
                        operation["message"] = "Applying changes. An active system transaction may finish first."
                if current != plan:
                    ok, message = False, "Setup changed. Review the new changes before continuing."
                elif canceled:
                    ok, message = False, "Setup canceled before changes began."
                else:
                    ok, message = apply(plan)
                with self.lock:
                    operation["state"] = "verifying"
                    operation["message"] = "Checking the resulting setup."
                result = inspect(role)
                if ok and result.get("state") != "ready":
                    ok, message = False, "Changes completed, but readiness could not be verified. Review setup again."
                with self.lock:
                    operation.update(state="done" if ok else "failed", message=message, result=result)
            except (OSError, RuntimeError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
                with self.lock:
                    operation.update(state="failed", message="Setup could not complete. Check setup and retry.")
        threading.Thread(target=run, daemon=True).start()
        return {"id": identifier, "state": "applying"}

    def status(self, identifier, cancel=False):
        with self.lock:
            if not self.operation or not isinstance(identifier, str) or not secrets.compare_digest(self.operation["id"], identifier):
                raise ValueError("Setup operation is unavailable. Check setup again.")
            if cancel and self.operation["state"] == "applying":
                self.operation.update(state="canceling", message="Cancellation requested. An active system transaction may finish first.")
            return dict(self.operation)


operations = SetupOperations()
