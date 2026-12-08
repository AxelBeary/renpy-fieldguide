"""Register-floor probe: find each instrument's clean low-register boundary in a SoundFont.

Renders a chromatic scale (default C1..C3) ONE INSTRUMENT AT A TIME (multi-instrument
renders cross-contaminate and are uninterpretable), then computes per note:
  fundamental_ratio = energy(f0 +/- 8%) / energy(20Hz..1kHz)
Stretched-sample distortion (sample below its lowest real sample, pitch-shifted down)
kills the fundamental -> the attack degrades into a dull "puff/fart" thump.
  ratio < 0.10  = fundamental missing -> unusable ("puff" zone)
  ratio < 0.20  = weak fundamental    -> suspect
  ratio >= 0.20 -> clean enough for basslines

Usage:
  python programmatic__probe_register_floor.py --fluid tools/fluidsynth/bin/fluidsynth.exe \
      --sf2 tools/GM.sf2 [--lo 24] [--hi 48]
      [--inst cello:42:8 pizzicato:45:8 contrabass:43:10 acoustic_bass:32:11 string_ensemble_2:49:6]

Each inst spec = name:program:channel. Outputs a per-pitch table and the clean floor.
Requires: mido, numpy. ~1-2 min for 5 instruments (one render per instrument).
"""
import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np
import wave
from mido import Message, MetaMessage, MidiFile, MidiTrack

TPB = 480
NOTE_NAMES = {
    24: 'C1', 25: 'C#1', 26: 'D1', 27: 'D#1', 28: 'E1', 29: 'F1', 30: 'F#1', 31: 'G1',
    32: 'G#1', 33: 'A1', 34: 'A#1', 35: 'B1', 36: 'C2', 37: 'C#2', 38: 'D2', 39: 'D#2',
    40: 'E2', 41: 'F2', 42: 'F#2', 43: 'G2', 44: 'G#2', 45: 'A2', 46: 'A#2', 47: 'B2', 48: 'C3',
}
DEFAULT_INSTS = [
    "cello:42:8", "pizzicato:45:8", "contrabass:43:10",
    "acoustic_bass:32:11", "string_ensemble_2:49:6",
]
# 注：pizzicato 原默认 channel 9 = GM 第 10 通道（打击乐专用），旋律采不到音高 →
#     会得到"无干净低音区"的假结论；改用 channel 8（同 cello，非打击乐通道）。


def probe_one(name, prog, ch, lo, hi, fluid, sf2, tmpdir):
    mid = MidiFile(ticks_per_beat=TPB)
    meta = MidiTrack(); mid.tracks.append(meta)
    meta.append(MetaMessage('set_tempo', tempo=500000, time=0))  # 120 bpm -> 1 note = 0.5 s
    meta.append(MetaMessage('end_of_track', time=0))
    trk = MidiTrack(); mid.tracks.append(trk)
    trk.append(Message('program_change', channel=ch, program=prog, time=0))
    for pitch in range(lo, hi + 1):
        trk.append(Message('note_on', channel=ch, note=pitch, velocity=90, time=0))
        trk.append(Message('note_off', channel=ch, note=pitch, velocity=0, time=TPB * 2))
    trk.append(MetaMessage('end_of_track', time=TPB))
    midf = tmpdir / f'probe_{name}.mid'
    wavf = tmpdir / f'probe_{name}.wav'
    mid.save(midf)
    subprocess.run([str(fluid), '-ni', '-g', '2.2', str(sf2), str(midf), '-F', str(wavf),
                    '-r', '44100'], shell=False, capture_output=True, check=True)

    w = wave.open(str(wavf), 'rb')
    sr = w.getframerate()
    data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    if w.getnchannels() == 2:
        data = data.reshape(-1, 2).mean(axis=1)
    note_dur = 0.5  # seconds per note at 120 bpm
    rows = []
    for i, p in enumerate(range(lo, hi + 1)):
        f0 = 440 * 2 ** ((p - 69) / 12)
        seg = data[int((i * note_dur + 0.03) * sr): int(((i + 1) * note_dur - 0.02) * sr)]
        if len(seg) < 512:
            break
        rms = float(np.sqrt((seg ** 2).mean()))
        if rms < 0.004:
            rows.append((p, f0, rms, 0.0)); continue
        spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
        freqs = np.fft.rfftfreq(len(seg), 1 / sr)
        total = spec[(freqs >= 20) & (freqs <= 1000)].sum() + 1e-9
        fund = spec[np.abs(freqs - f0) < f0 * 0.08].sum()
        rows.append((p, f0, rms, float(fund / total)))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fluid', required=True)
    ap.add_argument('--sf2', required=True)
    ap.add_argument('--tmpdir', default='.')
    ap.add_argument('--lo', type=int, default=24)
    ap.add_argument('--hi', type=int, default=48)
    ap.add_argument('--inst', nargs='*', default=DEFAULT_INSTS)
    args = ap.parse_args()
    # 入口前置断言：防"环境故障被说成音乐结论"（06 册 §7.6：0 字节 SoundFont → 静默 WAV）
    fluid = Path(args.fluid)
    sf2 = Path(args.sf2)
    if not fluid.is_file():
        sys.stderr.write(f"ERROR: fluidsynth 可执行文件不存在: {fluid}\n")
        sys.exit(2)
    if not sf2.is_file():
        sys.stderr.write(f"ERROR: SoundFont 文件不存在: {sf2}\n")
        sys.exit(2)
    if sf2.stat().st_size < 20 * 1024 * 1024:
        sys.stderr.write(
            f"ERROR: SoundFont 体积过小({sf2.stat().st_size} B < 20MB)，疑似空/损坏: {sf2}\n")
        sys.exit(2)
    tmp = Path(args.tmpdir); tmp.mkdir(parents=True, exist_ok=True)

    for spec in args.inst:
        name, prog, ch = spec.split(':')
        rows = probe_one(name, int(prog), int(ch), args.lo, args.hi,
                         fluid, sf2, tmp)
        print(f'--- {name} ---')
        print('  MIDI  name  f0(Hz)   RMS   fund_ratio')
        floor = None
        for p, f0, rms, fr in rows:
            flag = ''
            if rms < 0.004: flag = ' SILENT'
            elif fr < 0.10: flag = ' PUFF-ZONE (fundamental missing)'
            elif fr < 0.20: flag = ' weak'
            if floor is None and rms >= 0.004 and fr >= 0.20:
                floor = p
            print(f'  {p:4d} {NOTE_NAMES.get(p,"?"):>4s} {f0:6.1f} {rms:.3f}   {fr:.2f}{flag}')
        print(f'  => clean floor: {NOTE_NAMES.get(floor, "above range!") if floor else "NONE in range"}\n')


if __name__ == '__main__':
    main()
