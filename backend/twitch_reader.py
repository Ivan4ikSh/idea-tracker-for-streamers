import random
import re
import socket
import threading
import time
from logger import log_event


def parse_twitch_channel(raw: str) -> str | None:
    s = raw.strip()
    if not s:
        return None
    # Support full URLs like https://www.twitch.tv/channelname or twitch.tv/channelname/chat
    m = re.search(r"(?:twitch\.tv/)([a-zA-Z0-9_]{2,30})", s, re.IGNORECASE)
    if m:
        return m.group(1).lower()
    # Or plain channel name (optional leading # or @)
    s = s.lstrip("#@").strip().lower()
    if re.fullmatch(r"[a-z0-9_]{2,30}", s):
        return s
    return None


def _parse_irc_tags(tag_str: str) -> dict:
    tags = {}
    for part in tag_str.split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            tags[k] = v
    return tags


def _role_from_badges(badges: str) -> str:
    if not badges:
        return "VIEWER"
    b = badges.lower()
    if "broadcaster/" in b or "moderator/" in b:
        return "MOD"
    if "vip/" in b:
        return "VIP"
    if "subscriber/" in b or "founder/" in b:
        return "SUB"
    if "premium/" in b:
        return "PRIME"
    return "VIEWER"


class TwitchChannelWorker:
    """Connects anonymously (read-only, no API key / no OAuth) to a Twitch channel via IRC."""

    def __init__(self, channel: str, on_message):
        self.channel = channel.lower()
        self.on_message = on_message
        self.status = "connecting"  # connecting | connected | error | stopped
        self.error = ""
        self.messages_received = 0
        self._stop_event = threading.Event()
        self._sock = None
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self._thread.start()

    def stop(self):
        self._stop_event.set()
        self.status = "stopped"
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass

    def _run(self):
        log_event("TWITCH", f"Запуск подключения к каналу #{self.channel}")
        while not self._stop_event.is_set():
            self.status = "connecting"
            self.error = ""
            try:
                sock = socket.create_connection(("irc.chat.twitch.tv", 6667), timeout=10)
                sock.settimeout(2.0)
                self._sock = sock

                nick = f"justinfan{random.randint(10000, 99999)}"
                sock.sendall(b"CAP REQ :twitch.tv/tags\r\n")
                sock.sendall(b"PASS SCHMOOPIIE\r\n")
                sock.sendall(f"NICK {nick}\r\n".encode("utf-8"))
                sock.sendall(f"JOIN #{self.channel}\r\n".encode("utf-8"))

                buf = ""
                while not self._stop_event.is_set():
                    try:
                        chunk = sock.recv(4096)
                        if not chunk:
                            log_event("TWITCH", f"Соединение с #{self.channel} закрыто сервером, переподключение...", level="WARN")
                            break
                        buf += chunk.decode("utf-8", errors="ignore")
                    except socket.timeout:
                        continue

                    while "\r\n" in buf:
                        line, buf = buf.split("\r\n", 1)
                        if not line:
                            continue
                        if line.startswith("PING"):
                            sock.sendall(line.replace("PING", "PONG", 1).encode("utf-8") + b"\r\n")
                            continue
                        if f"JOIN #{self.channel}" in line or " 366 " in line:
                            if self.status != "connected":
                                self.status = "connected"
                                log_event("TWITCH", f"Успешно подключён к чату #{self.channel}")
                            continue
                        if " PRIVMSG #" in line:
                            if self.status != "connected":
                                self.status = "connected"
                                log_event("TWITCH", f"Подключён к чату #{self.channel}")
                            self._handle_privmsg(line)
            except Exception as exc:
                if not self._stop_event.is_set():
                    self.status = "error"
                    self.error = str(exc)
                    log_event("TWITCH", f"Ошибка подключения к #{self.channel}: {exc}", level="ERROR")
            finally:
                if self._sock:
                    try:
                        self._sock.close()
                    except Exception:
                        pass
                    self._sock = None

            if not self._stop_event.is_set():
                time.sleep(3.0)

    def _handle_privmsg(self, line: str):
        tags = {}
        rest = line
        if rest.startswith("@"):
            tag_part, rest = rest[1:].split(" ", 1)
            tags = _parse_irc_tags(tag_part)

        m = re.match(r":([^!]+)![^\s]+\s+PRIVMSG\s+#[^\s]+\s+:(.*)", rest)
        if not m:
            return
        raw_user, text = m.group(1), m.group(2).strip()
        if not text:
            return

        author = tags.get("display-name") or raw_user
        color = tags.get("color") or "#A970FF"
        role = _role_from_badges(tags.get("badges", ""))

        self.messages_received += 1
        self.on_message(author, role, color, text)


class TwitchManager:
    def __init__(self, store):
        self.store = store
        self._workers: dict[str, TwitchChannelWorker] = {}
        self._lock = threading.Lock()

    def set_channel(self, raw_url: str) -> tuple[bool, str]:
        channel = parse_twitch_channel(raw_url)
        if not channel:
            return False, "Некорректная ссылка или имя канала Twitch"
        with self._lock:
            # Already connected to this exact channel
            if channel in self._workers and len(self._workers) == 1:
                return True, channel
            old_workers = list(self._workers.values())
            self._workers.clear()
            worker = TwitchChannelWorker(channel, self._on_msg)
            self._workers[channel] = worker
            worker.start()
        for w in old_workers:
            w.stop()
        return True, channel

    def add_channel(self, raw_url: str) -> tuple[bool, str]:
        return self.set_channel(raw_url)

    def remove_channel(self, channel: str) -> bool:
        ch = channel.strip().lower()
        with self._lock:
            worker = self._workers.pop(ch, None)
        if worker:
            worker.stop()
            return True
        return False

    def stop_all(self):
        with self._lock:
            workers = list(self._workers.values())
            self._workers.clear()
        for w in workers:
            w.stop()

    def list_channels(self) -> list[dict]:
        with self._lock:
            return [
                {
                    "channel": ch,
                    "url": f"https://twitch.tv/{ch}",
                    "status": w.status,
                    "error": w.error,
                    "messages": w.messages_received,
                }
                for ch, w in self._workers.items()
            ]

    def _on_msg(self, author: str, role: str, color: str, text: str):
        self.store.process_message(author, role, color, text)
