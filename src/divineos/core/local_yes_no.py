"""One hard-deadlined ask of the local model, for a gate that cannot wait on it.

A gate that stops a reply may use a model's judgment only if a slow, cold or absent model costs exactly what no
model costs. So ask() answers None past its deadline and on every failure and never raises; the caller reads None
as could-not-look and leaves its own answer as it was. Measured 2026-12-11 on the warm local model: about 0.06 s a
read, 5 to 9 s cold or under load, which is why the deadline is a ceiling and not a suggestion.

The settings are the ones the house already keeps for its local model (model, num_ctx, keep_alive).
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

SETTINGS_PATH = Path.home() / ".divineos-shared" / "qwen_settings.json"
OLLAMA_URL = "http://127.0.0.1:11434/api/generate"


def settings(path: Path = SETTINGS_PATH) -> dict:
    """The model's settings, or an empty dict when the file is missing or unreadable (which makes ask() None)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def ask(
    prompt: str,
    deadline: float = 1.5,
    num_predict: int = 6,
    conf: dict | None = None,
    url: str = OLLAMA_URL,
) -> str | None:
    """The model's short answer, or None: past the deadline, unreachable, unconfigured, or garbled."""
    conf = settings() if conf is None else conf
    try:
        body = json.dumps(
            {
                "model": conf["model"],
                "prompt": prompt,
                "stream": False,
                "keep_alive": conf.get("keep_alive", "30m"),
                "options": {
                    "num_ctx": conf["num_ctx"],
                    "num_predict": num_predict,
                    "temperature": 0,
                },
            }
        ).encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=deadline) as resp:  # noqa: S310 -- fixed local host
            return str(json.loads(resp.read())["response"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
