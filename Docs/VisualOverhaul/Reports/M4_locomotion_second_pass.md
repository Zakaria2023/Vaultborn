# Locomotion, second pass: recordings connected, feet held, every change measured by itself

Date: 2026-12-25 and 26. Brief: `Docs/Source/Brief_Locomotion_Second_Pass.txt`.
Earlier step: `M4_transitions.md` (the first eight recordings).

## Result in one table

Test: `vb.Debug.AutoRun 16` in `L_LookRoom`, 18 cases, each from the same standing start.
The limits are the brief's: a planted foot drifts under 5 cm, steady sliding under 3 % per foot.
Figures are "left foot / right foot": the worst single planted contact in the case (cm), or sliding in per cent for the steady gaits.

At 60 steps a second:

| Case | Before (recordings off, foot lock off) | Recordings only | Foot lock only | Both (now) |
|---|---|---|---|---|
| 01 straight jog start | 14.0 / 3.3 | 5.4 / 7.4 | 9.7 / 0.0 | **0.0 / 0.0** |
| 02 straight sprint start | 14.0 / 3.3 | 2.5 / 5.6 | 9.4 / 0.2 | **0.0 / 0.0** |
| 03 jog start, 90° left | 31.2 / 29.8 | 4.3 / 4.8 | 40.9 / 0.1 | **0.2 / 0.0** |
| 04 jog start, 90° right | 45.5 / 34.1 | 2.4 / 5.0 | 58.9 / 31.3 | **0.0 / 0.0** |
| 05 jog start, 180° | 53.4 / 18.3 | 2.5 / 5.6 | 70.3 / 0.3 | **0.0 / 0.0** |
| 06 sprint start, 180° | 53.4 / 18.3 | 5.7 / 2.9 | 70.9 / 0.3 | **0.0 / 0.0** |
| 07 jog, turn back | 4.5 / 29.9 | 1.1 / 1.2 | 6.8 / 19.8 | **0.2 / 0.0** |
| 08 jog, turn 90° left | 4.5 / 0.8 | 2.7 / 1.5 | 3.0 / 0.0 | **0.0 / 0.0** |
| 09 jog, turn 90° right | 4.6 / 29.8 | 0.2 / 0.0 | 3.1 / 29.8 | **0.0 / 0.0** |
| 10 sprint, turn back | 38.5 / 31.3 | 3.7 / 3.6 | 38.5 / 31.3 | **0.0 / 0.0** |
| 11 sprint, turn 90° left | 1.5 / 2.9 | 1.9 / 3.7 | 0.0 / 0.0 | **0.0 / 0.0** |
| 12 sprint, turn 90° right | 1.5 / 2.6 | 0.5 / 39.1 | 0.0 / 0.0 | **0.0 / 0.0** |
| 13 jog braking | 2.9 / 12.4 | 9.8 / 5.7 | 0.0 / 14.0 | **0.0 / 0.0** |
| 14 sprint braking | 14.6 / 3.7 | 6.1 / 11.0 | 17.2 / 0.0 | **0.0 / 0.0** |
| 15 Shift pressed and let go three times | 8.7 / 2.9 | 7.7 / 6.0 | 0.4 / 0.0 | **0.0 / 0.0** |
| 16 steady walk | 1.7 % / 2.2 % | 1.7 % / 2.2 % | 0.0 % / 0.0 % | **0.0 % / 0.0 %** |
| 17 steady jog | 3.8 % / 1.6 % | 2.9 % / 1.7 % | 1.3 % / 0.0 % | **0.1 % / 0.0 %** |
| 18 steady sprint | 1.7 % / 3.4 % | 1.2 % / 3.1 % | 0.0 % / 0.0 % | **0.0 % / 0.0 %** |
| Cases within their limits | 4 of 18 | 9 of 18 | 7 of 18 | **18 of 18** |

At 30 steps a second: before 10 of 18, now 18 of 18 (every drift 0.0 cm, steady jog 0.1 % / 0.0 %).

Neither ingredient does it alone. The foot lock cannot hide a body that flips round in one frame (70 cm),
and recordings alone leave the standing foot creeping at every hand-over (5 to 11 cm, once 39 cm).

