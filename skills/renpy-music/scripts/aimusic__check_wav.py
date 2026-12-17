"""WAV 健康检查：峰值/静音/段落采样点能量（防止渲染出来是哑巴或削波）
Python 3.13 移除了 audioop，用 struct 手解 16-bit PCM。
用法: python aimusic__check_wav.py [wav文件]  （默认 example-project-village-v8.wav）"""
import struct
import sys
import wave
from pathlib import Path

wav = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "example-project-village-v8.wav"


def stats(samples):
    """samples: list[int] 16-bit → (peak, rms)"""
    if not samples:
        return 0, 0
    peak = max(abs(s) for s in samples)
    rms = int((sum(s * s for s in samples) / len(samples)) ** 0.5)
    return peak, rms


with wave.open(str(wav), "rb") as w:
    n = w.getnframes()
    rate = w.getframerate()
    ch = w.getnchannels()
    sw = w.getsampwidth()
    data = w.readframes(n)
    dur = n / rate
    print(f"采样率: {rate}Hz | 声道: {ch} | 位深: {sw*8}bit | 时长: {dur:.1f}s")
    assert sw == 2, "只支持 16-bit"

    all_samples = struct.unpack(f"<{len(data)//2}h", data)
    peak, rms = stats(all_samples)
    print(f"峰值: {peak} ({peak/32768*100:.1f}% | >100% 会削波)")
    print(f"整体 RMS: {rms} ({rms/32768*100:.2f}%)")

    # 每 10 秒取 1 秒窗口的 RMS，看能量分布（序奏应弱、高潮应强、尾声应收）
    print("\n能量分布（每10秒）:")
    frames_per_sec = rate * ch
    for t in range(0, int(dur), 10):
        seg = all_samples[t * frames_per_sec:(t + 1) * frames_per_sec]
        _, r = stats(seg)
        bar = "█" * min(60, int(r / 32768 * 400))
        print(f"  {t:>3}s: {r/32768*100:5.2f}% {bar}")
