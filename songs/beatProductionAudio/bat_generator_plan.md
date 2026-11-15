# BAT stimulus generator: plan and status

Goal: give it any song, get back the same files the BAT uses now, ready to drop into the app.
Planned and built 2026-11-15 as an offline Python tool: `processing/bat_generator/` (usage, method and
acceptance results in its `README.md`). The app is unchanged.

## 1. What the current stimuli are (what the tool reproduces)

Per song, `MMBB/songs/beatProductionAudio/beatModified/` holds:

| File | How it was made |
|---|---|
| `baseSongs/<song>/<song>ModifiedLow.mp3` | **A short segment of L beats looped to ~90 s** (found 2026-11-15 by cross-correlating the excerpts with the original songs). The segment was cut by hand in Audacity (`*.aup3`) to start on a beat, and its length measured as F Audacity CD-frames (1/75 s). "Low" = low bitrate (~110 kb/s, 48 kHz), same loudness as `Modified` (mean −14 dB) |
| `<song>Beats/downmetronome_{0..7}.mp3` | `modifier<Song>.py`: a click (`beatUnit.wav`, 18 ms) every F/75/L s; track k = click moved k/8 beat later (`np.roll`); repeated for as many loops; `wavToMp3.sh` (lame) then `downSampleMp3.sh` (ffmpeg 128 kb/s, 44.1 kHz) |
| `bat.js` | one hand-written `generateContextTrial(songURL, beatsURL)` per song, fixed order |

| Song | L beats | Loop (s) | × loops | BPM | Segment start in original (s) |
|---|---|---|---|---|---|
| training | 9 | 4.51 | 5 | 120 | 0.05 |
| Habstrack (clowns) | 16 | 12.80 | 7 | 75 | 13.24 |
| Honeysuckle Rose | 16 | 7.52 | 12 | 128 | 31.41 |
| Lettuce | 16 | 10.12 | 9 | 95 | 0.80 |
| Floorplan "No Lie" | 8 | 3.69 | 25 | 130 | 1.05 |
| Soft Sand | 8 | 4.80 | 19 | 100 | 9.83 |
| Eclectic Electric | 24 | 18.44 | 5 | 78 | 19.53 |

Because the music is a loop with the same period as the clicks, the click grid cannot drift against the
music across the trial; within one loop it can, if the loop length is off. (An earlier version of this
plan read "no drift over 90 s" as evidence that the hand tempos were accurate; with loops that check
says nothing.) `bat_drift_check.py` is that earlier check.

Findings from the acceptance test:
- **Honeysuckle's loop is 57 ms short** (7.520 s; the song's own beats give 7.577 s). Within each loop
  the music drifts a full 1/8 beat against the clicks, then jumps back at the seam.
- In every song the existing clicks sit 0.07–0.39/8 beat (5–30 ms) before the music's beats as the
  tracker hears them. This may be part of why participants choose track 1 more than track 7.

## 2. The tool (built)

`processing/bat_generator/make_bat_stimulus.py <song> --name <id> --out <dir>`: Beat This! beats and
downbeats → constant grid fitted robustly in 60–140 BPM (tolerates missed/extra beats; swing phase
chosen by downbeats) → segment of `--loop-beats` (default 16) starting on a downbeat, auto-chosen or
`--start` → loop length refined so the seam repeats the groove → looped with 10 ms crossfades, −14 dB →
8 sample-accurate click tracks → same file names as now, plus `_bat.json`, `_qc.png` and two previews.
Refuses songs whose beats do not fit a constant tempo (exit code 2) unless `--force`; `--bpm` fixes a
wrong beat level; `--loop-beats 0` gives a continuous excerpt (with optional `--follow`).

**A person must listen to the two previews and the loop seam before a stimulus is used.**

## 3. Acceptance test (done)

`acceptance_test.py`: 13/15 pass (tempo within 0.5 %, phase within 1/16 beat).
On the 7 looped excerpts: 7/7. End to end from the originals: 5/7; Eclectic needs `--bpm 78`
(then matches, but the tool still flags it: tracker coverage 71 %), Honeysuckle differs because the
hand loop is short (see above).

## 4. Not done / decisions

- **App side.** `bat.js` hard-codes 7 trials. To use new songs: either add `generateContextTrial` lines
  by hand (the `_bat.json` holds the URLs), or make `bat.js` read a song manifest per study ID. Keep the
  current set unchanged while data collection runs.
- **Pipeline.** Scores use `tIndex` and `batSong`; a new song set needs its own feedback norms
  (`make_feedback_norms.py`) and must not be pooled with the current set.
- Who picks excerpts (tool or a person with `--start`); whether new sets are for new studies only.
- Whether to regenerate Honeysuckle with the correct loop length (would change the stimulus mid-collection).
- Nobody has listened to the generated previews yet.
