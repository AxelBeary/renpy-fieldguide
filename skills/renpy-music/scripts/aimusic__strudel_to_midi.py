"""Strudel 事件 JSON → 多轨 MIDI（通用转换器）
用法: python aimusic__strudel_to_midi.py <events.json> <output.mid> --cpm <N> --name <曲名>
事件来自 export_events.mjs（无头验证过的同一份 pattern）。
"""
import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

from mido import Message, MetaMessage, MidiFile, MidiTrack

# ── GM program 映射 ──
PROGRAMS = {
    "gm_piano": 0, "gm_flute": 73, "gm_oboe": 68, "gm_french_horn": 60,
    "gm_trumpet": 56, "gm_string_ensemble_1": 48, "gm_string_ensemble_2": 49,
    "gm_violin": 40, "gm_cello": 42, "gm_contrabass": 43,
    "gm_orchestral_harp": 46, "gm_glockenspiel": 9, "gm_tubular_bells": 14,
    "gm_choir_aahs": 52, "gm_pizzicato_strings": 45, "gm_tremolo_strings": 44,
    "gm_timpani": 47,
    # v8 乡村版新增（GM program）
    "gm_clarinet": 71, "gm_bassoon": 70, "gm_banjo": 105, "gm_fiddle": 110,
    "gm_ocarina": 79, "gm_marimba": 12, "gm_woodblock": 115,
    "gm_acoustic_guitar_nylon": 24, "gm_acoustic_guitar_steel": 25,
    # 新候选 D/E/F 新增（GM program：music_box=10, harp=46, celesta=8）
    "gm_music_box": 10, "gm_harp": 46, "gm_celesta": 8,
    # havatry 系列新增（dulcimer=15, taiko_drum=116）
    "gm_dulcimer": 15, "gm_taiko_drum": 116,
    # example-project-title 系列新增（kalimba=108, shakuhachi=77, recorder=74, accordion=21）
    "gm_kalimba": 108, "gm_shakuhachi": 77, "gm_recorder": 74, "gm_accordion": 21,
    # 低音区修正新增（acoustic_bass=32，E1 起干净；cello/pizz 低于 A1 会噗噗，2026-08 探针实测）
    "gm_acoustic_bass": 32,
    # newtheme 系列新增（viola=41, vibraphone=11, harmonica=22, pan_flute=75, koto=107）
    "gm_viola": 41, "gm_vibraphone": 11, "gm_harmonica": 22, "gm_pan_flute": 75, "gm_koto": 107,
    # title2 系列新增（tuba=58 鹅叫/卡通低音, english_horn=69 暮色独白, xylophone=13 追逐碎步）
    "gm_tuba": 58, "gm_english_horn": 69, "gm_xylophone": 13,
    # hahaha 系列新增（electric_bass_finger=33 电贝斯, trombone=57 长号, whistle=78 真口哨）
    "gm_electric_bass_finger": 33, "gm_trombone": 57, "gm_whistle": 78,
    # you- 告白系列新增（seashore=122 白噪声"嘶嘶"采样, breath_noise=121 气声）
    "gm_seashore": 122, "gm_breath_noise": 121,
    # credits 片尾曲新增（brass_section=61 铜管群合奏）
    "gm_brass_section": 61,
}
# Strudel 默认鼓采样 → GM 鼓通道（MIDI ch10 = 0-indexed 9，音高固定为 GM 鼓谱）
DRUM_MAP = {"bd": 36, "sd": 38, "hh": 42, "oh": 46, "cb": 56}
DRUM_CH = 9
CHANNELS = {
    "gm_piano": 0, "gm_flute": 1, "gm_oboe": 2, "gm_french_horn": 3,
    "gm_trumpet": 4, "gm_string_ensemble_1": 5, "gm_string_ensemble_2": 6,
    "gm_violin": 7, "gm_cello": 8, "gm_contrabass": 10,
    "gm_orchestral_harp": 11, "gm_glockenspiel": 12, "gm_tubular_bells": 12,
    "gm_choir_aahs": 13, "gm_pizzicato_strings": 14, "gm_tremolo_strings": 14,
    "gm_timpani": 15,
    # v8 乡村版新增通道（复用 v8 中不与原通道音色同时出现的通道）
    "gm_ocarina": 1,          # 与 flute 共享（v8 无 flute）
    "gm_clarinet": 2,         # 与 oboe 共享（v8 无 oboe）
    "gm_bassoon": 4,          # 与 trumpet 共享（v8 无 trumpet）
    "gm_fiddle": 7,           # 与 violin 共享（v8 无 violin）
    "gm_acoustic_guitar_nylon": 10,  # 与 contrabass 共享
    "gm_acoustic_guitar_steel": 11,  # 与 harp 共享
    "gm_banjo": 12,           # 与 glock 共享（v8 无 glock）
    "gm_marimba": 13,         # 与 choir 共享（v8 无 choir）
    "gm_woodblock": 14,       # 与 pizz/trem 共享（v8 无 pizz/trem）
    # 新候选 D/E/F 通道（music_box/celesta 共用 ch12 互不同时出现；harp 走 ch11）
    "gm_music_box": 12, "gm_celesta": 12, "gm_harp": 11,
    # havatry 系列通道（taiko 与 timpani 共享 ch15、dulcimer 与 french_horn 共享 ch3，
    # 各自不同时出现在同一首曲子里）
    "gm_taiko_drum": 15, "gm_dulcimer": 3,
    # example-project-title 系列通道（共享通道规则：同曲内不得与共享者同时发声，验证器有专项检测）
    "gm_kalimba": 13,      # 与 choir/marimba 共享
    "gm_shakuhachi": 1,    # 与 flute/ocarina 共享
    "gm_recorder": 1,      # 与 flute/ocarina 共享
    "gm_accordion": 4,     # 与 trumpet/bassoon 共享
    "gm_acoustic_bass": 10,  # 与 contrabass/guitar_nylon 共享（同曲不同时出现）
    # newtheme 系列通道
    "gm_harmonica": 2,     # 与 oboe/clarinet 共享（同曲内不得与它们同时发声）
    "gm_pan_flute": 1,     # 与 flute/ocarina/recorder/shakuhachi 共享
    "gm_viola": 7,         # 与 violin/fiddle 共享
    "gm_vibraphone": 12,   # 与 glock/music_box/celesta/banjo 共享
    "gm_koto": 11,         # 与 harp 共享（同曲内不得与它们同时发声）
    # title2 系列通道（共享规则同上：同曲内不得与共享者同时发声）
    "gm_tuba": 4,          # 与 trumpet/bassoon/accordion 共享
    "gm_english_horn": 2,  # 与 oboe/clarinet/harmonica 共享
    "gm_xylophone": 13,    # 与 choir/marimba/kalimba 共享
    # hahaha 系列通道（electric_bass 独占 ch3 与 french_horn/dulcimer 共享；
    # trombone 与 trumpet/bassoon/accordion/tuba 共享 ch4；whistle 与 flute 族共享 ch1）
    "gm_electric_bass_finger": 3, "gm_trombone": 4, "gm_whistle": 1,
    # you- 告白系列通道（seashore/breath_noise 用本曲内空闲通道；告白曲仅用钢琴+弦乐 0/5/6/7/8/10）
    "gm_seashore": 12, "gm_breath_noise": 13,
    # credits 片尾曲通道（brass_section 用本曲空闲 ch3；pizz+woodblock 同段共存同 v8 已验证安全）
    "gm_brass_section": 3,
}
def chan_of(s):
    """音色 → MIDI 通道（鼓采样特殊处理）"""
    return DRUM_CH if s in DRUM_MAP else CHANNELS[s]
