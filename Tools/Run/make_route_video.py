"""Joins a numbered series of pictures from the game into one video file (H.264 in an .mp4), with Blender.

    blender -b --factory-startup --python Tools/Run/make_route_video.py -- <folder> <prefix> <fps> <out.mp4> [width] [height] [quality]

    <prefix>    the pictures are <prefix>0001.png, <prefix>0002.png, ... (any gaps are skipped, the order is by name)
    <fps>       pictures per second of the video. A series taken every 2nd step of a game run at 60 fixed steps a
                second is played at 30: then the video runs at the game's own speed.
    [width] [height]    the video's size (default 1280 x 720; the pictures are scaled to fit)
    [quality]   HIGH, MEDIUM (default) or LOW: how hard the video is compressed

The pictures are whatever the game drew: nothing is added or retouched. Uses only what Blender brings along
(its own video encoder); nothing has to be installed."""
import os
import sys

import bpy


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    folder, prefix, fps, out = args[0], args[1], int(args[2]), os.path.abspath(args[3])
    width = int(args[4]) if len(args) > 4 else 1280
    height = int(args[5]) if len(args) > 5 else 720
    quality = args[6].upper() if len(args) > 6 else "MEDIUM"
    files = sorted(f for f in os.listdir(folder) if f.startswith(prefix) and f.lower().endswith((".png", ".jpg")))
    if not files:
        sys.exit(f"no pictures {prefix}*.png in {folder}")

    scene = bpy.context.scene
    scene.render.fps = fps
    scene.render.fps_base = 1.0
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.frame_start, scene.frame_end = 1, len(files)
    editor = scene.sequence_editor_create()
    strips = editor.strips if hasattr(editor, "strips") else editor.sequences
    strip = strips.new_image(name="series", filepath=os.path.join(folder, files[0]), channel=1, frame_start=1, fit_method="FIT")
    for f in files[1:]:
        strip.elements.append(f)
    # the pictures are already in display colours: no second tone curve on top
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    settings = scene.render.image_settings
    if hasattr(settings, "media_type"):
        settings.media_type = "VIDEO"
    settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = quality
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.ffmpeg.gopsize = fps
    scene.render.ffmpeg.audio_codec = "NONE"
    scene.render.use_file_extension = False
    scene.render.filepath = out
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.render.render(animation=True)
    size = os.path.getsize(out) / (1024.0 * 1024.0) if os.path.exists(out) else 0.0
    print(f"[video] {out}: {len(files)} pictures at {fps} a second = {len(files) / fps:.1f} s, {width} x {height}, {size:.1f} MB")


if __name__ == "__main__":
    main()
