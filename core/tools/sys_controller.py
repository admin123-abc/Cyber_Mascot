import datetime
import os
import subprocess
import requests
from typing import Optional


class SysController:
    """唯一职责：提供小人可调用的系统工具（亮度/音量/天气/报时）。"""

    # ── 亮度（需要 xrandr）─────────────────────────────────────
    def set_brightness(self, level: float):
        """level: 0.1 ~ 1.0"""
        level = max(0.1, min(1.0, level))
        subprocess.run(["xrandr", "--output", self._get_display(), "--brightness", str(level)],
                       capture_output=True)

    def _get_display(self) -> str:
        result = subprocess.run(["xrandr"], capture_output=True, text=True)
        for line in result.stdout.splitlines():
            if " connected" in line:
                return line.split()[0]
        return "eDP-1"

    # ── 音量（需要 amixer）────────────────────────────────────
    def set_volume(self, percent: int):
        percent = max(0, min(100, percent))
        subprocess.run(["amixer", "-q", "sset", "Master", f"{percent}%"],
                       capture_output=True)

    def get_volume(self) -> Optional[int]:
        result = subprocess.run(["amixer", "sget", "Master"], capture_output=True, text=True)
        for line in result.stdout.splitlines():
            if "%" in line:
                import re
                m = re.search(r"(\d+)%", line)
                if m:
                    return int(m.group(1))
        return None

    # ── 时间 ──────────────────────────────────────────────────
    def get_time_str(self) -> str:
        now = datetime.datetime.now()
        return now.strftime("%H:%M")

    def get_date_str(self) -> str:
        now = datetime.datetime.now()
        return now.strftime("%Y年%m月%d日 %A")

    # ── 天气（wttr.in，无需 API key）──────────────────────────
    def get_weather(self, city: str = "") -> str:
        try:
            url = f"https://wttr.in/{city}?format=3&lang=zh"
            resp = requests.get(url, timeout=5)
            return resp.text.strip()
        except Exception:
            return "天气查询失败"