TRACK_NAMES = {
    "gm_piano": "Piano", "gm_flute": "Flute", "gm_oboe": "Oboe",
    "gm_french_horn": "French Horn", "gm_trumpet": "Trumpet",
    "gm_string_ensemble_1": "Strings 1", "gm_string_ensemble_2": "Strings 2",
    "gm_violin": "Violin", "gm_cello": "Cello", "gm_contrabass": "Contrabass",
    "gm_orchestral_harp": "Harp", "gm_glockenspiel": "Bells/Glock",
    "gm_choir_aahs": "Choir", "gm_pizzicato_strings": "Pizz/Trem",
    "gm_timpani": "Timpani",
    "gm_clarinet": "Clarinet", "gm_bassoon": "Bassoon", "gm_banjo": "Banjo",
    "gm_fiddle": "Fiddle", "gm_ocarina": "Ocarina", "gm_marimba": "Marimba",
    "gm_woodblock": "Woodblock",
    "gm_acoustic_guitar_nylon": "Guitar N", "gm_acoustic_guitar_steel": "Guitar S",
    "gm_music_box": "Music Box", "gm_harp": "Harp", "gm_celesta": "Celesta",
    "gm_taiko_drum": "Taiko", "gm_dulcimer": "Dulcimer",
    "gm_kalimba": "Kalimba", "gm_shakuhachi": "Shakuhachi",
    "gm_recorder": "Recorder", "gm_accordion": "Accordion",
    "gm_acoustic_bass": "Ac Bass",
    # newtheme 系列
    "gm_harmonica": "Harmonica", "gm_pan_flute": "Pan Flute",
    "gm_viola": "Viola", "gm_vibraphone": "Vibraphone", "gm_koto": "Koto",
    "gm_electric_bass_finger": "E.Bass", "gm_trombone": "Trombone",
    "gm_whistle": "Whistle", "bd": "Drums", "sd": "Drums", "hh": "Drums",
    "oh": "Drums", "cb": "Drums",
    "gm_seashore": "SFX:Seashore", "gm_breath_noise": "SFX:Breath",
    "gm_brass_section": "Brass Section",
}
PANS = {  # CC10 乐团座位声像
    0: 64, 1: 45, 2: 54, 3: 49, 4: 77, 5: 64, 6: 64, 7: 38,
    8: 84, 10: 79, 11: 32, 12: 70, 13: 64, 14: 64, 15: 58,
}
# v8 通道声像覆盖（乡村乐器布局）
PANS.update({1: 64, 2: 50, 4: 75, 7: 40, 10: 45, 11: 35, 12: 80, 13: 64, 14: 64})

