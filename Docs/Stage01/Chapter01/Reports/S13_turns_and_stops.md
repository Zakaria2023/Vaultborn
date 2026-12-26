# Chapter 01, section 13 of the brief: turns and stops answer faster

Date: 2026-12-26. Brief: `Docs/Source/Brief_Stage01_Chapter01.txt`, section 13 ("Critical movement responsiveness
correction").

## 1. The result

The brief's three targets, measured in the game at fixed steps of 1/60 s and 1/30 s (map `L_LookRoom`, test pilot
mode 16):

| | Before (commit `bd88809`) | Now, 60 steps/s | Now, 30 steps/s | The brief's target |
|---|---|---|---|---|
| Sprint, quarter turn: how far he still runs the old way | 382 to 416 cm | 189 / 191 cm (left / right) | 195 / 184 cm | 150 to 220 cm |
| Sprint, turn back: done after | 1.08 to 1.13 s | 0.67 s | 0.73 s | 0.6 to 0.8 s |
| Sprint braking: distance | 144 to 158 cm | 100 cm | 101 cm | 80 to 120 cm |

The other turns and stops (no target in the brief; the test's own limits are scaled from the brief's by speed):

| | Before, 60 / 30 | Now, 60 / 30 | Limit |
|---|---|---|---|
| Jog, quarter turn left | 265 / 115 cm | 109 / 113 cm | 155 cm |
| Jog, quarter turn right | 179 / 183 cm | 132 / 127 cm | 155 cm |
| Jog, turn back | 0.75 / 0.80 s, 119 / 146 cm | 0.60 / 0.67 s, 119 / 130 cm | 0.8 s, 135 cm |
| Jog braking | 54 / 65 cm | 54 / 65 cm (unchanged: it was already short) | 85 cm |
| Sprint, stick 135° left (new case) | not tested | 0.75 / 0.80 s, 190 / 186 cm | 1.0 s, 220 cm |
| Jog, stick 135° right (new case) | not tested | 0.60 / 0.63 s, 119 / 128 cm | 0.8 s, 155 cm |

What the brief says must not get worse:

| | Limit | Now (worst of all 20 cases, both step rates) |
|---|---|---|
| A planted foot drifts | under 5 cm | 4.3 cm (sprint quarter turn right at 60 steps/s; every other case 0.7 cm or less) |
| Steady sliding per foot | under 3 % | 0.1 % |
| Foot holds let go under strain | none | none (0 of 160 holds at 60 steps/s, 0 of 161 at 30) |
| Hips against the capsule | under 450 cm/s | 430 cm/s (sprint, stick 135° left, at 60 steps/s; see section 4) |

**Test result:** `QUALITY PASSED: every case within its limits`, 20 of 20, at 60 and at 30 steps a second, and once
more in a drawn pass at 30 steps a second.

**Regression tests** (run without drawing): modes 15 (transitions), 14 (gaits), 1 (parkour course), 2 (wall run),
5 (sprint), 11 (the stage's route) and 12 (the stage's wall run) all **PASSED**, with the same figures as before
the change (route 22.4 s, vault 98 cm, jump 509 cm, wall run pose unchanged).

## 2. What is tested, what is seen, what is not

- **Tested (measured):** everything in the tables above.
- **Seen:** the drawn strips of cases 10, 11, 12, 14 and 19 (8 pictures each, 0.1 to 0.2 s apart, low-memory
  picture mode). In each he plants a foot, leans, turns and runs out; where the turn is tighter the steps are
  shorter and quicker; no stretched or broken leg. The sheets are in `../After/S13_Responsiveness/`; the same
  cases before the change are in `Docs/VisualOverhaul/After/M4_Locomotion/`.
- **Not seen:** the moves at full speed. Still pictures cannot show whether a turn *feels* right. That needs you
  at the keyboard. If a turn feels too abrupt or too wide, the two values to change are `TurnRunOnSeconds` and
  `StopRunOnSeconds` in `Source/Vaultborn/Animation/VBLocomotionClipsComponent.h` (larger = he runs on further).
- **Not seen:** cases 07, 08, 09, 13 and 20 picture by picture (their sheets are saved).

## 3. What was built

The recordings themselves are unchanged. A recorded man who turns a quarter at a sprint runs on almost four metres
while he does it; that is how he was recorded. Five things now make the game's hero answer sooner:

1. **The run-on is shortened.** While a turn or stop plays, the body's capsule takes only a share of the
   recording's steps along the old direction (never of the steps in the new direction). The share is worked out
   when the move begins, by playing the recording's path through in advance, so that he runs on for his speed
   times 0.218 s in a turn and 0.118 s in a stop (185 and 100 cm from a sprint). It never goes below 40 %.
