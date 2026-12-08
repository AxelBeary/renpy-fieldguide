# -*- coding: utf-8 -*-
r"""strudel__wav_health.py — 批量 WAV 体检：时长/峰值/响度/静音占比/削波占比
用法: python strudel__wav_health.py <dir>  (扫目录下所有 .wav，输出 TSV)
判读基线：无削波(clip_pct=0)；silence_pct>20 先查谱面注释确认是否设计性留白再标异常。
工作区副本: `<资产根>`\pipeline\wav_health.py（2026-08-24 全库 68 首实测全绿）
"""
import wave, struct, sys, os, math

def analyze(path):
    try:
        with wave.open(path, 'rb') as w:
            nch, sw, sr, nframes = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
            if nframes == 0:
                return (path, 0, sr, 0, 0, 0, 0, "FAIL:EMPTY")
            dur = nframes / sr
            raw = w.readframes(nframes)
    except Exception as ex:
        return (path, -1, 0, 0, 0, 0, 0, f"READ_ERROR:{ex}")
    if sw == 2:
        fmt = f"<{nframes * nch}h"
        scale = 32768.0
    elif sw == 3:
        samples = []
        for i in range(0, len(raw), 3):
            b = raw[i:i+3]
            if len(b) < 3: break
            v = int.from_bytes(b, 'little', signed=False)
            if v >= 0x800000: v -= 0x1000000
            samples.append(v)
        fmt, scale = None, 8388608.0
    else:
        return (path, dur, sr, 0, 0, 0, 0, f"UNSUP_WIDTH:{sw}")
    if fmt:
        samples = struct.unpack(fmt, raw)
    peak = max(abs(s) for s in samples) / scale if samples else 0
    acc = 0.0
    step = max(1, len(samples) // 200000)
    cnt = 0
    for s in samples[::step]:
        v = s / scale
        acc += v * v
        cnt += 1
    rms = math.sqrt(acc / cnt) if cnt else 0
    lufs_approx = 20 * math.log10(rms + 1e-9)  # 近似 RMS dBFS，非精确 LUFS
    win = int(sr * nch * 0.1)
    silent_wins = total_wins = 0
    for i in range(0, len(samples) - win, win):
        chunk = samples[i:i+win]
        wacc = sum((s/scale)**2 for s in chunk[::4]) / (len(chunk)//4 + 1)
        wrms = math.sqrt(wacc)
        total_wins += 1
        if wrms < 0.0032:  # ≈ -50dB
            silent_wins += 1
    silence_pct = silent_wins / total_wins * 100 if total_wins else 0
    clip_pct = sum(1 for s in samples[::step] if abs(s)/scale > 0.999) / cnt * 100 if cnt else 0
    return (os.path.basename(path), round(dur,1), sr, round(peak,3),
            round(lufs_approx,1), round(silence_pct,1), round(clip_pct,2), "OK")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python strudel__wav_health.py <dir>  (必须显式给出目录，不再默认扫当前目录)", file=sys.stderr)
        sys.exit(1)
    d = sys.argv[1]
    if not os.path.isdir(d):
        print(f"错误: 目录不存在: {d}", file=sys.stderr)
        sys.exit(1)
    files = sorted(f for f in os.listdir(d) if f.lower().endswith('.wav'))
    if not files:
        print(f"错误: 目录下无 .wav 文件: {d}", file=sys.stderr)
        sys.exit(1)
    print("file\tdur_s\tsr\tpeak\tapprox_dBFS_rms\tsilence_pct\tclip_pct\tstatus")
    rc = 0
    for f in files:
        r = analyze(os.path.join(d, f))
        print("\t".join(str(x) for x in r))
        if str(r[-1]).startswith(("FAIL", "READ_ERROR", "UNSUP_WIDTH")):
            rc = 1
    sys.exit(rc)
