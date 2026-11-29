#!/usr/bin/env python3
"""Bounded AT-SPI desktop inspection and actions for an SSH user."""
import base64
import json
import os
import sys

os.environ.setdefault("DBUS_SESSION_BUS_ADDRESS", f"unix:path=/run/user/{os.getuid()}/bus")
os.environ.setdefault("DISPLAY", ":0")

MAX_REQUEST_BYTES = 65536
MAX_IMAGE_BYTES = 650000


def integer(value, name, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an integer from {minimum} to {maximum}")
    return value


def string(value, name, maximum=512):
    if not isinstance(value, str) or len(value) > maximum or "\x00" in value:
        raise ValueError(f"{name} must be text of at most {maximum} characters")
    return value


def action_names(node):
    try:
        action = node.queryAction()
        return [action.getName(i) for i in range(min(action.nActions, 32))]
    except (NotImplementedError, AttributeError):
        return []


def describe(node, path):
    result = {
        "path": path,
        "role": node.getRoleName(),
        "name": node.name or "",
        "actions": action_names(node),
    }
    try:
        bounds = node.queryComponent().getExtents(0)
        result["bounds"] = [bounds.x, bounds.y, bounds.width, bounds.height]
    except (NotImplementedError, AttributeError):
        pass
    return result


def applications(desktop):
    result = []
    for index in range(min(desktop.childCount, 300)):
        try:
            app = desktop.getChildAtIndex(index)
            result.append({"pid": app.get_process_id(), "name": app.name or ""})
        except Exception:
            continue
    return result


def target_app(desktop, pid):
    pid = integer(pid, "pid", 1, 2147483647)
    matches = []
    for index in range(min(desktop.childCount, 300)):
        try:
            app = desktop.getChildAtIndex(index)
            if app.get_process_id() == pid:
                matches.append(app)
        except Exception:
            continue
    if len(matches) != 1:
        raise ValueError("pid must identify exactly one accessible application")
    return matches[0]


def target_node(app, path):
    if not isinstance(path, list) or len(path) > 12:
        raise ValueError("path must be a list of at most 12 child indexes")
    node = app
    for index in path:
        integer(index, "path index", 0, 10000)
        if index >= node.childCount:
            raise ValueError("target path is no longer present; request a fresh tree")
        node = node.getChildAtIndex(index)
    return node


def tree(app, depth, limit):
    depth = integer(depth, "max_depth", 0, 10)
    limit = integer(limit, "max_nodes", 1, 500)
    output = []
    pending = [(app, [])]
    truncated = False
    while pending and len(output) < limit:
        node, path = pending.pop()
        try:
            output.append(describe(node, path))
            children = node.childCount
            available = max(0, limit - len(output) - len(pending))
            count = min(children, available) if len(path) < depth else 0
            if count < children:
                truncated = True
            pending.extend((node.getChildAtIndex(i), path + [i]) for i in reversed(range(count)))
        except Exception as error:
            output.append({"path": path, "error": str(error)[:256]})
    return {"nodes": output[:limit], "truncated": truncated or bool(pending)}


def screenshot(width):
    import gi
    gi.require_version("Gdk", "3.0")
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import Gdk, GdkPixbuf
    width = integer(width, "max_width", 256, 1600)
    root = Gdk.get_default_root_window()
    if root is None:
        raise ValueError("Cannot open the requested X11 display")
    source_width, source_height = root.get_width(), root.get_height()
    pixbuf = Gdk.pixbuf_get_from_window(root, 0, 0, source_width, source_height)
    if pixbuf is None:
        raise ValueError("Could not capture the X11 display")
    if source_width > width:
        height = max(1, round(source_height * width / source_width))
        pixbuf = pixbuf.scale_simple(width, height, GdkPixbuf.InterpType.BILINEAR)
    ok, data = pixbuf.save_to_bufferv("jpeg", ["quality"], ["60"])
    if not ok or len(data) > MAX_IMAGE_BYTES:
        raise ValueError("Screenshot is too large; retry with a smaller max_width")
    return {
        "mime_type": "image/jpeg",
        "width": pixbuf.get_width(),
        "height": pixbuf.get_height(),
        "data": base64.b64encode(data).decode("ascii"),
    }


def handle(request, desktop):
    if not isinstance(request, dict):
        raise ValueError("request must be a JSON object")
    op = request.get("op")
    if op == "applications":
        return {"applications": applications(desktop)}
    if op == "screenshot":
        return {"screenshot": screenshot(request.get("max_width", 960))}
    app = target_app(desktop, request.get("pid"))
    if op == "tree":
        return tree(app, request.get("max_depth", 5), request.get("max_nodes", 150))
    if op not in ("action", "set_text", "read_text"):
        raise ValueError("unsupported operation")
    node = target_node(app, request.get("path"))
    expected_name = string(request.get("expected_name"), "expected_name")
    expected_role = string(request.get("expected_role"), "expected_role", 128)
    if (node.name or "") != expected_name or node.getRoleName() != expected_role:
        raise ValueError("target identity changed; request a fresh tree")
    if op in ("set_text", "read_text") and expected_role == "password text":
        raise ValueError("password fields must be handled by the user")
    if op == "read_text":
        iface = node.queryText()
        total = iface.characterCount
        return {"text": iface.getText(0, min(total, 16384)), "truncated": total > 16384}
    if op == "set_text":
        text = string(request.get("text"), "text", 8192)
        if not node.queryEditableText().setTextContents(text):
            raise ValueError("target did not accept text")
        return {"updated": True}
    action = string(request.get("action"), "action", 128)
    iface = node.queryAction()
    names = action_names(node)
    if action not in names:
        raise ValueError("target does not expose the requested action")
    if not iface.doAction(names.index(action)):
        raise ValueError("target did not perform the requested action")
    return {"performed": action}


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_REQUEST_BYTES + 1)
        if len(raw) > MAX_REQUEST_BYTES:
            raise ValueError("request exceeds 64 KiB")
        request = json.loads(raw)
        import pyatspi
        result = handle(request, pyatspi.Registry.getDesktop(0))
        print(json.dumps({"ok": True, **result}, ensure_ascii=False))
        return 0
    except Exception as error:
        print(json.dumps({"ok": False, "error": str(error)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