2. **The stride is shortened with it.** A foot in the air comes down nearer by the same share. A foot that stands
   gets back exactly what the capsule's step lost, frame by frame, so it stays where it is. The hips' forward
   lunge is played at the share too. (A first version scaled a standing foot's reach as well: the foot slipped
   25 cm in a sprint stop. That is why standing feet are handled separately.)
3. **The plant and the pivot play faster.** Where the recording brakes and turns nearly on the spot, it plays at
   1.7 times its speed: there the body hardly travels, so this costs only waiting time.
4. **The turn ends earlier.** The game takes over again when the recording has turned to within 12° and is back at
   60 % of its speed (before: within 3° and at 80 %).
5. **The stick steers during the turn.** The rest of the recording's turn is stretched or cut so that it ends where
   the stick points *now*, and once it has turned he is steered directly. A changed mind is followed at once.

Three faults found on the way and corrected:

- **A stick angle no recording was made for dragged the standing foot** (135° at a sprint: 7 to 10 cm, the hold
  gave way). This was in the game before today; no test covered it. The stretched or cut part of the turn is now
  turned about the foot he stands on, the way a person turns over a planted foot. Two new test cases (135°) cover it.
- **A standing foot was let go one frame early when a turn's recording faded in** (8.7 cm at 30 steps/s). The rule
  "the heel is up, so the foot is leaving" now does not fire while the recording itself keeps that foot still.
- **After an early exit the feet did not line up with the running loop** (6.9 cm at 30 steps/s). The loop was
  fitted for the speed of that instant (a jog's) instead of the sprint he is back in 0.15 s later.

One thing tried and taken out again: limiting the play rate by how fast the recorded hips move. It changed no
figure, because the hips' jolt came from the fade into the recording, not from the recording. The fade into a
turn is now 0.18 s instead of 0.12 s.

## 4. Honest limits

- **Hips at 430 of 450 cm/s** in the sprint turn with the stick 135° off (60 steps/s; 402 at 30). It is inside the
  limit, but close. The cause is the fade from the running pose into a recording that is already crouching.
- **The pictures are stills in a low-memory picture mode.** They are enough to judge how the body moves, not how
  it looks.
- **Turns of less than 70° use no recording** (as before): he is simply steered. Not changed, not measured here.
- **Slopes, stairs and broken ground** (section 12 of the brief) are not part of this step. They come with the
  route of milestone 2, which is the first place in the game that has any.

## 5. The test now judges travel

Before, mode 16 printed how far he ran on and passed the case whatever the figure. Now each turn and stop has a
limit on it, and for the brief's three targets both ends count: a sprint quarter turn must land between 150 and
220 cm, a sprint stop between 80 and 120 cm, a sprint turn back between 0.6 and 0.8 s. Outside → the run ends with
`QUALITY FAILED` (exit code 4).

## 6. Commands

```
powershell -ExecutionPolicy Bypass -File Tools\Run\run_auto_safe.ps1 -Mode 16 -Marker "locomotion cases done" -Map /Game/Vaultborn/Maps/L_LookRoom -NoPictures -FixedFps 60 -MaxSeconds 500 -Cores 6
   -FixedFps 30                                   the same at 30 steps a second
   -Exec "vb.Locomotion.Warp 0"                   the shortening, the faster pivot and the steering switched off
   -Exec "vb.Debug.CaseTrace 1"                   every frame of both feet and of the hips into the log
   -Exec "vb.Debug.CaseFirst 10"                  begin with case 10 (pictures in several short runs when memory is short)
   replace -NoPictures by  -Lean -Leanest -ResX 960 -ResY 540 -FixedFps 30 -Pictures "VBAuto_Case*" -MinPictures 150   for the pictures
python Tools/Run/make_strip_sheet.py Saved/Screenshots/WindowsEditor Case11 <sheet.jpg> 8 0.30 0.12 0.70 0.98
```

`-Leanest` is new: on top of `-Lean` it runs without sound, with half the texture pool and the body's meshes one
level of detail down. The drawn pass used 3.8 GB at its peak.

## 7. Files

`Source/Vaultborn/Animation/VBLocomotionClipsComponent.h/.cpp` (the shortening, pivot rate, steering, turning about
the standing foot, loop fitting), `Source/Vaultborn/Animation/VBAnimInstance.h/.cpp` (the stride's shortening in
the feet and hips, the foot hold's release rule), `Source/Vaultborn/Character/VBCharacter.cpp` (the test's limits,
two new cases, the trace), `Tools/Run/run_auto_safe.ps1` (`-Leanest`).
