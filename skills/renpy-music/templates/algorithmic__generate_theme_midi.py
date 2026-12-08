"""
Multi-track MIDI theme generator template.
Proven working with mido 1.3.3 + Python 3.13.
Modify the note lists and program numbers for your project.
"""
import mido
from mido import MidiFile, MidiTrack, Message, MetaMessage

BPM = 76
TICKS_PER_BEAT = 480
TEMPO = mido.bpm2tempo(BPM)

def note_name_to_midi(name):
    """Convert note name ('f#4', 'd5', 'a#2') to MIDI number."""
    if name == '~':
        return None
    notes = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}
    name = name.strip().lower()
    sharp = '#' in name
    flat = 'b' in name and name[0] != 'b'
    base = name[0]
    midi_note = notes[base]
    if sharp:
        midi_note += 1
        octave = int(name[2:])
    elif flat:
        midi_note -= 1
        octave = int(name[2:])
    else:
        octave = int(name[1:])
    return midi_note + (octave + 1) * 12

def beats_to_ticks(beats):
    return int(beats * TICKS_PER_BEAT)

# ═══ DEFINE YOUR COMPOSITION HERE ═══
# Melody: list of note names, each lasting MELODY_BEATS
melody_notes = "a4 d5 f#5 e5 d5 ~ b4 ~ g4 a4 b4 d5 f#5 e5 f#4 d4".split()
MELODY_BEATS = 2  # half notes

# Chords: list of chord note-lists, each lasting CHORD_BEATS
chords = [
    ["d4", "f#4", "a4"],
    ["b3", "d4", "f#4"],
    ["g3", "b3", "d4"],
    ["a3", "c#4", "e4"],
]
CHORD_BEATS = 8  # 2 bars each

# Bass: one note per BASS_BEATS
bass_notes = ["d2", "b1", "g2", "a2"]
BASS_BEATS = 8

# Arpeggio: cycling pattern, one note per beat
arp_notes = ["d4", "f#4", "a4", "d5", "a4", "f#4"]
TOTAL_BEATS = 32  # 8 bars × 4 beats

# ═══ BUILD MIDI ═══
mid = MidiFile(ticks_per_beat=TICKS_PER_BEAT)

# Track 0: Meta
meta = MidiTrack()
mid.tracks.append(meta)
meta.append(MetaMessage('track_name', name='Meta', time=0))
meta.append(MetaMessage('set_tempo', tempo=TEMPO, time=0))
meta.append(MetaMessage('time_signature', numerator=4, denominator=4, time=0))
meta.append(MetaMessage('end_of_track', time=beats_to_ticks(TOTAL_BEATS)))

# Track 1: Melody (program 11 = Vibraphone)
mel = MidiTrack()
mid.tracks.append(mel)
mel.append(MetaMessage('track_name', name='Melody', time=0))
mel.append(Message('program_change', channel=0, program=11, time=0))
for name in melody_notes:
    midi_note = note_name_to_midi(name)
    if midi_note is None:
        mel.append(Message('note_on', note=0, velocity=0, time=beats_to_ticks(MELODY_BEATS)))
    else:
        mel.append(Message('note_on', note=midi_note, velocity=85, time=0))
        mel.append(Message('note_off', note=midi_note, velocity=0, time=beats_to_ticks(MELODY_BEATS)))
mel.append(MetaMessage('end_of_track', time=0))

# Track 2: Chords (program 48 = String Ensemble)
ch = MidiTrack()
mid.tracks.append(ch)
ch.append(MetaMessage('track_name', name='Strings', time=0))
ch.append(Message('program_change', channel=1, program=48, time=0))
for chord in chords:
    midi_notes = [note_name_to_midi(n) for n in chord]
    for mn in midi_notes:
        ch.append(Message('note_on', channel=1, note=mn, velocity=50, time=0))
    ch.append(Message('note_off', channel=1, note=midi_notes[0], velocity=0, time=beats_to_ticks(CHORD_BEATS)))
    for mn in midi_notes[1:]:
        ch.append(Message('note_off', channel=1, note=mn, velocity=0, time=0))
ch.append(MetaMessage('end_of_track', time=0))

# Track 3: Bass (program 32 = Acoustic Bass)
ba = MidiTrack()
mid.tracks.append(ba)
ba.append(MetaMessage('track_name', name='Bass', time=0))
ba.append(Message('program_change', channel=2, program=32, time=0))
for name in bass_notes:
    mn = note_name_to_midi(name)
    ba.append(Message('note_on', channel=2, note=mn, velocity=70, time=0))
    ba.append(Message('note_off', channel=2, note=mn, velocity=0, time=beats_to_ticks(BASS_BEATS)))
ba.append(MetaMessage('end_of_track', time=0))

# Track 4: Arpeggio (program 9 = Glockenspiel)
ar = MidiTrack()
mid.tracks.append(ar)
ar.append(MetaMessage('track_name', name='Arpeggio', time=0))
ar.append(Message('program_change', channel=3, program=9, time=0))
beat_count = 0
arp_idx = 0
while beat_count < TOTAL_BEATS:
    name = arp_notes[arp_idx % len(arp_notes)]
    mn = note_name_to_midi(name)
    ar.append(Message('note_on', channel=3, note=mn, velocity=40, time=0))
    ar.append(Message('note_off', channel=3, note=mn, velocity=0, time=beats_to_ticks(0.75)))
    ar.append(Message('note_on', channel=3, note=0, velocity=0, time=beats_to_ticks(0.25)))
    beat_count += 1
    arp_idx += 1
ar.append(MetaMessage('end_of_track', time=0))

# ═══ SAVE ═══
output = "theme.mid"
mid.save(output)
print(f"Saved: {output} ({len(mid.tracks)} tracks, ~{TOTAL_BEATS * 60 / BPM:.1f}s)")
