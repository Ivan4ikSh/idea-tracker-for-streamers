import json
import mimetypes
import os
import sys
import threading
import traceback
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_DIR = os.path.join(BASE_DIR, "backend")
WEB_DIR = os.path.join(BASE_DIR, "web")
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from analyzer import IdeaStore
from emulator import ChatEmulator
from logger import LOG_FILE, clear_logs, get_logs, log_event
from twitch_reader import TwitchManager

DEFAULT_PALETTE = {
    "base_color": "#9146FF",
    "rules": [
        {"threshold": 10, "color": "#F04747"},
        {"threshold": 5, "color": "#00D68F"},
    ],
}

SETTINGS = {
    "test_mode": False,
    "hide_links": False,
    "view_mode": "simple",  # simple (default) | detailed
    "group_by_color": False,
    "trigger_word": "!idea",
    "tutorial_seen": False,
    "palette": {
        "base_color": DEFAULT_PALETTE["base_color"],
        "rules": [dict(r) for r in DEFAULT_PALETTE["rules"]],
    },
}

BANNED_USERS: set[str] = set()


class WorkspaceRouter:
    """Manages multiple project boards and routes incoming chat messages to the active board."""

    def __init__(self):
        self._lock = threading.Lock()
        self.boards: list[dict] = []
        self.active_board_id: str = ""
        self._ensure_default_board()

    def _ensure_default_board(self):
        if not self.boards:
            b = self._make_board("Мой проект")
            self.boards.append(b)
            self.active_board_id = b["id"]

    def _make_board(self, name: str, board_id: str | None = None) -> dict:
        return {
            "id": board_id or str(uuid.uuid4())[:8],
            "name": name.strip() or "Новый проект",
            "store": IdeaStore(
                get_banned_fn=lambda: BANNED_USERS,
                get_trigger_fn=lambda: SETTINGS["trigger_word"],
            ),
        }

    def get_active_board(self) -> dict:
        with self._lock:
            for b in self.boards:
                if b["id"] == self.active_board_id:
                    return b
            self._ensure_default_board()
            return self.boards[0]

    def process_message(self, author: str, role: str, color: str, text: str) -> dict:
        board = self.get_active_board()
        return board["store"].process_message(author, role, color, text)

    def create_board(self, name: str) -> dict:
        with self._lock:
            b = self._make_board(name)
            self.boards.append(b)
            self.active_board_id = b["id"]
            return {"id": b["id"], "name": b["name"]}

    def rename_board(self, board_id: str, new_name: str) -> bool:
        clean = new_name.strip()
        if not clean:
            return False
        with self._lock:
            for b in self.boards:
                if b["id"] == board_id:
                    b["name"] = clean
                    return True
        return False

    def delete_board(self, board_id: str) -> bool:
        with self._lock:
            if len(self.boards) <= 1:
                return False
            idx = next((i for i, b in enumerate(self.boards) if b["id"] == board_id), None)
            if idx is None:
                return False
            self.boards.pop(idx)
            if self.active_board_id == board_id:
                self.active_board_id = self.boards[max(0, idx - 1)]["id"]
            return True

    def select_board(self, board_id: str) -> bool:
        with self._lock:
            if any(b["id"] == board_id for b in self.boards):
                self.active_board_id = board_id
                return True
        return False

    def load_boards_meta(self, boards_meta: list[dict], active_id: str | None):
        if not boards_meta:
            return
        with self._lock:
            self.boards = []
            for item in boards_meta:
                bid = str(item.get("id", "")).strip() or str(uuid.uuid4())[:8]
                name = str(item.get("name", "")).strip() or "Проект"
                self.boards.append(self._make_board(name, bid))
            self._ensure_default_board()
            if active_id and any(b["id"] == active_id for b in self.boards):
                self.active_board_id = active_id
            else:
                self.active_board_id = self.boards[0]["id"]

    def list_boards_summary(self) -> list[dict]:
        with self._lock:
            return [
                {
                    "id": b["id"],
                    "name": b["name"],
                    "inbox_count": sum(1 for i in b["store"].ideas if i["status"] == "inbox"),
                    "in_progress_count": sum(1 for i in b["store"].ideas if i["status"] == "in_progress"),
                    "total_ideas": len(b["store"].ideas),
                }
                for b in self.boards
            ]


WORKSPACE = WorkspaceRouter()
EMULATOR = ChatEmulator(WORKSPACE)
TWITCH = TwitchManager(WORKSPACE)
SERVER_REF = None


