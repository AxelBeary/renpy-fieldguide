"""一键成品管线：Strudel JS → 成品 WAV
用法: python aimusic__render_track.py scores/<js文件> --cpm <N> --cycles <N> --name <曲名> --out <前缀>
管线: export_events.mjs → strudel_to_midi.py → FluidSynth → loudnorm → 44.1kHz → 健康检查
目录约定: scores/ 乐谱 | output/ 成品 | midi/ 中间MIDI | workspace-temp/ 事件JSON
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent      # pipeline/
ROOT = HERE.parent                 # strudel-themes/


def run(cmd, label):
    # shell=False: 固定可执行体 + 参数列表，不经过 shell（防命令注入）
    r = subprocess.run(cmd, shell=False, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(f"❌ {label} 失败:\n", (r.stderr or r.stdout)[-1500:])
        sys.exit(1)
    print(f"✅ {label}")
    return r.stdout


def health(wav):
    import struct, wave
    with wave.open(str(wav), "rb") as w:
        n, rate, sw = w.getnframes(), w.getframerate(), w.getsampwidth()
        data = w.readframes(n)
    samples = struct.unpack(f"<{len(data)//sw}h", data) if sw == 2 else []
    peak = max(abs(s) for s in samples)
    rms = int((sum(s*s for s in samples) / len(samples)) ** 0.5) if samples else 0
    dur = n / rate
    print(f"   采样率{rate}Hz 时长{dur:.1f}s 峰值{peak/32768*100:.1f}% RMS{rms/32768*100:.2f}%")
    return peak / 32768


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("js")
    ap.add_argument("--cpm", type=int, required=True)
    ap.add_argument("--cycles", type=int, required=True, help="总 cycles（arrange 无限循环，必须截断）")
    ap.add_argument("--name", required=True)
    ap.add_argument("--out", required=True, help="输出前缀，如 example-project-memory-v1")
    ap.add_argument("--humanize", type=float, default=0.0, help="真人演奏感 0~1（透传给 strudel_to_midi）")
    ap.add_argument("--seed", type=int, default=42, help="humanize 随机种子")
    ap.add_argument("--vcurve", type=float, default=1.0, help="力度曲线指数（1.0=线性，钢琴可用 0.75）")
    ap.add_argument("--velmult", type=float, default=1.0, help="力度整体抬升倍数（抬回正常演奏力度）")
    ap.add_argument("--veladd", type=float, default=0.0, help="力度整体抬升加值（抬起最弱音地板）")
    ap.add_argument("--velmode", default="linear", choices=["linear", "piecewise"],
                    help="piecewise=分段抬升（弱音×2/中等×1.35/爆点保留），适合有 SFX 爆点的曲子")
    ap.add_argument("--fsgain", type=float, default=2.2, help="FluidSynth 主增益（力度抬升后防爆可降到 1.6）")
    ap.add_argument("--autochan", action="store_true",
                    help="同曲内共用通道的乐器自动分开（透传给 strudel_to_midi；默认关）")
    ap.add_argument("--safeoff", action="store_true",
                    help="同音重复时前一个音的收尾不压过后一个音的起音（透传给 strudel_to_midi；默认关）")
    args = ap.parse_args()

    js = ROOT / args.js
    tmp = ROOT / "workspace-temp"
    tmp.mkdir(exist_ok=True)
    ev_json = tmp / f"{args.out}_events.json"
    (ROOT / "midi").mkdir(exist_ok=True)
    (ROOT / "output").mkdir(exist_ok=True)
    mid = ROOT / "midi" / f"{args.out}.mid"
    raw = tmp / f"{args.out}_raw.wav"
    master = tmp / f"{args.out}_master.wav"
    final = ROOT / "output" / f"{args.out}.wav"

    # 1. 导出事件（无头验证同一管线；按总长截断，只导一遍）
    run(["node", str(ROOT / "verify" / "export_events.mjs"), str(js), str(ev_json), str(args.cycles)], f"导出事件 {args.js}")
    # 2. 事件 → MIDI
    mid_cmd = [str(sys.executable or "python"), str(HERE / "strudel_to_midi.py"), str(ev_json), str(mid),
               "--cpm", str(args.cpm), "--name", args.name]
    if args.humanize > 0:
        mid_cmd += ["--humanize", str(args.humanize), "--seed", str(args.seed)]
    if args.vcurve != 1.0:
        mid_cmd += ["--vcurve", str(args.vcurve)]
    if args.velmult != 1.0:
        mid_cmd += ["--velmult", str(args.velmult)]
    if args.veladd != 0.0:
        mid_cmd += ["--veladd", str(args.veladd)]
    if args.velmode != "linear":
        mid_cmd += ["--velmode", args.velmode]
    if args.autochan:
        mid_cmd += ["--autochan"]
    if args.safeoff:
        mid_cmd += ["--safeoff"]
    mid_out = run(mid_cmd, f"生成 MIDI（humanize={args.humanize} vcurve={args.vcurve} velmult={args.velmult} veladd={args.veladd} velmode={args.velmode}）")
    for line in (mid_out or "").splitlines():
        if "autochan" in line or "safeoff" in line:
            print(line)
    # 3. FluidSynth 渲染（GM.sf2 + 大厅混响）
    fs = ROOT / "tools" / "fluidsynth" / "bin" / "fluidsynth.exe"
    sf2 = ROOT / "tools" / "GM.sf2"
    run([str(fs), "-ni", "--reverb", "--chorus", "-g", str(args.fsgain),
         "-o", "synth.reverb.room-size=0.85", "-o", "synth.reverb.damp=0.25",
         "-o", "synth.reverb.width=0.9", "-o", "synth.reverb.level=0.6",
         "-r", "44100", str(sf2), str(mid), "-F", str(raw)], "FluidSynth 渲染")
    # 4. 母带响度标准化（-16 LUFS，TP=-1.5 防爆）
    # 注：曾加过 highpass=f=40 防耳机低频过载，用户 2026-08-04 指示撤销（保留原始音色）
    run(["ffmpeg", "-y", "-i", str(raw), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", str(master)], "母带 loudnorm")
    # 5. 归一 44.1kHz
    run(["ffmpeg", "-y", "-i", str(master), "-ar", "44100", str(final)], "归一 44.1kHz")
    # 清理中间产物
    for f in (raw, master):
        f.unlink(missing_ok=True)

    print(f"\n🎵 成品: {final.name} ({final.stat().st_size/1024/1024:.1f} MB)")
    peak = health(final)
    print("   峰值安全" if peak < 0.98 else "   ⚠️ 峰值过高")


if __name__ == "__main__":
    main()
