import io
import threading
import requests
import sounddevice as sd
import soundfile as sf

# 参考音频根目录
_REF_DIR = "/home/happyman/GPT-SoVITS/Furina"

# 情绪 → 参考音频路径
# 没有对应音频的情绪自动 fallback 到 default
# 补录新音频后在这里加一行即可，其余代码不用动
EMOTION_REF_MAP: dict[str, str] = {
    "default": f"{_REF_DIR}/furina_ref.wav",
    # "开心":   f"{_REF_DIR}/furina_happy.wav",
    # "担心":   f"{_REF_DIR}/furina_worried.wav",
    # "生气":   f"{_REF_DIR}/furina_angry.wav",
    # "害羞":   f"{_REF_DIR}/furina_shy.wav",
    # "平静":   f"{_REF_DIR}/furina_calm.wav",
}


def _local_session() -> requests.Session:
    s = requests.Session()
    s.trust_env = False
    return s


class Mouth:
    """唯一职责：按情绪选参考音频，调用 GPT-SoVITS 合成并播放。
    fallback 到 pyttsx3（当 GPT-SoVITS 不可用时）。
    """

    SOVITS_URL = "http://localhost:9880"
    REF_LANG   = "zh"
    TEXT_LANG  = "zh"

    def __init__(self, sovits_url: str = SOVITS_URL):
        self._sovits_url     = sovits_url
        self._session        = _local_session()
        self._lock           = threading.Lock()
        self._pyttsx3_engine = None
        self._sovits_ok: bool | None = None
        # 回音消除：播放期间 set，Ear 监听此 Event 自动静音
        self.is_playing = threading.Event()

    # ── 公开接口 ──────────────────────────────────────────────
    def speak(self, text: str, emotion: str = ""):
        """非阻塞朗读，按 emotion 选参考音频。"""
        threading.Thread(
            target=self._run, args=(text, emotion), daemon=True
        ).start()

    def speak_sync(self, text: str, emotion: str = ""):
        """阻塞式朗读。"""
        self._run(text, emotion)

    # ── 内部实现 ──────────────────────────────────────────────
    def _run(self, text: str, emotion: str):
        with self._lock:
            self.is_playing.set()         # 通知 Ear：TTS 播放中，请静音
            try:
                if self._is_sovits_available():
                    if not self._speak_sovits(text, emotion):
                        self._speak_pyttsx3(text)
                else:
                    self._speak_pyttsx3(text)
            finally:
                self.is_playing.clear()   # 无论成功失败，播完即解除静音

    def _resolve_ref_audio(self, emotion: str) -> str:
        """按情绪找参考音频，找不到降级到 default。"""
        path = EMOTION_REF_MAP.get(emotion) or EMOTION_REF_MAP["default"]
        return path

    def _is_sovits_available(self) -> bool:
        if self._sovits_ok is not None:
            return self._sovits_ok
        try:
            r = self._session.get(f"{self._sovits_url}/docs", timeout=2)
            self._sovits_ok = (r.status_code == 200)
        except Exception:
            self._sovits_ok = False
        status = "在线 ✓" if self._sovits_ok else "离线，fallback → pyttsx3"
        print(f"[Mouth] GPT-SoVITS {status}")
        return self._sovits_ok

    def _speak_sovits(self, text: str, emotion: str) -> bool:
        ref_audio = self._resolve_ref_audio(emotion)
        print(f"[Mouth] 情绪={emotion or '默认'}, ref={ref_audio.split('/')[-1]}")
        try:
            resp = self._session.post(
                f"{self._sovits_url}/tts",
                json={
                    "text":           text,
                    "text_lang":      self.TEXT_LANG,
                    "ref_audio_path": ref_audio,
                    "prompt_lang":    self.REF_LANG,
                    "prompt_text":    "",
                    "media_type":     "wav",
                    "streaming_mode": False,
                },
                timeout=30,
            )
            resp.raise_for_status()
            audio_data, sr = sf.read(io.BytesIO(resp.content))
            sd.play(audio_data, sr)
            sd.wait()
            return True
        except Exception as e:
            print(f"[Mouth] GPT-SoVITS 朗读失败: {e}")
            self._sovits_ok = None
            return False

    def _speak_pyttsx3(self, text: str):
        try:
            import pyttsx3
            if self._pyttsx3_engine is None:
                self._pyttsx3_engine = pyttsx3.init()
                self._pyttsx3_engine.setProperty("rate", 180)
                self._pyttsx3_engine.setProperty("volume", 0.9)
            self._pyttsx3_engine.say(text)
            self._pyttsx3_engine.runAndWait()
        except Exception as e:
            print(f"[Mouth] pyttsx3 朗读失败: {e}")