def _sanitize_palette(pal: dict) -> dict:
    base_color = str(pal.get("base_color", DEFAULT_PALETTE["base_color"])).strip() or "#9146FF"
    raw_rules = pal.get("rules", [])
    clean_rules = []
    if isinstance(raw_rules, list):
        for r in raw_rules[:8]:
            if isinstance(r, dict):
                try:
                    thr = max(1, min(9999, int(r.get("threshold", 1))))
                except Exception:
                    continue
                col = str(r.get("color", "#9146FF")).strip() or "#9146FF"
                clean_rules.append({"threshold": thr, "color": col})
    clean_rules.sort(key=lambda x: x["threshold"], reverse=True)
    return {"base_color": base_color, "rules": clean_rules}


def load_config():
    if not os.path.isfile(CONFIG_PATH):
        return
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
        SETTINGS["test_mode"] = bool(data.get("test_mode", False))
        SETTINGS["hide_links"] = bool(data.get("hide_links", False))
        if data.get("view_mode") in ("detailed", "simple"):
            SETTINGS["view_mode"] = data["view_mode"]
        SETTINGS["group_by_color"] = bool(data.get("group_by_color", False))
        trig = str(data.get("trigger_word", "!idea")).strip()
        if trig:
            SETTINGS["trigger_word"] = trig
        SETTINGS["tutorial_seen"] = bool(data.get("tutorial_seen", False))

        pal = data.get("palette")
        if isinstance(pal, dict):
            SETTINGS["palette"] = _sanitize_palette(pal)

        boards_meta = data.get("boards")
        if isinstance(boards_meta, list) and boards_meta:
            WORKSPACE.load_boards_meta(boards_meta, data.get("active_board_id"))

        channels = data.get("channels", [])
        if isinstance(channels, list):
            for ch in channels:
                TWITCH.add_channel(str(ch))

        banned = data.get("banned_users", [])
        if isinstance(banned, list):
            BANNED_USERS.clear()
            for u in banned:
                clean = str(u).strip().lower()
                if clean:
                    BANNED_USERS.add(clean)
    except Exception as exc:
        log_event("ERROR", f"Ошибка чтения config.json: {exc}", level="ERROR")


def save_config():
    try:
        payload = {
            "test_mode": SETTINGS["test_mode"],
            "hide_links": SETTINGS["hide_links"],
            "view_mode": SETTINGS["view_mode"],
            "group_by_color": SETTINGS["group_by_color"],
            "trigger_word": SETTINGS["trigger_word"],
            "tutorial_seen": SETTINGS["tutorial_seen"],
            "palette": SETTINGS["palette"],
            "active_board_id": WORKSPACE.active_board_id,
            "boards": [{"id": b["id"], "name": b["name"]} for b in WORKSPACE.boards],
            "channels": [c["channel"] for c in TWITCH.list_channels()],
            "banned_users": sorted(BANNED_USERS),
        }
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


class SmartStreamHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_json(self, data: dict, status: int = 200):
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def _serve_static(self, path: str):
        rel = "index.html" if path in ("", "/") else path.lstrip("/")
        safe_path = os.path.normpath(os.path.join(WEB_DIR, rel))
        if not safe_path.startswith(os.path.normpath(WEB_DIR)) or not os.path.isfile(safe_path):
            self.send_error(404, "Not Found")
            return
        mime, _ = mimetypes.guess_type(safe_path)
        if not mime:
            mime = "application/octet-stream"
        if mime.startswith("text/") or mime in ("application/javascript", "application/json"):
            mime += "; charset=utf-8"
        with open(safe_path, "rb") as f:
            content = f.read()
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            self._send_json({"ok": True})
            return
        if parsed.path == "/api/logs":
            qs = parse_qs(parsed.query)
            limit = min(500, max(10, int(qs.get("limit", ["200"])[0])))
            category = qs.get("category", ["ALL"])[0]
            self._send_json({"ok": True, "log_file": LOG_FILE, "logs": get_logs(limit=limit, category=category)})
            return
        if parsed.path == "/api/state":
            active = WORKSPACE.get_active_board()
            state = active["store"].serialize()
            state["active_board_id"] = active["id"]
            state["active_board_name"] = active["name"]
            state["boards"] = WORKSPACE.list_boards_summary()
            state["banned_users"] = sorted(BANNED_USERS)
            state["emulator"] = {
                "running": EMULATOR.running,
                "speed": EMULATOR.speed,
            }
            state["settings"] = {
                "test_mode": SETTINGS["test_mode"],
                "hide_links": SETTINGS["hide_links"],
                "view_mode": SETTINGS["view_mode"],
                "group_by_color": SETTINGS["group_by_color"],
                "trigger_word": SETTINGS["trigger_word"],
                "tutorial_seen": SETTINGS["tutorial_seen"],
                "palette": SETTINGS["palette"],
            }
            state["channels"] = TWITCH.list_channels()
            self._send_json(state)
            return
        self._serve_static(parsed.path)

    def do_POST(self):
        parsed = urlparse(self.path)
        body = self._read_json()

        if parsed.path == "/api/chat":
            text = str(body.get("text", "")).strip()
            author = str(body.get("author", "Тест")).strip() or "Тест"
            role = str(body.get("role", "VIP")).upper()
            color = str(body.get("color", "#A970FF"))
            if not text:
                self._send_json({"ok": False, "error": "Пустое сообщение"}, 400)
                return
            entry = WORKSPACE.process_message(author, role, color, text)
            self._send_json({"ok": True, "entry": entry})
            return

        if parsed.path == "/api/ideas/status":
            idea_id = str(body.get("id", ""))
            status = str(body.get("status", ""))
            ok = WORKSPACE.get_active_board()["store"].update_status(idea_id, status)
            self._send_json({"ok": ok}, 200 if ok else 400)
            return

        # Boards CRUD
        if parsed.path == "/api/boards/create":
            name = str(body.get("name", "")).strip() or "Новый проект"
            created = WORKSPACE.create_board(name)
            save_config()
            log_event("BOARD", f"Создана доска «{created['name']}» (#{created['id']})")
            self._send_json({"ok": True, "board": created})
            return

        if parsed.path == "/api/boards/rename":
            bid = str(body.get("id", "")).strip()
            name = str(body.get("name", "")).strip()
            ok = WORKSPACE.rename_board(bid, name)
            if ok:
                save_config()
                log_event("BOARD", f"Доска #{bid} переименована в «{name}»")
            self._send_json({"ok": ok}, 200 if ok else 400)
            return

        if parsed.path == "/api/boards/delete":
            bid = str(body.get("id", "")).strip()
            ok = WORKSPACE.delete_board(bid)
            if ok:
                save_config()
                log_event("BOARD", f"Доска #{bid} удалена")
            self._send_json({"ok": ok}, 200 if ok else 400)
            return

        if parsed.path == "/api/boards/select":
            bid = str(body.get("id", "")).strip()
            ok = WORKSPACE.select_board(bid)
            if ok:
                save_config()
                active = WORKSPACE.get_active_board()
                log_event("BOARD", f"Выбрана доска «{active['name']}» (#{bid})")
            self._send_json({"ok": ok}, 200 if ok else 400)
            return

        # Global Bans (across all projects)
        if parsed.path == "/api/users/ban":
            author = str(body.get("author", "")).strip()
            idea_id = str(body.get("idea_id", "")).strip()
            if idea_id:
                store = WORKSPACE.get_active_board()["store"]
                for idea in store.ideas:
                    if idea["id"] == idea_id:
                        author = idea["author"]
                        store.update_status(idea_id, "rejected")
                        break
            key = author.strip().lower()
            if not key:
                self._send_json({"ok": False}, 400)
                return
            BANNED_USERS.add(key)
            save_config()
            log_event("BAN", f"Пользователь @{author} забанен глобально", details={"idea_id": idea_id or "-"})
            self._send_json({"ok": True, "author": author, "banned_users": sorted(BANNED_USERS)})
            return

        if parsed.path == "/api/users/unban":
            key = str(body.get("author", "")).strip().lower()
            if key in BANNED_USERS:
                BANNED_USERS.remove(key)
                save_config()
                log_event("BAN", f"Пользователь @{key} разбанен")
                self._send_json({"ok": True, "banned_users": sorted(BANNED_USERS)})
            else:
                self._send_json({"ok": False, "banned_users": sorted(BANNED_USERS)}, 400)
            return

        if parsed.path == "/api/settings":
            changed = []
            if "test_mode" in body:
                SETTINGS["test_mode"] = bool(body["test_mode"])
                changed.append(f"test_mode={SETTINGS['test_mode']}")
                if not SETTINGS["test_mode"]:
                    EMULATOR.running = False
            if "hide_links" in body:
                SETTINGS["hide_links"] = bool(body["hide_links"])
                changed.append(f"hide_links={SETTINGS['hide_links']}")
            if body.get("view_mode") in ("detailed", "simple"):
                SETTINGS["view_mode"] = body["view_mode"]
                changed.append(f"view_mode={SETTINGS['view_mode']}")
            if "group_by_color" in body:
                SETTINGS["group_by_color"] = bool(body["group_by_color"])
                changed.append(f"group_by_color={SETTINGS['group_by_color']}")
            if "trigger_word" in body:
                trig = str(body["trigger_word"]).strip()
                if trig:
                    SETTINGS["trigger_word"] = trig
                    changed.append(f"trigger_word={SETTINGS['trigger_word']}")
            if "tutorial_seen" in body:
                SETTINGS["tutorial_seen"] = bool(body["tutorial_seen"])
                changed.append(f"tutorial_seen={SETTINGS['tutorial_seen']}")
            if "palette" in body and isinstance(body["palette"], dict):
                SETTINGS["palette"] = _sanitize_palette(body["palette"])
                changed.append(f"palette_rules={len(SETTINGS['palette']['rules'])}")
            if body.get("reset_palette"):
                SETTINGS["palette"] = {
                    "base_color": DEFAULT_PALETTE["base_color"],
                    "rules": [dict(r) for r in DEFAULT_PALETTE["rules"]],
                }
                changed.append("reset_palette=True")
            save_config()
            if changed:
                log_event("SETTINGS", "Обновлены настройки: " + ", ".join(changed))
            self._send_json({"ok": True, "settings": SETTINGS})
            return

        if parsed.path == "/api/channels/add":
            url = str(body.get("url", "")).strip()
            ok, msg = TWITCH.set_channel(url)
            if ok:
                save_config()
                log_event("TWITCH", f"Подключён канал #{msg}")
                self._send_json({"ok": True, "channel": msg, "channels": TWITCH.list_channels()})
            else:
                log_event("TWITCH", f"Не удалось подключить канал ({url}): {msg}", level="WARN")
                self._send_json({"ok": False, "error": msg}, 400)
            return

        if parsed.path == "/api/channels/remove":
            TWITCH.stop_all()
            save_config()
            log_event("TWITCH", "Канал Twitch отключён")
            self._send_json({"ok": True, "channels": []})
            return

        if parsed.path == "/api/emulator/config":
            if "running" in body:
                EMULATOR.running = bool(body["running"]) and SETTINGS["test_mode"]
            if "speed" in body and body["speed"] in ("slow", "normal", "chaos"):
                EMULATOR.speed = body["speed"]
            log_event("EMULATOR", f"Эмулятор: running={EMULATOR.running}, speed={EMULATOR.speed}")
            self._send_json({
                "ok": True,
                "running": EMULATOR.running,
                "speed": EMULATOR.speed,
            })
            return

        if parsed.path == "/api/emulator/burst":
            count = min(20, max(1, int(body.get("count", 5))))
            log_event("EMULATOR", f"Вброс {count} тестовых сообщений")
            EMULATOR.emit_burst(count)
            self._send_json({"ok": True})
            return

        if parsed.path == "/api/logs/clear":
            clear_logs()
            self._send_json({"ok": True})
            return

        if parsed.path == "/api/reset":
            active = WORKSPACE.get_active_board()
            active["store"].reset()
            EMULATOR.reset_pool()
            log_event("BOARD", f"Очищена доска «{active['name']}»")
            self._send_json({"ok": True})
            return

        if parsed.path == "/api/shutdown":
            log_event("SYSTEM", "Получен запрос на завершение работы сервера")
            self._send_json({"ok": True})
            threading.Thread(target=_shutdown_server, daemon=True).start()
            return

        self.send_error(404, "Unknown API endpoint")


def _shutdown_server():
    EMULATOR.stop()
    TWITCH.stop_all()
    if SERVER_REF is not None:
        SERVER_REF.shutdown()


def main():
    global SERVER_REF
    port = 8765
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass

    load_config()
    SERVER_REF = ThreadingHTTPServer(("127.0.0.1", port), SmartStreamHandler)
    EMULATOR.start()
    log_event(
        "SYSTEM",
        f"SmartStream запущен на http://127.0.0.1:{port}",
        details={
            "view_mode": SETTINGS["view_mode"],
            "boards": len(WORKSPACE.boards),
            "channels": len(TWITCH.list_channels()),
            "banned": len(BANNED_USERS),
        },
    )
    print(f"SmartStream running at http://127.0.0.1:{port}", flush=True)
    try:
        SERVER_REF.serve_forever()
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        log_event("ERROR", f"Необработанная ошибка сервера: {exc}\n{traceback.format_exc()}", level="ERROR")
    finally:
        EMULATOR.stop()
        TWITCH.stop_all()
        SERVER_REF.server_close()
        log_event("SYSTEM", "SmartStream остановлен")


if __name__ == "__main__":
    main()
