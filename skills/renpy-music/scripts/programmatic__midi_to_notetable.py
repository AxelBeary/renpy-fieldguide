#!/usr/bin/env python3
"""Dump a MIDI file into a readable note table (+ optional Parsons contour code).

Usage:
    python programmatic__midi_to_notetable.py <file.mid> [--parsons]

Output: tempo, time signature, program changes, then one line per note:
    start(beats)  dur(beats)  name  velocity  track
With --parsons, also prints the Parsons contour string (u/d/r, first note
omitted) for melody-identification searches (e.g. Musipedia melody-contour).

Requires: pip install mido
"""
import argparse
import mido

NAMES = ['c', 'c#', 'd', 'd#', 'e', 'f', 'f#', 'g', 'g#', 'a', 'a#', 'b']


def note_name(p: int) -> str:
    return NAMES[p % 12] + str(p // 12 - 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mid', help='path to .mid/.midi file')
    ap.add_argument('--parsons', action='store_true',
                    help='also print Parsons contour code (u/d/r)')
    args = ap.parse_args()

    m = mido.MidiFile(args.mid)
    tpq = m.ticks_per_beat
    tempo = 500000  # default 120 bpm if no set_tempo present
    for t in m.tracks:
        for msg in t:
            if msg.type == 'set_tempo':
                tempo = msg.tempo
    print(f'tempo={mido.tempo2bpm(tempo):.1f} bpm  ticks/beat={tpq}  tracks={len(m.tracks)}')
    for i, t in enumerate(m.tracks):
        for msg in t:
            if msg.type == 'track_name' and msg.name:
                print(f'track {i} name: {msg.name}')
            elif msg.type == 'program_change':
                print(f'track {i} program: {msg.program} (ch {msg.channel})')
            elif msg.type == 'time_signature':
                print(f'track {i} time sig: {msg.numerator}/{msg.denominator}')

    events = []
    for ti, t in enumerate(m.tracks):
        tick = 0
        active = {}
        for msg in t:
            tick += msg.time
            if msg.type == 'note_on' and msg.velocity > 0:
                if msg.note in active:  # re-attack: close previous instance first
                    st, vel = active.pop(msg.note)
                    events.append((st / tpq, (tick - st) / tpq, msg.note, vel, ti))
                active[msg.note] = (tick, msg.velocity)
            elif msg.type == 'note_off' or (msg.type == 'note_on' and msg.velocity == 0):
                if msg.note in active:
                    st, vel = active.pop(msg.note)
                    events.append((st / tpq, (tick - st) / tpq, msg.note, vel, ti))
    events.sort()
    print(f'\n{len(events)} notes:')
    for st, dur, pitch, vel, ti in events:
        print(f'  start={st:8.2f}  dur={dur:6.2f}  {note_name(pitch):4s}  v{vel}  trk{ti}')

    if args.parsons and events:
        code = []
        prev = events[0][2]
        for _st, _dur, pitch, _vel, _ti in events[1:]:
            code.append('u' if pitch > prev else 'd' if pitch < prev else 'r')
            prev = pitch
        print('\nParsons contour (first note omitted; u=up d=down r=same):')
        print(''.join(code))
        print('(paste into Musipedia melody-contour search)')


if __name__ == '__main__':
    main()
