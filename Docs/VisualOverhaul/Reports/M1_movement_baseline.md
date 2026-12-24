# Milestone 1: the movement tests with the open coat (baseline)

Run on 2026-12-25 between 02:00 and 02:10, with the corrected open coat (seat, armhole seams, boots), **before** any
change to the tails' physics. Map `L_ParkourGym` (the look test: `L_LookRoom`), a 1280x720 window, the test pilot
(`vb.Debug.AutoRun`). Pictures: `../After/M1_Coat/Game/`.

All five tests reached their end marker. None was stopped by the memory guard on these runs. (An earlier wall-run
try at 02:01 was stopped by the guard: the upload to GitHub was running at the same moment.)

## Sprint (mode 5)

| Phase | His speed | Planted foot slides | Tails from rest | Tails lifted |
|---|---|---|---|---|
| standing | 0 | 0 cm/s | 6 cm | 0 cm |
| jog | 600 cm/s | 53 to 55 cm/s (9 %) | 30 cm | 18 cm |
| speeding up to the sprint | 612 to 816 cm/s | 101 to 170 cm/s (up to 21 %) | | |
| sprint | 850 cm/s | 70 to 104 cm/s (8 to 12 %) | 33 cm | 23 cm |
| slowing down | 600 cm/s | 49 to 111 cm/s | 38 cm | 31 cm |
| one second after the stop | 0 | 0 cm/s | 18 cm | 5 cm |

The brief's target for foot slide is under 3 % (milestone 4). It is three to four times that now.
Frames: about 48 a second in the gym while running (25 frames in 0.52 s, read from the log's frame counter).

## Course (mode 1)

Vault over 98 cm (twice), climb onto 91 cm, 99 cm and 198 cm, grab a ledge 127 cm above his feet, climb up from the
hang: all done with the open coat, each with its animation clip (the log names them).
The pictures are from the game's camera, far away: they show that he gets through, not whether the coat clips.

## Wall run (mode 2)

Started at speed 700. Pose: leans 30 degrees sideways, 0 back. Distance from the wall: right foot 4 cm, left foot
33 cm, hips 44 cm, head 76 cm. Only one foot is near the wall: this is the "not a full-body wall run" the brief
names (milestone 5).

## Weapon (mode 7)

The whole round: put away, drawn, change to the awakened form, back to sealed, put away. Twenty pictures.
Standing, the scabbard lies outside the coat and crosses nothing.

## Look (mode 6)

Eight views in the look room; 59 frames a second there.

## The outfit as the game reports it

`SKM_Ren_OutfitOpen` follows the body on 80 of its 462 bones; 16 loose chains of 112 bones; 4 blockers (the leg rods).

## Memory

| Test | Free before | The game's peak | Lowest free during |
|---|---|---|---|
| sprint | 9.9 GB | 7.3 GB | 2.0 GB |
| course | 9.9 GB | 7.2 GB | 2.4 GB |
| weapon | 10.4 GB | 7.3 GB | 2.5 GB |
| wall run | 10.0 GB | 7.2 GB | 1.9 GB |
| look | 9.9 GB | 6.3 GB | 3.1 GB |