Logs of these runs are not in the repository (they are in the session's scratch folder); the commands at the end
of this file reproduce them.

## What it costs: the change takes longer

The recordings turn and brake like a man, not like a capsule. Seconds until the change was done
(up to speed in the new direction, or standing still), and how far he still went the old way:

| Case | Before | Now (60 steps a second) |
|---|---|---|
| Straight jog start | 0.25 s | 0.42 s |
| Straight sprint start | 0.48 s | 0.47 s |
| Jog start with a turn (90° or 180°) | 0.25 s | 0.42 s |
| Sprint start, 180° | 0.48 s | 0.48 s |
| Jog, turn back | 0.30 s, 21 cm | 0.75 s, 119 cm |
| Jog, turn 90° | 0.12 s, 57 cm | 0.45 to 0.60 s, 179 to 265 cm |
| Sprint, turn back | 0.40 s, 32 cm | 1.08 s, 166 cm |
| Sprint, turn 90° | 0.15 s, 83 cm | 0.70 s, 382 to 384 cm |
| Jog braking | 0.12 s, 27 cm | 0.22 s, 54 cm |
| Sprint braking | 0.13 s, 43 cm | 0.35 s, 144 cm |

The answer begins in the same frame as before (the recording starts in the frame the stick moves; nothing waits).
What is longer is how long the body needs to finish. The test's own limits for this (0.8 to 1.6 s, per case) are
my reading of "responsive controls", not a figure from the brief. **This is the one thing that can only be judged
by playing**: if a turn at a sprint feels too wide, the knobs are `TurnMaxRate`, `TurnExitSpeedShare` and
`TurnMinAngle` in `VBLocomotionClipsComponent.h`; for stops `RunStopDistance`, `SprintStopDistance`,
`StopEntrySpeedShare`.

## Pictures

Drawn passes at 30 steps a second (lean picture, 960 x 540), 8 pictures per case, 0.1 to 0.2 s apart.
`Docs/VisualOverhaul/Before/M4_Locomotion/CaseNN_*.jpg` and `.../After/M4_Locomotion/CaseNN_*.jpg`, 18 each.

Looked at (cases 03, 08, 10, 14, before against after):

- Before: in the second picture he already faces the new way or stands upright. Every turn and stop is a flip.
- Jog start, 90° left: push-off with a lean, the body turning through four pictures, then running.
- Jog, turn 90° left: a planted step, a lean into the bend, running out of it.
- Sprint, turn back: a braking step leaning back, a low turn, driving out the other way.
- Sprint braking: a braking lunge, a deep low stance, settling. The stance is deep; it is the recording's own.
- No stretched or broken leg in any of them.

Not looked at picture by picture: the other 14 cases (their sheets are saved).

## What was built

### 1. The 32 new recordings are connected

`UVBLocomotionClipsComponent` (rewritten). The principle: **while a start, turn, stop or roll plays, the recording
moves him** (the capsule follows the recording's own path and turn), so body and feet cannot disagree.

Which recording plays is chosen from:

- **Speed**: jog or sprint family (sprint from 725 cm/s).
- **Requested direction**: against the way he faces (starts) or the way he runs (turns). Under 50° off, a straight
  start; from 50°, a start that turns first, the recording nearest to the angle, played to the angle asked for.
  At a run: from 70° off a 90° turn, from 125° a 180° turn; left or right by the stick, either side straight back.
- **Planted foot**: among the left-foot and right-foot recordings, and the moment to enter one, the pair whose feet
  stand most like his at that instant.
- **Velocity**: a stop is entered where the recording still travels at his speed, and begins at the rate that
  gives him exactly the speed he has (it eases to the recording's own within 0.25 s).

All 32 are wired. Counted from the logs of the final runs (modes 16, 15 and 1), these played:

- Starts: `Run_Start_F_Lfoot`, `Run_Start_F_Rfoot`, `Sprint_Start_F_Rfoot`.
- Starts that turn first: all four jog ones (left and right, 90° and 180°), and the sprint ones to the right (90°, 180°).
- Running turns, 9 of 16: jog `L_090_Lfoot`, `L_090_Rfoot`, `R_090_Lfoot`, `R_090_Rfoot`, `R_180_Lfoot`, `R_180_Rfoot`;
  sprint `L_090_Rfoot`, `R_090_Rfoot`, `R_180_Rfoot`.
- Stops: `Run_Stop_F_Lfoot`, `Run_Stop_F_Rfoot`, `Sprint_Stop_F_Rfoot`.
- Jumps and landings: the running jump off the left and off the right foot, the standing jump, the light and the
  heavy landings (running and standing), the landing roll, the fall loop.

**Not seen playing in these runs** (wired, same code path, but no test case led to them yet): the sprint starts that
turn to the left (90°, 180°), 7 of the 16 running turns (jog `L_180` both feet; sprint `L_090_Lfoot`,
`R_090_Lfoot`, `L_180` both feet, `R_180_Lfoot`), `Sprint_Start_F_Lfoot` and `Sprint_Stop_F_Lfoot`.
The test cases always begin from the same stand, so the same foot is down at the change every time.
Cases that reach these are the next step.

### 2. Foot locking and leg IK

In `FVBAnimInstanceProxy::LayFeet` (`VBAnimInstance.cpp`), after the clips, in the same frame (no input delay).

- **A foot that stands is held where it stands**, in the world, at the ball of the foot. Its height and the roll from
  heel to toe stay the clip's.
- **The leg reaches by bending the knee** (two-bone IK). The knee keeps the side it points to in the clip. The leg
  is never stretched: measured, at most 100 % of its length in every case.
- **The hips give** toward a held foot the leg cannot reach (at most 8 cm; measured 0.2 to 5.2 cm).
- **A foot is never pulled further than 18 cm.** Beyond that the hold is let go and counted. In the final runs:
  no hold let go under strain in any case; furthest pull 2.9 to 16.5 cm.
- **Let go** in the air (take-off), in every parkour state, in a dodge and in the landing roll: the weight fades
  to nought within 0.1 s. Also let go where a recording itself steps the foot.
- **Slopes and uneven ground**: written (each foot is raised or lowered to the ground under it, the sole follows the
  slope, the hips come down to the lower foot). **Not tested yet**: the test room is flat, where this does nothing.
- Console: `vb.Locomotion.FootLock 0` switches it off.

### 3. The hand-over from a recording to the running loop

Three faults found in frame-by-frame traces of the feet, each fixed:

- The loop under a recording stood still and began anew from standing when the recording faded: the fade mixed
  the recording with "a stand growing into a run". Now the loops keep running underneath.
- A cross-fade shows two bodies at once. A start recording still in its quick first steps and a loop in full
  stride fall out of step within the fade, and a foot touched down and left again at once. Now the recording ends
  in one frame and what its pose had over the loop's fades out on top (an inertial hand-over): one body, one stride.
- The loop is put to the moment of its stride where its feet are where his feet are shown and move as they move.

### 4. The test

Mode 16, 18 cases (table above), each from the same stand, with its own limits.

- **Run success and quality are separate.** The runner prints `RESULT: QUALITY FAILED` and exits with code 4 when
  the test ran to its end and a limit was exceeded. Seen: before, exit 4 with the list of cases; now, exit 0.
- Runs at 30 and 60 steps a second (`-FixedFps`).
- `vb.Debug.CaseTrace 1` writes every frame of both feet to the log (where the clip has the foot, where it is
  shown, held or free). All the faults above were found with it.

**One change to how a planted foot is recognised, stated plainly.** Planted was: the ball of the foot at its
standing height and hardly moving up or down. That counted a quick low step of the recorded man (500 cm/s within
2 cm of the floor, in a start that turns) as a planted foot sliding 36 cm. Now, while a recording moves him, a foot
that the recording itself moves faster than 150 cm/s over its own ground is not planted. That speed is the
recording's alone, not how the game shows it: a foot the recording keeps still and the game lets slide is counted
exactly as before. Loops have no ground of their own, so there height alone decides, as before.
Also: a planted phase of two readings now counts (it needed three; at 30 steps a second the steady sprint
counted no stride at all).

## Regression checks run after these changes

| Check | Result |
|---|---|
| Transition test, mode 15, telemetry, 60 steps a second | PASSED. Clips started: stop 6, start 6, turn 3, jump 4, landing 3, landing roll 1 |
| Parkour course, mode 1, drawn (lean) | PASSED. Vault, mantle, hang and climb-up pictures written and looked at: poses as before |
| Compilation | Succeeded |

Not run yet after these changes: wall run (modes 2 and 12), sprint test (mode 5), the life test (mode 13).

## Memory, measured

| Pass | Game peak | Lowest free commit |
|---|---|---|
| Telemetry (nothing drawn), `L_LookRoom` | 1.9 GB | 4.4 to 5.8 GB |
| Drawn, lean, 960 x 540, `L_LookRoom` | 3.9 GB | 2.6 GB |
| Drawn, lean, 960 x 540, parkour gym | 4.7 GB | 1.7 GB (the guard stops at 1.5) |

## Commands

```
powershell -ExecutionPolicy Bypass -File Tools\Run\run_auto_safe.ps1 -Mode 16 -Marker "locomotion cases done" -Map /Game/Vaultborn/Maps/L_LookRoom -NoPictures -FixedFps 60 -MaxSeconds 400 -Cores 6
   add  -Exec "vb.Locomotion.Clips 0,vb.Locomotion.FootLock 0"   for "before"
   add  -Exec "vb.Debug.CaseTrace 1"                             for the frame-by-frame trace
   replace -NoPictures by  -Lean -ResX 960 -ResY 540 -FixedFps 30 -Pictures "VBAuto_Case*" -MinPictures 120   for the pictures
python Tools/Run/make_strip_sheet.py <folder> Case03 <sheet.jpg> 8 0.30 0.12 0.70 0.98
```
