# MMBB-MB online test battery: specification and summary

Last verified: 2026-09-25 (§3.8 added 2026-10-01)

This document is built from the code only. Paths are relative to `/Users/pdealcan/Documents/code/mmbb/`. Anything the code does not settle is marked **unverified**. Secrets such as API tokens and `.env` contents are left out on purpose.

---

## 1. Overview

The MMBB-MB (Music, Movement and Brain Battery) is a browser-based test battery, mainly for smartphones. It was built for the Centre of Excellence in Music, Mind, Body and Brain (`MMBB/README.md`). It measures musical and movement abilities through seven sub-batteries. Participants can do them in any order from a battery-selection page.

| # | Portal tile (eng / fi) | Internal task name (`studyIDs.js`) | Implementation | What it measures |
|---|---|---|---|---|
| 1 | Movement / Liike | `Movement` | `MMBB/src/batteries/movementWrap.html` + `movement.js` | Free and beat-synchronised body movement, recorded by the phone accelerometer and gyroscope |
| 2 | Singing / Laulaminen | `Singing` | `MMBB/src/batteries/singing.html` | Pitch matching, melody reproduction, familiar and novel song singing (microphone recordings) |
| 3 | Emotion 1 / Tunteet 1 | `EmotionAdaptive` (URL `part=One`) | `MMBB/src/batteries/emotionAdaptive.html` | Adaptive (IRT-based) 2-alternative forced choice music-emotion recognition. Referred to as "SMART" in the project; the word "SMART" does not appear in the code |
| 4 | Emotion 2 / Tunteet 2 | `EmotionAdaptive2` (URL `part=Two`) | same file, `part=Two` | Valence, energy (arousal), emotion-strength and liking slider ratings of 15 fixed excerpts |
| 5 | Rhythm / Rytmi | `Rhythm` | `MMBB/src/batteries/rhythm.html` + `tapping.js` + `bat.js` | Finger tapping on the touchscreen, plus a Beat Alignment Test (BAT) |
| 6 | Survey / Kysely | `SharedMeasures` | `MMBB/src/batteries/sharedMeasurements.html` + `sharedMeasurements.js` | Demographics, music background, STOMP, BMRQ ("Barcelona"), BMMR, Goldsmiths-style perception, singing and dancing items (Gold-MSI / Gold-DSI subsets) |
| 7 | Perception / Havaitseminen | `MBEMA` | `MMBB/src/batteries/mbema.html` | Short MBEMA: melody discrimination, rhythm discrimination, melodic memory |

Tile labels come from `taskIcons` in `MMBB/utils/translations.js`. Their approximate durations are shown on the portal only for `version: "short"` studies (`mmbbLogin/public/chooseBattery.js`): Movement ~10′, Singing ~10′, Emotion 1 ~10′, Emotion 2 ~10′, Rhythm ~15′, Survey ~15′, Perception ~15′.

The code also contains older or side-study tasks that are not part of the seven core sub-batteries:
- `emotion.html` is the older non-adaptive "Emotion" task, used by study IDs `emotion`, `emotionOld` and `mahku`.
- `deniz.html` is a tempo-preference study in which participants choose between fast and slow versions of songs in `songs/deniz_groove/`. It hard-codes `studyID = "tempo"`.
- `dance_poser.html` rates dance videos in `videos/dance_poser/`.
- `survey.html`, `frontSurvey.html` and `postQuestionnaire.html` belong to Friends & Strangers.
- `micTest.html` is a YIN pitch-detection test page.
- `questionnaires.js` holds Finnish TIPI, IRI and mini-SPIN questionnaires. It is not referenced by any battery (**unverified** whether it is used anywhere).

---

## 2. Architecture

### 2.1 Tech stack

| Layer | Technology | Where |
|---|---|---|
| Experiment runtime | jsPsych 7.1.2 (loaded from unpkg) plus local and custom plugins | `MMBB/jspsych/dist/`, `MMBB/jspsych/dist/custom/` |
| Custom plugins | `extension-accelerometer.js` (DeviceMotion), modified `plugin-audio-button-response.js` (multi-tap RT arrays and audio latency), `plugin-emotion-audio-button-response.js`, `plugin-html-multi-slider-response.js`, `plugin-html-songselector-response.js`, `plugin-instructions-timedout.js`, `plugin-html-audio-response.js` (mic, base64) | `MMBB/jspsych/dist/` |
| Hosting and data | JATOS: each sub-battery is its own JATOS study, reached by a public "publix" link | `MMBB/utils/studyLinks.js` |
| Login portal | Node/Express + Pug, FusionAuth OAuth2 with PKCE | `mmbbLogin/` |
| Legacy auth | Firebase Auth. Still loaded by the batteries and by `MMBB/pages/chooseBattery.html`, but the login has moved to FusionAuth | `MMBB/backend/*.js` |
| Translations | CSV → JSON → a single `translations.js` | `MMBB/utils/translationsProcess/` |
| Stimulus prep | Python (pydub, pandas), Sonic Visualiser annotations | `MMBB/songs/beatProductionAudio/modifier*.py`, `processing/beat_annotation/` |

