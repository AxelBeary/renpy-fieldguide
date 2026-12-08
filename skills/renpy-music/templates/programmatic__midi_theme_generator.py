"""
MIDI Theme Generator Template — programmatic-music-generation skill
Working implementation: multi-track, humanized, structured film-score form.
Modify MELODY / PROG / structure sections for your project.
"""
import mido
from mido import MidiFile, MidiTrack, Message, MetaMessage
import random

random.seed(42)  # reproducible; change seed for variation

TPB = 480  # ticks per beat

def n2m(name):
    """Note name ('f#4', 'bb2', 'd5', '~') → MIDI number or None."""
    name = name.strip().lower()
    if name in ('~', '-'):
        return None
    letter, rest = name[0], name[1:]
    acc = 0
    if rest.startswith('#'):
        acc, rest = 1, rest[1:]
    elif rest.startswith('b') and len(rest) > 1 and rest[1:].lstrip('-').isdigit():
        acc, rest = -1, rest[1:]
    return {'c':0,'d':2,'e':4,'f':5,'g':7,'a':9,'b':11}[letter] + acc + (int(rest) + 1) * 12

def bt(beats):
    return int(beats * TPB)

class TB:
    """TrackBuilder: collect events at absolute beats, emit delta-time MIDI track."""
    def __init__(self, name, program=None, channel=0):
        self.name, self.program, self.channel = name, program, channel
        self.events = []
    def add(self, beat, msg, key=0):
        self.events.append((bt(beat), key, msg))
    def note(self, beat, dur, pitch, vel, lag=0.0):
        if pitch is None:
            return
        t = beat + lag
        v = max(1, min(127, int(vel)))
        self.add(t, Message('note_on', channel=self.channel, note=pitch, velocity=v), 0)
        self.add(t + dur, Message('note_off', channel=self.channel, note=pitch, velocity=0), 2)
    def cc(self, beat, control, value):
        self.add(beat, Message('control_change', channel=self.channel, control=control,
                                value=max(0, min(127, int(value)))), 1)
    def build(self):
        tr = MidiTrack()
        tr.append(MetaMessage('track_name', name=self.name, time=0))
        if self.program is not None:
            tr.append(Message('program_change', channel=self.channel, program=self.program, time=0))
        self.events.sort(key=lambda e: (e[0], e[1]))
        last = 0
        for tick, _k, msg in self.events:
            tr.append(msg.copy(time=tick - last))
            last = tick
        tr.append(MetaMessage('end_of_track', time=0))
        return tr

# ═══ MUSIC MATERIAL (customize these) ═══════════════════
MELODY = "a4 d5 f#5 e5 d5 ~ b4 ~ g4 a4 b4 d5 f#5 e5 f#4 d4".split()
MEL_CONTOUR = [1.0, 0.92, 1.08, 1.0, 0.9, 0, 0.82, 0,
               0.85, 0.92, 1.0, 1.1, 1.14, 1.02, 0.85, 0.72]
PROG = [
    ["d3","a3","f#4","d5"], ["b2","f#3","d4","b4"],
    ["g2","d3","b3","g4"],  ["a2","e3","c#4","a4"],
]
BASS = ["d2","b1","g2","a2"]
ARP = ["d4","f#4","a4","d5","a4","f#4"]

# ═══ TRACKS ═════════════════════════════════════════════
piano   = TB('Piano',   program=0,  channel=0)
strings = TB('Strings', program=48, channel=1)
bass    = TB('Bass',    program=32, channel=2)
celesta = TB('Celesta', program=8,  channel=3)

# ═══ PERFORMANCE FUNCTIONS ══════════════════════════════
def play_melody(start, oct=0, vel_base=78, track=piano):
    for i, name in enumerate(MELODY):
        p = n2m(name)
        if p is None:
            continue
        beat = start + i * 2
        vel = int(vel_base * MEL_CONTOUR[i]) + random.randint(-3, 3)
        lag = 0.02 + random.uniform(-0.006, 0.010)
        track.note(beat, 1.95, p + oct, vel, lag=lag)
        if i % 2 == 0:  # sustain pedal per harmony
            track.cc(beat + 0.01, 64, 0)
            track.cc(beat + 0.06, 64, 127)

def play_chords(start, prog, swell=True, vel_range=(46, 54)):
    for ci, chord in enumerate(prog):
        beat = start + ci * 8
        vel = random.randint(*vel_range)
        for j, name in enumerate(chord):
            strings.note(beat + j * 0.04, 7.9, n2m(name), vel + random.randint(-2, 2))
        if swell:
            strings.cc(beat, 11, 72)
            strings.cc(beat + 3, 11, 90)
            strings.cc(beat + 6, 11, 96)
            strings.cc(beat + 7.5, 11, 84)

def play_bass(start, roots, vel=58):
    for i, name in enumerate(roots):
        bass.note(start + i * 8, 7.9, n2m(name), vel + random.randint(-3, 3))

def play_arp(start, n_beats, step=1.0, vel_base=36):
    idx, beat = 0, start
    while beat < start + n_beats - 0.01:
        wave = 0.85 + 0.3 * ((idx % 6) / 5)
        vel = int(vel_base * wave) + random.randint(-2, 2)
        celesta.note(beat, step * 0.7, n2m(ARP[idx % 6]), vel,
                     lag=random.uniform(-0.004, 0.006))
        beat += step
        idx += 1

# ═══ ASSEMBLY (customize structure) ═════════════════════
# Intro
play_chords(0, PROG[:2], swell=False, vel_range=(38, 44))
play_arp(8, 24, step=1.0, vel_base=28)
# Theme
play_melody(32, oct=0, vel_base=78)
play_chords(32, PROG, swell=True)
play_bass(32, BASS)
play_arp(32, 32, step=1.0, vel_base=34)
# Outro: ritardando + fade
for t in (piano, strings, bass, celesta):
    t.cc(176, 7, 90); t.cc(182, 7, 65); t.cc(186, 7, 40); t.cc(190, 7, 20)

# ═══ TEMPO TRACK ════════════════════════════════════════
meta = MidiTrack()
meta.append(MetaMessage('track_name', name='Meta', time=0))
meta.append(MetaMessage('time_signature', numerator=4, denominator=4, time=0))
tempo_events = [(0, 76), (176, 72), (182, 64), (186, 56), (190, 48)]
last_tick = 0
for beat, bpm in tempo_events:
    tick = bt(beat)
    meta.append(MetaMessage('set_tempo', tempo=mido.bpm2tempo(bpm), time=tick - last_tick))
    last_tick = tick
meta.append(MetaMessage('end_of_track', time=bt(196) - last_tick))

# ═══ SAVE ═══════════════════════════════════════════════
mid = MidiFile(ticks_per_beat=TPB)
mid.tracks.append(meta)
for t in (piano, strings, bass, celesta):
    mid.tracks.append(t.build())
mid.save("theme.mid")
print(f"Saved theme.mid | tracks={len(mid.tracks)} | length={mid.length:.0f}s")
