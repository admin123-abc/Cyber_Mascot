import queue
import threading
from typing import Optional

import numpy as np
import sounddevice as sd
import whisper


class Ear:
    """唯一职责：监听麦克风，VAD 触发录音，Whisper STT，结果入队。

    流程：
      InputStream 持续以小块(chunk)喂入 → RMS 判断是否有声音
      → 声音开始：积累帧到缓冲区
      → 声音结束(静音超过 silence_gap 秒)：送 Whisper 识别
      → 识别结果过滤幻听后入队

    回音消除：
      传入 mouth_playing（threading.Event），TTS 播放时自动静音，
      避免把绫华的声音再次送给 Whisper 形成回音。
    """

    SAMPLE_RATE    = 16000
    CHUNK_FRAMES   = 512          # 每次回调帧数 (~32ms)
    SPEECH_THRESH  = 0.02         # 默认阈值，启动时会被自动校准覆盖
    SILENCE_GAP    = 0.8          # 连续静音超过此秒数则认为说完了
    MIN_SPEECH_SEC = 0.4          # 最短有效语音长度（过滤误触发）
    MAX_SPEECH_SEC = 15.0         # 最长单次录音（防止无限积累）
    NOISE_CALIB_SEC = 1.5         # 启动时底噪校准时长
    NOISE_MULTIPLIER = 4.0        # 阈值 = 底噪 RMS × 倍数

    # Whisper 幻听黑名单：这些输出直接丢弃
    _HALLUCINATION = {
        "", "谢谢", "谢谢。", "谢谢你", "Thank you.", "Thanks.",
        "字幕by索兰娅", "请不吝点赞", "。", "...", "字幕",
    }

    def __init__(self, model_size: str = "base", language: str = "zh",
                 mouth_playing: threading.Event = None):
        print(f"[Ear] 加载 Whisper {model_size} 模型...")
        self._model         = whisper.load_model(model_size)
        self._language      = language
        self._mouth_playing = mouth_playing   # 回音消除 Event，None 表示不启用
        self._result_queue: queue.Queue[str] = queue.Queue()
        self._running       = False
        self._thread: Optional[threading.Thread] = None

        # VAD 状态
        self._speech_thresh = self.SPEECH_THRESH  # 启动时会被 _calibrate_noise 覆盖
        self._buf: list[np.ndarray] = []   # 积累的语音帧
        self._silent_frames = 0             # 连续静音帧数
        self._in_speech = False             # 当前是否在说话

        self._silence_frames = int(
            self.SILENCE_GAP * self.SAMPLE_RATE / self.CHUNK_FRAMES
        )

    # ── 生命周期 ───────────────────────────────────────────────
    def start(self):
        self._running = True
        self._speech_thresh = self._calibrate_noise()
        self._thread = threading.Thread(target=self._stream_loop, daemon=True)
        self._thread.start()
        print("[Ear] 麦克风监听已启动")

    def _calibrate_noise(self) -> float:
        """录制 NOISE_CALIB_SEC 秒静音，测量底噪 RMS，动态设定阈值。"""
        print(f"[Ear] 底噪校准中（请保持安静 {self.NOISE_CALIB_SEC}s）...")
        frames = int(self.NOISE_CALIB_SEC * self.SAMPLE_RATE)
        audio = sd.rec(frames, samplerate=self.SAMPLE_RATE,
                       channels=1, dtype="float32")
        sd.wait()
        noise_rms = float(np.sqrt(np.mean(audio ** 2)))
        thresh = max(noise_rms * self.NOISE_MULTIPLIER, 0.01)  # 最低 0.01 防过灵敏
        print(f"[Ear] 底噪 RMS={noise_rms:.4f}，语音阈值={thresh:.4f}")
        return thresh

    def stop(self):
        self._running = False

    # ── 取结果 ─────────────────────────────────────────────────
    def get_text(self, block: bool = False, timeout: float = 0.05) -> Optional[str]:
        """从队列取最新识别结果，无结果返回 None。"""
        try:
            return self._result_queue.get(block=block, timeout=timeout)
        except queue.Empty:
            return None

    # ── 流式录音主循环 ─────────────────────────────────────────
    def _stream_loop(self):
        """在独立线程中运行 InputStream，收到音频块就处理。"""
        chunk_q: queue.Queue[np.ndarray] = queue.Queue()

        def _callback(indata, frames, time_info, status):
            chunk_q.put(indata[:, 0].copy())   # 取第一声道，复制出来

        with sd.InputStream(
            samplerate=self.SAMPLE_RATE,
            channels=1,
            dtype="float32",
            blocksize=self.CHUNK_FRAMES,
            callback=_callback,
        ):
            while self._running:
                try:
                    chunk = chunk_q.get(timeout=0.5)
                except queue.Empty:
                    continue
                self._process_chunk(chunk)

        # 退出时若还有积累的语音，冲一次
        if self._buf and self._in_speech:
            self._recognize()

    def _process_chunk(self, chunk: np.ndarray):
        """VAD 核心：判断静音/语音，积累帧，触发识别。"""
        # 回音消除：TTS 播放期间直接丢弃音频块，同时重置 VAD 状态
        if self._mouth_playing and self._mouth_playing.is_set():
            if self._in_speech:
                print("[Ear] TTS 播放中，丢弃本段语音（回音消除）")
                self._buf.clear()
                self._in_speech   = False
                self._silent_frames = 0
            return

        rms = float(np.sqrt(np.mean(chunk ** 2)))
        is_speech = rms > self._speech_thresh

        if is_speech:
            self._silent_frames = 0
            if not self._in_speech:
                self._in_speech = True
                self._buf.clear()
                print("[Ear] 检测到语音，开始录制...")
            self._buf.append(chunk)

            # 超过最大时长，强制识别
            total = len(self._buf) * self.CHUNK_FRAMES / self.SAMPLE_RATE
            if total >= self.MAX_SPEECH_SEC:
                print("[Ear] 达到最大录制时长，强制识别")
                self._recognize()

        elif self._in_speech:
            # 有声之后遇到静音
            self._buf.append(chunk)    # 把尾部静音也收进去，语气更完整
            self._silent_frames += 1
            if self._silent_frames >= self._silence_frames:
                self._recognize()

    def _recognize(self):
        """把缓冲区送 Whisper 识别，结果过滤后入队。"""
        self._in_speech   = False
        self._silent_frames = 0

        audio = np.concatenate(self._buf)
        self._buf.clear()

        duration = len(audio) / self.SAMPLE_RATE
        if duration < self.MIN_SPEECH_SEC:
            print(f"[Ear] 语音太短({duration:.1f}s)，丢弃")
            return

        print(f"[Ear] 送识别，时长 {duration:.1f}s ...")
        try:
            result = self._model.transcribe(
                audio,
                language=self._language,
                fp16=False,
                condition_on_previous_text=False,   # 防止上下文串扰
            )
            text = result["text"].strip()
            # 过滤幻听 & 空结果
            if text and text not in self._HALLUCINATION:
                print(f"[Ear] 识别结果：{text}")
                self._result_queue.put(text)
            else:
                print(f"[Ear] 过滤幻听：{repr(text)}")
        except Exception as e:
            print(f"[Ear] Whisper 识别失败: {e}")