### 2.2 Participant flow

```
mmbb.fi (MMBB/index.html; CNAME = mmbb.fi)
  └─ redirect → https://mmbb.ltdk.helsinki.fi/login?lang=..&studyID=..
       (mmbbLogin routes/index.js "/" stores lang, studyID, uniqueID in the session)
       └─ /initial.html → "Login" / "Register" buttons → FusionAuth (:9111/oauth2/authorize | /oauth2/register)
            ├─ register → /postreg → authorize
            └─ /oauth-redirect (PKCE code exchange, user fetched by JWT)
                 └─ /chooseBattery.html?user=<FusionAuth user id>&clientID=..&lang=..&studyID=..&uniqueID=..
                      (mmbbLogin/public/chooseBattery.js shows only the tiles in studyIDtasks[studyID].timeline)
                      └─ click tile → JATOS publix link ?lang&user&studyID&uniqueID[&part=One|Two]
                           └─ battery runs (jsPsych inside jatos.onLoad)
                                └─ jatos.endStudyAndRedirect(chooseBatteryLink?...&<Task>=done)
                                     → chooseBattery marks that tile light green (cookie, ~10 days)
```

- **URL query parameters.** These carry all identity and study state:
  - `user` is the userID, i.e. the FusionAuth user id.
  - `studyID` defaults to `"main"`.
  - `lang` defaults to `"eng"`.
  - `uniqueID` is an optional external participant key. The portal sets it to `"unknown"` when it is missing.
  - `part` (Emotion only), `version` (Survey only) and `nodeIndex`/`trialIndex` (Movement and Rhythm paging) are also used.
  - Each battery reads these through `jatos.urlQueryParameters` and stamps `userID, lang, studyID, uniqueID, timeBegin, timeEnd` onto every trial with `jsPsych.data.addProperties`.
- **studyID → tasks.** The mapping lives in `MMBB/utils/studyIDs.js`, with an identical copy in `mmbbLogin/public/utils/studyIDs.js`. Each entry has the form `{timeline: [...tasks], version: "full" | "short"}`. The first `var studyIDtasks` in the MMBB copy is dead code because a second declaration overrides it. `version` switches the Movement and Rhythm timelines to their short variants.
- **Completion tracking.** The return URL carries `Movement=done`, `EmotionOne=done`, `EmotionTwo=done`, `MBEMA=done`, `Singing=done`, `SharedMeasures=done` or `Rhythm=done`. `chooseBattery.js` stores these as cookies. `MMBB/backend/setupLogFile.js` contains JATOS log-file helpers, but they are not called from the battery pages (**unverified** whether they are used).
- **Legacy page.** `MMBB/pages/chooseBattery.html` is the older Firebase-based selector. It treats `studyIDtasks[studyID]` as an array, which no longer matches the object structure, so it is legacy code. The live selector is served by the login portal (`studyLinks.chooseBatteryLink` points to `https://mmbb.ltdk.helsinki.fi/chooseBattery.html`).

### 2.3 How results reach JATOS

| Battery | Mechanism |
|---|---|
| Movement, Rhythm | The timeline is split into nodes and trials (`completeSequence[nodeIndex][trialIndex]`). After each chunk, `jatos.appendResultData(data)` runs, then the page redirects to the same publix link with `nodeIndex`/`trialIndex` incremented. This limits data loss on long accelerometer and tapping trials. At the end it calls `jatos.endStudyAndRedirect(chooseBattery…)`. Every chunk opens a new JATOS study run, so one participant produces many study results. `processing/processing_pipeline/fetchJATOS.py` notes the rhythm export has about 10.5k results. |
| Singing | `on_trial_finish` calls `jatos.appendResultData` for every trial. Recording trials also call `jatos.submitResultData(all data)`. Audio is stored as base64 in each trial's `response` field (`plugin-html-audio-response.js`). |
| Emotion 1/2, MBEMA, Survey | A single `jatos.endStudyAndRedirect(url, allData)` at the end. |

Every battery loads `MMBB/utils/preventRefresh.js`, which sets an `onbeforeunload` warning. `allowRefresh()` clears it before redirects.

### 2.4 Devices and sensors

| Sensor / input | Used by | Code evidence |
|---|---|---|
| Accelerometer and gyroscope (`devicemotion`) | Movement | `extension-accelerometer.js` records `acceleration.x/y/z` (without gravity), `rotationRate.alpha/beta/gamma`, `t` (ms from trial load) and `timeAudio`. On iOS it calls `DeviceMotionEvent.requestPermission()`. |
| Touchscreen (`touchstart` on mobile, `mousedown` on desktop) | Tapping, and the BAT button grid | modified `plugin-audio-button-response.js` |
| Microphone (MediaRecorder) | Singing | `jsPsychInitializeMicrophone`, `jsPsychHtmlAudioResponse` |
| Audio output | all batteries | Instructions ask for wired headphones or the phone loudspeaker and no Bluetooth (`recurring.instruction4`). The general intro includes an audio check with `elPesebre.mp3`. |

