# Locomotion transitions: what was measured

Brief: `Docs/Source/Brief_Locomotion_Completion.txt` (continue from commit 137ecaa).
Test: the test pilot's mode 15 (`vb.Debug.AutoRun 15`) on the bare floor of `L_LookRoom`. It makes the hero start
into a sprint from a stand, stop, start into a jog, stop, jump from a jog, jump on the spot, fall 4.5 m while
jogging, and fall 4.5 m on the spot.

Two kinds of run, kept apart:

- **Telemetry pass** (`-NoPictures`): nothing is drawn, the test measures. Fixed steps of 1/60 s or 1/30 s.
- **Rendered pass** (`-Lean`, 960 x 540, fixed steps of 1/30 s): eight pictures of each change, 0.1 s apart.
  The lean picture is only for judging how he moves: the hair shows as flat cards, the light is plain.

The "before" columns are the same build with the new clips switched off (`vb.Locomotion.Clips 0`), which is how the
game behaved at commit 137ecaa: the legs cross-fade between standing and running while the capsule accelerates
or brakes by itself.

## Step 1: stops, sprint start, jump, landings (2026-12-25)

What was added: a component (`UVBLocomotionClipsComponent`) that plays the Game Animation Sample's start, stop,
jump, fall and landing recordings at the right moment, and for the stops and the landing roll lets the recording
carry the capsule, so that the body moves exactly as far as the recorded legs take it.

### Feet while planted, per contact (telemetry pass, fixed steps of 1/60 s)

"Went" is the path of the ball of the foot over the ground during one contact; "drifted" is how far it lifted
from where it came down. The worst contact of each foot is given. The target is 5 cm.

| Change | Before: left / right (went, drifted) | After: left / right (went, drifted) |
|---|---|---|
| Start into a sprint from a stand | 63.4, 14.1 / 6.2, 3.3 cm | 20.9, 20.4 / 22.1, 21.3 cm |
| Stop from a sprint | no contact found / 10.4, 6.8 cm | 13.4, 11.7 / 15.1, 11.1 cm |
| Start into a jog from a stand | 120.3, 47.4 / 19.2, 18.3 cm | no clip yet: 141.4, 53.4 / 19.2, 18.3 cm |
| Stop from a jog | 2.7, 2.6 / 11.8, 5.8 cm | 5.0, 4.9 / 6.2, 4.2 cm |
| Steady sprint (short stretch, 2 contacts) | 2.1, 1.3 / none | 1.2, 0.9 / 4.2, 4.0 cm |
| Steady jog (short stretch) | 3.3, 3.0 / 0.5, 0.3 cm | 3.3, 3.0 / 0.5, 0.3 cm |

Read with care: in the "before" stops the feet hardly travel because the body stops dead within a tenth of a
second and the legs fade to the standing pose. The number is small and the movement is wrong (see the pictures).
The contact figures say how well a planted foot holds, not whether the move looks like a stop.

Not at the target yet: both starts and the sprint stop. The next steps (a recording of the jog's own start,
choosing the left-foot or right-foot recording by which foot is forward, and locking a planted foot with leg IK)
are aimed at exactly these.

### What the pictures show (rendered pass, fixed steps of 1/30 s)

`Docs/VisualOverhaul/Before/M4_Locomotion/` and `After/M4_Locomotion/`, one sheet of eight pictures per change.

| Sheet | Before | After |
|---|---|---|
| `TransSprintStart` | stands, then is in the full sprint cycle upright one picture later | leans in, pushes off the back leg, body low for the first strides |
| `TransSprintStop` | full stride in picture 1, standing upright from picture 3 | plants the front leg, sinks into a low braking stance, stays low while he comes to rest |
| `TransJogStart` | turns on the spot and is in the jog cycle | unchanged (no jog-start recording in the project yet) |
| `TransJogStop` | upright in two pictures | lead foot planted, the trailing foot is brought in over four pictures |
| `TransJump` | legs keep running in the air | take-off, knee drive, tucked flight |
| `TransStandJump` | standing pose rises and falls | crouch, push, legs trail |
| `TransRoll` | lands upright from 4.5 m at a jog | shoulder roll along his way, comes up running |
| `TransHardLanding` | lands upright | lands, compresses, rises (the light landing recording: a heavy one is not in the project yet) |

### Faults found by the test and fixed in this step

- The landing roll threw the body seven metres ahead of its capsule and snapped it back. Its recording was the one
  clip whose root travel was left in the pose. All clips now play in place (`Tools/Unreal/gasp_root_in_place.py`,
  and `import_gasp_anims.py` sets it at import). Seen only in the picture strip, not in the numbers.
- At 30 frames a second no stop ever began: the game brakes a jog from 600 to 260 cm/s in the single frame before
  the component looks, and the stop asked for 350 cm/s. It now goes by the speed he had when the stick was let go.
  Found by the first run with fixed steps of 1/30 s.
- The sprint's start under a jog measured worse than no clip (feet 68 + 99 cm against 118 + 23 cm), and read as a
  launch that is then taken back. A jog now waits for its own recording.
- The first picture of a run stalls the game for one to two seconds; the stall swallowed the frame in which the
  sprint start, and later the sprint stop, should have begun. Rendered passes now run with fixed steps
  (`run_auto_safe.ps1 -FixedFps 30`): a picture strip shows consecutive steps of the game whatever the stall.

### The test runner

`Tools/Run/run_auto_safe.ps1` now ends with one line and an exit code that say the same thing:
`RESULT: PASSED` (0), `RESULT: FAILED` (1: no marker in time, the game ended or crashed, or pictures missing),
`RESULT: NOT RUN` (2), `RESULT: STOPPED (memory guard)` (3). It names the kind of pass in that line.
`-Pictures "VBAuto_Trans*" -MinPictures 60` makes a rendered pass count only if that many pictures of this run
are on disk.

Memory, measured: telemetry pass, game peak 1.8 to 1.9 GB (lowest free commit 5.9 to 6.5 GB); lean rendered pass,
game peak 3.8 GB (lowest free commit 4.4 GB). The full picture in the same room peaks at 6.0 to 6.1 GB and needs
about 8.9 GB free at the start.