TPB = 480
BEATS_PER_CYCLE = 4
SEMI = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}


def to_midi(v):
    """音名 'd3' / 'f#4' / 'cs3'(德式升号,某作品等外部曲用) / MIDI 数字 → MIDI 音高"""
    if isinstance(v, (int, float)):
        return int(round(v))
    pc = SEMI[v[0].lower()]
    i = 1
    while i < len(v) and v[i] in "#bs":
        pc += 1 if v[i] in "#s" else -1
        i += 1
    return (int(v[i:]) + 1) * 12 + pc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("events_json")
    ap.add_argument("output_mid")
    ap.add_argument("--cpm", type=int, required=True, help="setcpm 的值")
    ap.add_argument("--name", default="example-project Track", help="MIDI 曲名")
    ap.add_argument("--humanize", type=float, default=0.0,
                    help="真人演奏感强度 0~1（0=关，向后兼容）：微时值抖动±15ms + 力度±10% + 和弦低→高滚动")
    ap.add_argument("--seed", type=int, default=42, help="humanize 随机种子（可复现）")
    ap.add_argument("--vcurve", type=float, default=1.0,
                    help="力度曲线指数：1.0=线性（=gain*127），<1 扩展弱音动态（钢琴更真实，如 0.75）")
    ap.add_argument("--velmult", type=float, default=1.0,
                    help="力度整体抬升倍数（在 vcurve 之后）：>1 把'全员耳语'抬回正常演奏力度，保留相对强弱")
    ap.add_argument("--veladd", type=float, default=0.0,
                    help="力度整体抬升加值（在乘法之后）：抬起最弱音的地板")
    ap.add_argument("--velmode", default="linear", choices=["linear", "piecewise"],
                    help="piecewise=分段抬升：≤40 的弱音 ×2、41~70 ×1.35、>70 原样保留（保住 SFX 爆点不削波）")
    ap.add_argument("--autochan", action="store_true",
                    help="同曲内两件乐器落在同一 MIDI 通道时，把其中一件挪到本曲空闲的通道（默认关，行为与旧版一致）")
    ap.add_argument("--safeoff", action="store_true",
                    help="同通道同音高：前一个音的收尾不许晚于后一个音的起音（否则后一个音被掐掉）；默认关，行为与旧版一致")
    args = ap.parse_args()

    events = json.loads(Path(args.events_json).read_text(encoding="utf-8"))

    # ── 通道分配 ──
    # 静态表 CHANNELS 让若干乐器共用一个通道（如钢弦吉他与竖琴同在 ch11）。两件乐器同时发声时，
    # program_change 只有一个生效位，音色会互相串（2026-11-16 实测 57 首里 6 首中招）。
    # --autochan：每个通道只留事件最多的那件，其余挪到本曲没用到的通道；声像沿用它原通道的值。
    # ch9 是鼓、ch0 留给钢琴（钢琴通道带自动踏板，别的乐器挪进来会被踏板拖长），都不参与分配。
    chan_map = {}
    pan_override = {}
    if args.autochan:
        counts = defaultdict(int)
        for e in events:
            if e["s"] not in DRUM_MAP:
                counts[e["s"]] += 1
        by_default = defaultdict(list)
        for s in counts:
            by_default[CHANNELS[s]].append(s)
        free = [c for c in range(16) if c not in (0, DRUM_CH) and c not in by_default]
        for ch in sorted(by_default):
            group = sorted(by_default[ch], key=lambda s: (-counts[s], s))
            for s in group[1:]:
                if not free:
                    print(f"⚠️ autochan: 没有空闲通道了，{s} 仍与 {group[0]} 共用 ch{ch}")
                    continue
                new = free.pop(0)
                chan_map[s] = new
                pan_override[new] = PANS.get(ch, 64)
                print(f"   autochan: {s} ch{ch} → ch{new}（原通道留给 {group[0]}）")

    def chan_of(s):  # noqa: F811 -- 局部覆盖：带本曲的通道重分配
        if s in DRUM_MAP:
            return DRUM_CH
        return chan_map.get(s, CHANNELS[s])
    # mido 的 track_name 只支持 latin-1：中文/emoji 会让整个渲染崩掉。
    # 自动降级为 ASCII（保留可读字符，其余丢弃），崩溃前打印提示。
    def _ascii(s):
        out = "".join(c if ord(c) < 128 and c.isprintable() and c not in "\\" else "" for c in s)
        return out or "Track"
    safe_name = _ascii(args.name)
    if safe_name != args.name:
        print(f"⚠️ --name 含非 ASCII 字符，MIDI 曲名降级为 '{safe_name}'（mido 只支持 latin-1）")
    args.name = safe_name
    tpc = TPB * BEATS_PER_CYCLE  # ticks per cycle
    tempo_us = int(60_000_000 / (args.cpm * BEATS_PER_CYCLE))
    total_cycles = int(max(e["end"] for e in events)) + 1

    # 按通道分组
    by_chan = defaultdict(list)
    for e in events:
        by_chan[chan_of(e["s"])].append(e)

    mid = MidiFile(ticks_per_beat=TPB)
    meta = MidiTrack(); mid.tracks.append(meta)
    meta.append(MetaMessage("track_name", name=args.name, time=0))
    meta.append(MetaMessage("set_tempo", tempo=tempo_us, time=0))
    meta.append(MetaMessage("time_signature", numerator=4, denominator=4, clocks_per_click=24, time=0))
    meta.append(MetaMessage("end_of_track", time=0))

    # 每通道一条轨道
    track_for = {}
    for ch in sorted(by_chan):
        trk = MidiTrack(); mid.tracks.append(trk)
        first_s = min(by_chan[ch], key=lambda e: e["begin"])["s"]
        trk.append(MetaMessage("track_name", name=TRACK_NAMES.get(first_s, f"ch{ch}"), time=0))
        if ch != DRUM_CH:  # GM 鼓通道固定 ch10，不发 program
            trk.append(Message("program_change", channel=ch, program=PROGRAMS[first_s], time=0))
        trk.append(Message("control_change", channel=ch, control=10, value=pan_override.get(ch, PANS.get(ch, 64)), time=0))
        track_for[ch] = trk

    # 音符消息
    msgs = {ch: [] for ch in by_chan}
    note_count = 0
    rng = random.Random(args.seed)
    # 真人感抖动参数：时间抖动 ±12ms、力度 ±8%、和弦内音符按音高低→高错开 0~10ms
    tick_per_ms = (args.cpm / 60) * tpc / 1000.0  # 1ms = 多少 tick
    for e in events:
        ch = chan_of(e["s"])
        start = int(round(e["begin"] * tpc))
        ext = e["legato"] or e["clip"] or 1.0
        dur = int(round((e["end"] - e["begin"]) * tpc * ext))
        # release（秒）：引擎行为 = 时值满后自然淡出（superdough 实测，单位秒）。
        # MIDI 近似 = 音符延长 release 时长，由 SF2 release 包络在 note-off 后接管淡出。
        if e.get("release"):
            dur += int(round(e["release"] * (args.cpm / 60) * tpc))
        vel = max(1, min(127, round(e["gain"] * 127)))
        # 力度曲线：<1 时扩展弱音动态（如 0.75 → 弱音不再贴地）
        if args.vcurve != 1.0:
            vel = max(1, min(127, round(127 * (e["gain"] ** args.vcurve))))
        # 力度整体抬升：gain→velocity 线性映射导致多数曲子"全员耳语"（2026-08-23 诊断），
        # velmult/veladd 把整体抬回正常演奏力度，相对强弱不变
        if args.velmult != 1.0 or args.veladd != 0.0:
            vel = max(1, min(127, round(vel * args.velmult + args.veladd)))
        # 分段抬升：弱音（耳语）大幅抬升、中等适度、爆点原样保留（防 SFX 削波）
        if args.velmode == "piecewise":
            if vel <= 40:
                vel = min(127, round(vel * 2.0))
            elif vel <= 70:
                vel = min(127, round(vel * 1.35))
        # humanize：微时值 + 力度抖动（只对 note_on 生效，note_off 跟随）
        dt = 0
        if args.humanize > 0:
            dt = int(round(rng.uniform(-1, 1) * args.humanize * 12 * tick_per_ms))
            vel = max(1, min(127, round(vel * rng.uniform(1 - 0.08 * args.humanize, 1 + 0.08 * args.humanize))))
        note_count += 1
        pitch = DRUM_MAP[e["s"]] if e["s"] in DRUM_MAP else to_midi(e["note"])
        msgs[ch].append((start + dt, "on", pitch, vel, e["s"]))
        msgs[ch].append((start + dt + dur, "off", pitch, 0, e["s"]))

    # --safeoff：同一通道同一音高上，前一个音的 note_off 若晚于后一个音的 note_on，FluidSynth 会把
    # 后一个音当场掐掉（它的 note_off 只认「还在按着的那个」）。release／legato>1／humanize 抖动都会造成这种晚到。
    # 处理：把前一个音的收尾提前到后一个音起音前 1 tick；同一时刻的同音合并成一个（取较响、较长者）。
    if args.safeoff:
        clamped = merged = 0
        for ch in msgs:
            lst = msgs[ch]
            by_pitch = defaultdict(list)
            for i in range(0, len(lst), 2):
                by_pitch[lst[i][2]].append(i)
            drop = set()
            for idxs in by_pitch.values():
                idxs.sort(key=lambda i: lst[i][0])
                kept = []
                for i in idxs:
                    if kept and lst[kept[-1]][0] == lst[i][0]:
                        k = kept[-1]
                        off = max(lst[k + 1][0], lst[i + 1][0])
                        if lst[i][3] > lst[k][3]:
                            drop.add(k); kept[-1] = i; k = i
                        else:
                            drop.add(i)
                        lst[k + 1] = (off,) + lst[k + 1][1:]
                        merged += 1
                    else:
                        kept.append(i)
                for a, b in zip(kept, kept[1:]):
                    if lst[a + 1][0] >= lst[b][0]:
                        lst[a + 1] = (max(lst[a][0] + 1, lst[b][0] - 1),) + lst[a + 1][1:]
                        clamped += 1
            if drop:
                msgs[ch] = [m for j, m in enumerate(lst) if (j - j % 2) not in drop]
        note_count -= merged
        print(f"   safeoff: {clamped} 个收尾提前到下一个同音之前｜{merged} 组同时同音合并")

    # 共享通道的音色切换：按事件实际出现时刻换 program（自动计算；鼓通道无 program 概念，跳过）
    for ch in by_chan:
        if ch == DRUM_CH:
            continue
        cur = None
        for e in sorted(by_chan[ch], key=lambda x: x["begin"]):
            if e["s"] != cur:
                if cur is not None:
                    msgs[ch].append((int(round(e["begin"] * tpc)), "prog", PROGRAMS[e["s"]], 0, e["s"]))
                cur = e["s"]

    # 钢琴踏板（CC64）：每 cycle 换一次（和声节奏 = 每小节一换）
    if 0 in by_chan:
        for cyc in range(total_cycles):
            msgs[0].append((cyc * tpc, "pedal", 0, 0, ""))
            msgs[0].append((cyc * tpc + 20, "pedal", 0, 127, ""))

    for ch in sorted(by_chan):
        trk = track_for[ch]
        evs = sorted(msgs[ch], key=lambda x: (x[0], 0 if x[1] in ("off", "pedal", "prog") else 1))
        last = 0
        for t, typ, a, b2, _s in evs:
            dt = max(0, t - last)
            if typ == "on":
                trk.append(Message("note_on", channel=ch, note=a, velocity=b2, time=dt))
            elif typ == "off":
                trk.append(Message("note_off", channel=ch, note=a, velocity=0, time=dt))
            elif typ == "prog":
                trk.append(Message("program_change", channel=ch, program=a, time=dt))
            elif typ == "pedal":
                trk.append(Message("control_change", channel=ch, control=64, value=b2, time=dt))
            last = t
        trk.append(MetaMessage("end_of_track", time=2 * tpc))

    out = Path(args.output_mid)
    mid.save(out)
    print(f"✅ MIDI: {out}")
    print(f"   轨道: {len(mid.tracks)} | 时长: {mid.length:.1f}s | 音符: {note_count} | CPM: {args.cpm}")


if __name__ == "__main__":
    main()