OS detection (`MMBB/utils/identifyOS.js`) chooses iOS or Android screen-lock instructions and audio-check variants (`MMBB/src/batteries/generalIntro.js`).

---

## 3. Sub-battery specifications

Shared components come from `generateGeneralIntroWrap()` in `MMBB/src/batteries/generalIntro.js`:
- privacy notice and informed consent PDFs in iframes (skipped for `m8`)
- a requirements page
- iOS or Android "don't lock the screen" instructions
- an audio check
- a "getting help?" yes/no question

In the full version, most tasks end with a 1–5 "How easy was it?" Likert rating (`recurring.howEasy`).

### 3.1 Movement (`movementWrap.html`, `movement.js`)

Every block has the same sequence:
1. Instructions.
2. Fullscreen.
3. "Put phone in pocket", 7 s audio (`songs/movementTapAudio/instructionsAudio/phonePocket{ENG|FI|PT}.mp3`).
4. Countdown, 6.5 s.
5. Recording trial, with the accelerometer extension active.
6. "Pick up phone", 10 s audio.
7. Ratings (full version only).

| Block | Stimulus | Duration | Ratings (full version) |
|---|---|---|---|
| 1 | Silence (`silence.wav`), spontaneous movement | 30 s | difficulty; "where did you keep the phone" (free text) |
| 2 | Metronome with tempo changes, `songKeys['9']` (`metronome_const_tempo`) | 63 s | difficulty, beat liking, groove ("how much did it make you move"), phone location |
| 3 | El Pesebre (Afrosound), `songKeys['7']` | 63 s | difficulty, familiarity, liking, groove, "heard this song before" (yes/no/don't know), phone location |
| 4 | Self-chosen song: participant previews 6 songs (`songs/movementTapAudio/vitrineSongs/1–6.mp3`, song selector), then gets a random tempo version of it (`songKeys['1'…'6']`) | 63 s | same as block 3, plus height/weight |

- Each stimulus in `songs/movementTapAudio/modifiedAudio/` comes in 6 versions, one for each order of three tempo segments. The file name encodes `__stretchfactor__a__b__c`, e.g. `1__1_25__0_75188`. The version is chosen at random (`MMBB/songs/movementTapAudio/songKeysNames.js`).
- The stretch factor is a time-stretch. For Seeb, factors 1 / 1.25 / 0.752 give about 100 / 80 / 133 BPM (`processing/beat_annotation/bpms/`).
- The pool contains Porter, Seeb, Beats Antique, Hypnotic Brass Ensemble, Calvin Harris, Emad Sayyah, El Pesebre, an agogo-hemiola metronome and constant metronomes (keys 1–11).
- The song names shown on the selector (`songNames` in `movement.js`) do not line up with the vitrine files. The selector only shows "Song 1…6" labels (**unverified** mapping).
- **Recorded per trial:** `accelerometer_data` = `[{x, y, z, t, timeAudio, alpha, beta, gamma}]`, `stimulus`, and jsPsych defaults. Likert and survey responses carry a `song` field.
- **Short version** (`version: "short"`): same 4 blocks, no ratings, height/weight at the end.

### 3.2 Singing (`singing.html`)

The timeline runs in this order:
1. Consent PDFs.
2. Welcome.
3. General intro.
4. Microphone selection.
5. A 5 s test recording with playback and a "record again" loop.
6. Voice selection: woman, man or child, then low, mid or high range. Woman and child both map to `Female` stimuli.

The task blocks follow. Stimuli are sung by a voice matched to the participant's choice, from `songs/singing/<set>/<Female|Male>/<Low|Mid|High>…`.

| Block | Trials | Recording length | Stimuli |
|---|---|---|---|
| Single tones (sing back) | 8, random order | 5 s | `SingleTones/<voice>/<range>_1…8` |
| Tone repetition (heard twice, then sing) | 8, random | 7 s | same set, played twice via `audiorep2`, onset-to-onset = tone duration + 1 s (`MMBB/utils/stim_dur_singing.js`) |
| Tone sequences | 10, random | 15 s | `ToneSequences/<voice>/<range>_1…10` |
| Tone sequence repetition | 10, random | 20 s | same set, played twice |
| Familiar song from memory | 1 | 30 s | Lyrics shown. "Happy Birthday" in English, "Paljon onnea vaan" in Finnish |
| Familiar song, sing-along | 1 | 30 s | `HappyBirthday` / `PaljonOnneaVaan` backing |
| Novel song (hear 3 times, sing along) | 1 | 60 s | `KelloLaulu` (fi) / `TimeItIs` (eng) |

- **Order:** tones vs. tone repetition, sequences vs. sequence repetition, and memory vs. sing-along are each counterbalanced at random (p = 0.5). Each block ends with a 1–5 difficulty rating.
- **Recorded per trial:** base64 audio (`response`), `rt`, `estimated_stimulus_onset`, `id` (e.g. `tone3`, `toneseqrep7`, `famsong_memory`, `novsong`), `level`, and `wav` (the stimulus path).
- **Missing stimuli:** `songs/singing/TimeItIs/` is not in the repo. Only `HappyBirthday`, `KelloLaulu`, `PaljonOnneaVaan`, `SingleTones` and `ToneSequences` exist. The English novel song must therefore live only on the server (**unverified**).
- Singing is not fetched by `fetchJATOS.py`. `first_stage.py` reads only its metadata. Singing audio is rated through a separate offline workflow.

### 3.3 Emotion 1: adaptive emotion recognition (`emotionAdaptive.html`, `part=One`)

- **Task:** a music excerpt plays and the participant picks which of two emotions it expresses. The five emotions are angry, fearful, happy, sad and tender, shown as images from `images/emotion/`. Answers are not allowed while the clip plays. The prompt changes after 10 s (`update_onset: 10000`).
- **Practice:** 2 example trials from `MMBB/utils/emotion_data/example_info.js`.
- **Main block:** N = 20 trials (N = 10 for `m8`). Each emotion is the target 4 times, in shuffled order.
- **Item bank:** 542 pairwise items built from 100 film-soundtrack excerpts (`songs/emotionAudio/trimmed_mp3/NNN.mp3`, 110 files). Metadata are in `trial_info.js`, with columns `Label, Label1, Label2, Trials, Track110, Difficulty, TargetEmo, Soundtrack` (`trial_info_labels.txt`).
- **Adaptive algorithm:**
  - θ is estimated on a grid from −6 to 6 in steps of 0.02 (601 points).
  - The first 2 items are picked near starting difficulties ±0.5 (order randomised).
  - After that, the next item is the one with maximum Fisher information at the current θ among unplayed excerpts of the target emotion (`information.js`, 601 × 542).
  - The θ update starts as a step-halving rule. Once the response pattern contains both a correct and an incorrect answer, it switches to Newton–Raphson maximum likelihood with guessing = 0.5, using `pstar.js`, max jump 0.25, convergence 0.02 and 200 iterations.
- **Recorded per trial:** `response`, `rt`, `Correct_emotion`, `Wrong_emotion`, `Trial`, `Track`, `Soundtrack`, `Theta`, `Theta_idx`, `Difficulty`, `Correct_response`, `Optimizer`, `Iterations`, `Epoch`, `part="one"`.

### 3.4 Emotion 2: dimensional ratings (`emotionAdaptive.html`, `part=Two`)

- 15 fixed excerpts from `songs/emotionAudio/trimmed_part2_mp3/`: 091, 010, 093, 026, 077, 055, 037, 078, 088, 052, 028, 041, 096, 065, 018. They are presented in random order, each for 8.2 s (`stim_dur = 8200`).
- Each excerpt is followed by three slider screens, each with a "listen again" button:
  1. valence (very negative → positive) and energy (very low → very high), shown together
  2. strength of expressed emotion (not at all → very strong)
  3. liking (strongly disliked → strongly liked)
- `require_movement: true` on all sliders.
- The git log records 15 trials (commit `7d1546d "15 trials in emotion2"`).
- A demographics survey (`demographics`: age, gender, feedback) is defined but not included in any timeline.

### 3.5 Rhythm (`rhythm.html`, `tapping.js`, `bat.js`)

The order is front page, general intro, then **Tapping and BAT in random order**. That order is stored in the cookie `sequenceTrial` for 1 day so that it survives the page-reload paging. For `alicia` and `m8`, only tapping runs.

**Tapping** (`tapping.js`): the phone lies on a table and the participant taps a large on-screen button with the index finger.

| Trial | Stimulus | Duration |
|---|---|---|
| 0 | Silence, spontaneous tapping at a natural rate | 30 s |
| 1 | Metronome with tempo changes, `songKeys['11']` | 63 s |
| 3 | El Pesebre with tempo changes, `songKeys['7']` | 63 s |

- The full version adds a difficulty rating after each trial.
- `alicia` and `m8` get only trials 0 and 1.
- **Recorded:** `rt` (array of tap times in ms from audio start, using the AudioContext clock), `rtAudio` (performance.now based), `baseLatencyBegin/End`, `outputLatencyBegin/End`, `stimulus`. The rhythm battery also appends `performance` (resource timing) and `infoUser` (user agent).
- `random(0, length)` in `tapping.js` uses an exclusive upper bound, so every index is valid.

**BAT (Beat Alignment Test)** (`bat.js`, `jspsych/dist/custom/beatProductionFunctions.js`):
- **Structure:** 11 instruction pages, then 1 training excerpt and 6 test excerpts. The excerpts are habstrack/clowns, Honeysuckle Rose, Lettuce, Floorplan "No Lie", Soft Sand and Eclectic Electric (`songs/beatProductionAudio/beatModified/baseSongs/`).
- **Audio setup:** for each excerpt, 8 click tracks (`downmetronome_0…7.mp3`) start together with the song. Each track is shifted by one eighth of a beat (built by `modifier*.py` with pydub and `np.roll`). Only one track is audible at a time.
- **Participant task:** 8 circular buttons select the audible track. The participant adjusts until the clicks feel aligned. There is a 90 s countdown, and "Continue" becomes active after 2 s.
- **Initial offset:** drawn at random from {1, 2, 3, 5, 6, 7}. Track 0 is aligned and track 4 is the half-beat (upbeat), so neither is used as a start. Verified 2026-11-15: `modifier*.py` puts one click per beat at eighth-slot `shiftN` (`np.roll`), so track *k* is *k*/8 beat **late** (7 = 1/8 beat early); in the data, 0 is the most common final answer for every song (28–51 %); 4 is second in three of six test songs, track 1 in the other three.
- **Track mapping:** button `bat<i>` plays track (*i* − initialOffset) mod 8 (`rotateArray`), so the position of the aligned track in the grid changes every excerpt. The buttons are laid out 3-2-3 in reading order (`bat0`…`bat7`); the `deg-*` ring classes are commented out of `generalCSS.css`. One click = jump to that track (gain 1, others 0); all 9 sources play from Start, so switching is seamless.
- **The excerpts are loops:** each `*ModifiedLow.mp3` is a segment of 8–24 beats (3.7–18.4 s) of the original song, looped 5–25 times to ~90 s; the click period equals the loop length (`modifier*.py`: `beats`, `frames`/75 s, `repetitions`). Honeysuckle's loop is 57 ms shorter than the music's own 16 beats, so its music drifts 1/8 beat against the clicks within each loop (found 2026-11-15). Table and a generator for new songs: `songs/beatProductionAudio/bat_generator_plan.md`, `processing/bat_generator/` (main repo).
- **Timing:** the song and the 8 click tracks start together when the participant presses Start. The progress bar runs 90 s from Start (`startCountdown(9000)` × 10 ms), but `trial_duration: 90000` counts from the trial load, so the real limit is 90 s minus the time before Start. Test excerpts and their click tracks are 89.5–92 s; the training audio is 22.5 s, so the training trial can run on in silence.
- **Recorded:** `offset` (final track index = `window.count`; equals `initialOffset` if never clicked), `initialOffset`, `nChanges` (button presses; reset per excerpt because each excerpt is its own page load), `batSong`.
- **Full version:** each excerpt is followed by "how satisfied with the alignment" and difficulty ratings (1–5).
- **Order and scoring:** training + 6 songs always in the same order, so song and position are confounded. Pipeline score per participant = mean of 8 − `offset` over all 7 trials incl. training (`feature_extraction/bat/features.py`); the feedback page drops the training trial. 8 − offset is linear, not circular (open issue in `paper/open_issues.md`).
- **Quirks found in the 2026-11-15 code read (not fixed):** (1) on load `bat0` is highlighted, but the audible track is `initialOffset`, which is button 2×`initialOffset` mod 8, so the highlight is wrong until the first press; (2) `instruction3` ("let's continue", "you will hear 6 songs") is defined but not in the timeline, so nothing marks the end of practice; (3) the ±1/8-beat errors are asymmetric (track 1 chosen more than track 7 in every test song; Soft Sand: track 1 26 % vs track 0 28 %), which may mean the click grid of some excerpts sits slightly early.

### 3.6 Survey / shared measures (`sharedMeasurements.js`)

- `version` comes from a URL parameter, not from `studyIDs.js`: none = long, `short`, or `basic`.
- One question per screen, as drop-downs or text fields (jsPsych survey plugin).

| Section | Long version content |
|---|---|
| Personal background | Birth date (date input), country, gender (+ "other" text), education (+ "other" text), primary and secondary language (drop-downs with about 90 languages) |
| Musical background | 14 items in total; frequency items are skipped when the participant answers "never". Items: singing, instrument and dance hobby duration; current and past frequency; tuition; listening frequency; self-rated musicality |
| Musical preference | STOMP-style liking of 13 genres (blues … electronic), 7-point scale |
| Musical experiences | BMRQ ("Barcelona", 20 items), BMMR (14 items), 5-point agreement |
| Perception | Goldsmiths perception items (5 long / 3 short) |
| Singing | Goldsmiths singing items (5 / 3) |
| Dancing | Goldsmiths dance items (5 / 3), i.e. Gold-DSI style |

- **Short:** skips languages, 5 BMRQ items, 7 BMMR items, 3 items per Goldsmiths section.
- **Basic:** demographics only.
- Scale labels are in `sharedMeasurementsT` in `MMBB/utils/translations.js`. The mapping to the published Gold-MSI and Gold-DSI item numbers is **unverified**.

### 3.7 Perception: MBEMA short (`mbema.html`)

| Part | Stimuli | Trials | Response |
|---|---|---|---|
| 1 Melody | `songs/mbemaShort/1. Melody/bMelody - 1…20.wav` | 20 | same / different (images) |
| 2 Rhythm | `2. Rhythm/bRhythm - 1…20.wav` | 20 | same / different |
| 3 Memory | `3. Memory/bMemory - 1…20.wav` | 20 | "Have you heard this melody before?" yes / no |

- Each part starts with 2 practice items. A wrong answer triggers "repeat?" and the item can be replayed.
- Parts 1 and 2 run in random order (`trial_order` = 1 or 2). Part 3 is always last.
- Test items play in fixed numeric order.
- Each part ends with a 1–5 difficulty rating.
- The instruction text says "about 15 min" (`mbema.taskConsists`).
- **Recorded:** `response` (button index), `rt`, `stimulus`, `trial_order`.

### 3.8 Score feedback (`utils/feedback.js`, added 2026-10-01)

Sub-batteries whose score the browser can compute end with a "Your results" page. Each score is shown as **3 to 5 stars** (since 2026-10-02; colleagues found the earlier curve with a percentile too harsh). Everyone gets 3 stars. The other two are four half-stars, one per quartile reached, using the share of everyone tested so far who scored the same or worse: bottom quarter 3½, second 4, third 4½, top quarter 5. No numbers are shown (no percentile, no "k of n correct"). The mapping is `feedbackStars()` in `utils/feedback.js`.

**Off unless the battery URL has `feedback=true`** (any letter case; anything else, or nothing, means no page and no score computation). Rhythm and Movement pass the flag on across their page reloads (`feedbackUrlParam()`). The login portal builds battery links from `lang`, `user`, `studyID` and `uniqueID` only, so participants who come through the portal get no feedback unless the portal is changed to pass the flag on.

**The page adds nothing to the data.** It is not a jsPsych trial. It is shown after jsPsych has finished and the battery's data have been saved, and its Continue button then ends the study and redirects as before. The data are saved with `jatos.appendResultData(data)` followed by `jatos.endStudyAndRedirect(url)`; in jatos.js 3.8.5 (the Helsinki server) `endStudyAndRedirect(url, data)` does exactly that, so the stored results are the same as without feedback. Only the study end time moves by the time spent on the page. If no score can be computed, or anything fails, the battery redirects at once.

| Battery | When the page appears | Score (identical to the pipeline) |
|---|---|---|
| Rhythm (BAT) | at the end of Rhythm, after its last chunk is saved, whichever order tapping and BAT ran in | mean of 8 − final offset over the 6 test excerpts, training excerpt dropped (`feature_extraction/bat/features.py`) |
| Rhythm (tapping) | on the same page as BAT | **Variability** per trial (metronome, music), mean over the trials that have one; drawn on a log scale, lower is better (the axis is flipped so better is to the right) |
| Perception (MBEMA) | after the closing message, once the data are saved | proportion correct per part, with the answer keys of `processBatteries/mbema.py`; one curve per part that was run |
| Emotion 1 (SMART) | at the end, once the data are saved (not for `part=Two`) | `Theta` of the last adaptive trial |
| Movement | at the end of Movement, after its last chunk is saved | **PeriodConf** per trial (metronome bounce, El Pesebre, chosen song), mean over the trials that have one |

- Singing and Emotion 2 have no feedback.
- **Tapping and movement scores** come from `utils/featureExtraction.js`, a browser port of `processing_pipeline/feature_extraction/python_port/{tap,movement}.py`. It is bug-for-bug, like the pipeline: the movement autocorrelation peak is read one lag early, and Kuramoto uses untrimmed taps. It also applies the pipeline's filters: silence trials, ≤ 10 taps or no valid inter-tap interval for tapping; ≤ 5 samples, dead sensor (`trial_qc.py`: RMS < 0.5 or > 50 % zero samples) or no usable time axis for movement. Checked against the pipeline by `feature_extraction/js_port/verify.js` (exact to 1e-9, per segment, per trial and per participant). Beat annotations for all 60 stimuli are in `utils/feedbackAnnotations.js`. Computing one trial takes milliseconds, in the trial's `on_finish`, which only reads the data.
- Rhythm and Movement reload the page between trials, so scores are kept in `localStorage`: `mmbbFeedback_bat_<userID>` (final offsets), `mmbbFeedback_tap_<userID>` and `mmbbFeedback_movement_<userID>` (one score per stimulus). Each is cleared on its task's front page and after the feedback page. Without storage there is no page.
- If the pipeline's scoring changes (open issues: BAT scoring, PeriodConf lag, Kuramoto trimming, metronome annotation), change the browser code, re-run `verify.js` and regenerate the norms together.
- Reference curves: `utils/feedbackNorms.js`, generated by `analyses/reports/scripts/make_feedback_norms.py` from `~/Documents/data/processed/` with the validation reports' scores and exclusions. It holds n, mean, SD, the x-axis range and a score → count table, no ids, with `transform` and `lowerIsBetter` where needed. The stars use only the count table; mean, SD and range are left over from the curve. The same script writes `utils/feedbackAnnotations.js`. Re-run it after a data refresh and upload the files to JATOS.
- Text: `utils/translationsProcess/feedback.csv` (eng, fi) → `feedbackT` in `translations.js`. Styles: `.feedback*` in `src/styles/generalCSS.css`.
- Files on JATOS: `utils/{feedback,feedbackNorms,featureExtraction,feedbackAnnotations}.js`, plus the changed `utils/translations.js`, `src/styles/generalCSS.css`, `src/batteries/{bat.js,tapping.js,rhythm.html,mbema.html,emotionAdaptive.html,movement.js,movementWrap.html}`.

---

## 4. Languages and study-specific customisations

### 4.1 Translations

- **Pipeline:**
  1. Edit `MMBB/utils/translationsProcess/<ns>.csv`, which has columns `keys, eng, fi[, pt]`.
  2. Run `translationsProcess.js` (csvtojson) to write `<ns>.json`, each as `var <obj> = {...}`.
  3. Run `mergeFiles.js` to concatenate them into `MMBB/utils/translations.js`. It also copies the result into the login portal at a hard-coded path, `/Users/pdealcan/Documents/github/mmbbLogin/public/utils/translations.js`, which differs from the current checkout location.
- **Languages:** English (`eng`) and Finnish (`fi`) are complete. Portuguese (`pt`) exists only for `movement`, `recurring`, `initialInstructions`, `sharedMeasurementsT`, `taskIcons` and `buttons`. It is missing for emotion, MBEMA, BAT, tapping and singing, and Movement has PT instruction audio.
- The portal offers only English and Finnish buttons.
- Singing picks its songs by `lang`. Any language other than `eng` gets the Finnish songs.

### 4.2 Study IDs (`MMBB/utils/studyIDs.js`)

| studyID | Tasks shown | version | Code-level customisations |
|---|---|---|---|
| `main` (default) | all 7 | full | — |
| `m0`, `m12`, `yo2026` | all 7 | full | none beyond the list (`m0` added in `99b8822`; `yo2026` in `b98cbb5`) |
| `friendsStrangers` | all except Survey | full | Friends & Strangers side survey (`survey.html`, `frontSurvey.html`, `utils/friends_strangers.js`) |
| `lukilapsi` | Movement, Singing, Emotion 1, Rhythm, MBEMA | **short** | Singing: only 2 voice ranges; single tones, sequences, memory and novel song only (no repetition or sing-along blocks, no ratings). MBEMA: 10 items per part (fixed subsets) with adjusted texts. Movement and Rhythm: short timelines |
| `m8` | Singing, Emotion 1, Rhythm, MBEMA, Movement | full | No consent pages. Singing: voice fixed to Female/Mid, no tone or sequence blocks, no memory singing (only familiar sing-along and novel song). Emotion 1: N = 10. Rhythm: tapping only, trials 0–1, no ratings. MBEMA: parts 1–2 only, 6 items each (p1: 4, 7, 8, 9, 13, 14; p2: 5, 6, 9, 14, 18, 20), with text edits. Movement: 3 blocks, no ratings, height/weight at the end. Commits `3babce7`/`706bf6d` ("paula changes", 2026-02-10) and `b98cbb5` |
| `tempo` | Survey, Rhythm, Movement | full | `deniz.html` hard-codes `studyID="tempo"` for the tempo-preference study (`songs/deniz_groove/`, 60 files). Tempo PDFs are in `MMBB/utils/` |
| `funchinese` | Movement, Survey, Rhythm, MBEMA | full | none in code |
| `mahku` | Singing, Emotion (old), Rhythm, MBEMA | full | none in the battery code. `first_stage.py` fixes a tablet ID collision |
| `emotion`, `emotionOld`, `emotionAdaptive` | Emotion variants (+ others) | full | — |
| `accelClass`, `movementWhole`, `alicia`, `testPhase`, `edsync` | subsets | full | `alicia`: Rhythm = tapping trials 0–1 only |

- "paula" appears only in commit messages. The code in those commits implements `m8`, so the link between paula and `m8` is inferred (**unverified**).

---

## 5. Stimulus preparation: beat annotation (`processing/beat_annotation/`)

- **Scope:** 60 tempo-manipulated stimuli, namely 10 source items (movement and tapping keys 1–9 and 11) × 6 segment orders. The single agogo file, key 10, is not annotated.
- **Inputs:**
  - `beat_times/<stimulus>.txt`: beat onsets as CSV with columns `TIME,LABEL` (seconds, bar.beat).
  - `tempoChanges/<stimulus>.txt`: exactly 2 rows marking the two tempo-change boundaries.
  - `sonic_projects/*.sv`: the Sonic Visualiser project files the annotations came from.
- **`verification.py`:**
  - checks that the two folders have the same file counts and names
  - removes duplicate beat times (it rewrites the file)
  - requires more than 2 beats and exactly 2 tempo-change rows
  - flags inter-beat intervals under 0.2 s (over 300 BPM)
- **`calculateTempos.py`:** splits beats into 3 segments at the boundaries and writes the median-IOI BPM per segment to `bpms/<stimulus>.txt` (columns `segment,TIME`). Example: Seeb `1__1_25__0_75188` gives 100.0 / 79.8 / 133.1 BPM.
- **BAT click tracks:** generated separately by `MMBB/songs/beatProductionAudio/beatModified/modifier*.py`. Each script sets the excerpt's frame count and sample rate, then renders 8 eighth-beat-shifted metronome tracks. Helper scripts `wavToMp3.sh` and `downSampleMp3.sh` are alongside.

---

## 6. Deployment

- **JATOS servers:**
  - Batteries: `mmbb.ltdk.helsinki.fi` (University of Helsinki). Each battery has its own publix link in `MMBB/utils/studyLinks.js`, whose last `var studyLinks` block is the server configuration. A local block for `127.0.0.1:9000` comes earlier in the file and is overridden.
  - Asset upload API: `mmbb.cc.jyu.fi/jatos/api/v1/...` (University of Jyväskylä). **Unverified:** whether JYU is now the production host or a mirror.
  - `fetchJATOS.py` defaults to the Helsinki results API (`JATOS_BASE_URL` env override).
- **`upload_jatos.js`** (repo root, needs `form-data` and `node-fetch`):
  - POSTs one file as `studyAssetsFile` to `…/studies/<id>/assets/<remotePath>` on `mmbb.cc.jyu.fi`.
  - The token comes from `$JATOS_JYU_TOKEN` or a gitignored `.env` next to the script.
  - It is currently hard-wired to push `MMBB/utils/studyIDs.js` to study `38` at `/utils/studyIDs.js`. To use it, edit `studyID`, `localFilePath` and `remoteFilePath`, then run `node upload_jatos.js`.
- **Older bulk uploader:** `MMBB/src/batteries/readFTest.js` (with `a.js` and `t.js`). It pushes batteries, plugins, custom functions, styles, utils and emotion data to Helsinki JATOS study `28` assets. The token comes from `$JATOS_TOKEN`.
- **Shared asset tree (unverified):** all battery HTML files reference the same relative asset tree (`./utils/`, `./songs/`, `./jspsych/`), which suggests one shared asset directory across the JATOS studies.
- **Missing consent PDF path:** the consent iframes point to `../src/utils/*.pdf`, but no `MMBB/src/utils/` directory exists in the repo. The PDFs are in `MMBB/utils/`, so the server layout presumably differs (**unverified**).
- **Login portal (`mmbbLogin/`):**
  - `npm start` runs `bin/www`.
  - Environment variables: `CLIENT_ID`, `BASE_URL` (FusionAuth) and others from `.env` (not reproduced here).
  - Routes: `/`, `/postreg`, `/oauth-redirect`, `/logout`.
  - Static files: `public/initial.html`, `public/chooseBattery.html`/`.js`, `public/utils/{studyIDs,studyLinks,translations,langFetch,manageCookies}.js`.
  - FusionAuth runs at `mmbb.ltdk.helsinki.fi:9111`.
  - **Adding a study ID:** update `studyIDs.js` in both `MMBB/utils/` (then upload to JATOS) and `mmbbLogin/public/utils/`.
- **Data export:**
  - `processing/processing_pipeline/fetchJATOS.py` POSTs to `/jatos/api/v1/results?studyUuid=<uuid>` for the studies `shared`, `emotion_old`, `emotion_adaptive`, `mbema`, `movement` and `rhythm`. Rhythm is opt-in via `FETCH_STUDIES`.
  - Each export is a zip with `metadata.json` and `study_result_*/comp_result_*/data.txt`, extracted to `~/Documents/data/raw/<study>/`.
  - `first_stage.py`:
    - parses the concatenated JSON chunks in `data.txt` (one chunk per `appendResultData`)
    - joins them with `metadata.json` `urlQueryParameters` (`user`, `studyID`, `uniqueID`, …) on `study_result`
    - reconciles `userID` from the trial data or the `user` URL parameter
    - replaces `userID` with a numeric `uniqueID` when present (Lukilapsi)
    - applies `id_remap` and `exclusions`
    - writes `data/processed/stage1/<battery>.csv`
