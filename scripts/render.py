"""Render a JSON timeline or sample arbitrary frames for direction review."""

import argparse
import itertools
import json
import math
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from motion import curve, ease, path, solve
from PIL import Image, ImageDraw, ImageFont
from stage import Stage


def validate(cfg):
    def keys(k, n):
        if (
            not k
            or any(len(v) != n or not np.all(np.isfinite(v)) for v in k)
            or any(a[0] >= b[0] for a, b in itertools.pairwise(k))
        ):
            raise ValueError(f"invalid keys {k}")

    keys(cfg["camera"], 9)
    if not cfg["scenes"]:
        raise ValueError("empty timeline")
    for key in cfg["camera"]:
        if not 1 < key[7] < 160 or key[8] < 0:
            raise ValueError("camera FOV or blur out of range")
    prev = 0
    for scene in cfg["scenes"]:
        dur = scene["end"] - prev
        if dur <= cfg["turn"] or cfg["turn"] <= 0:
            raise ValueError("invalid spread or turn duration")
        prev = scene["end"]
        ids = set()
        for obj in scene["objects"]:
            if obj["id"] in ids or obj["h"] <= 0:
                raise ValueError(obj["id"])
            if not obj.get("art") or obj.get("rise", 1) <= 0:
                raise ValueError("art and positive rise required")
            if "cycle" in obj and (
                "route" not in obj or not obj["cycle"] or obj.get("stride", 0) <= 0
            ):
                raise ValueError("cycle needs route, frames and positive stride")
            for field in ["poses", "mirrors"]:
                seq = obj.get(field, [])
                if any(not 0 <= item[0] <= dur for item in seq) or any(
                    a[0] >= b[0] for a, b in itertools.pairwise(seq)
                ):
                    raise ValueError(f"invalid {field} times")
            for seq in obj.get("keys", {}).values():
                keys(seq, 2)
            if "catch" in obj:
                a, b, owner, _, _ = obj["catch"]
                if owner not in ids or not 0 <= a < b <= dur:
                    raise ValueError("invalid contact")
            if "route" in obj:
                a, b, u, v = obj["walk"]
                if obj["route"] not in scene["paths"] or not (
                    0 <= a < b <= dur and 0 <= min(u, v) <= max(u, v) <= 1
                ):
                    raise ValueError("invalid walk")
            ids.add(obj["id"])
    prev = 0
    for a, b, _ in cfg.get("captions", []):
        if not prev <= a < b <= cfg["scenes"][-1]["end"]:
            raise ValueError("caption timing")
        prev = b


class Film:
    def __init__(self, manifest, width, subtitles=True):
        self.cfg = c = json.loads(manifest.read_text(encoding="utf-8-sig"))
        validate(c)
        self.root = manifest.parent
        self.scenes = c["scenes"]
        self.duration = self.scenes[-1]["end"]
        self.paths = [
            {n: path(v) for n, v in s.get("paths", {}).items()} for s in self.scenes
        ]
        self.stage = Stage(self.root / "art", width, width * 9 // 16)
        self.captions = c.get("captions", []) if subtitles else []
        if self.captions:
            fonts = [
                self.root / c.get("font", "font.ttf"),
                "C:/Windows/Fonts/msyhbd.ttc",
                "/System/Library/Fonts/PingFang.ttc",
                "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            ]
            font = next((f for f in fonts if Path(f).is_file()), None)
            if not font:
                raise ValueError("Set font in story or use --no-captions")
            self.font = ImageFont.truetype(str(font), round(width * 0.024))
        for s in self.scenes:
            self.stage.art(s["floor"])
            if s["floor"] not in self.stage.opaque:
                raise ValueError("use an opaque ground")
            for o in s["objects"]:
                for n in (
                    [o.get("art")]
                    + [p[0] for p in o.get("cycle", [])]
                    + [p[1] for p in o.get("poses", [])]
                ):
                    if n:
                        self.stage.art(n)
                        if n in self.stage.opaque:
                            raise ValueError(f"expected cutout with alpha: {n}")

    def frame(self, t):
        st = self.stage
        i = next(
            (j for j, s in enumerate(self.scenes) if t < s["end"]), len(self.scenes) - 1
        )
        s = self.scenes[i]
        a = self.scenes[i - 1]["end"] if i else 0.0
        local = t - a
        half = self.cfg["turn"] / 2
        left = right = s["floor"]
        turn = None
        if i and local < half:
            left = self.scenes[i - 1]["floor"]
            turn = ease(0.5 + local / (half * 2))
        if i + 1 < len(self.scenes) and s["end"] - t <= half:
            right = self.scenes[i + 1]["floor"]
            turn = ease(0.5 + (t - s["end"]) / (half * 2))
        st.water = s.get("water", False) and turn is None
        st.book(left, right, turn)
        if turn is None:
            states = solve(s["objects"], local, self.paths[i])
            for o in s["objects"]:
                name, d = states[o["id"]]
                delay = o.get("delay", 0.0)
                f = ease((local - (half if i else 0) - delay) / o.get("rise", 0.59))
                if i + 1 < len(self.scenes):
                    f *= ease((s["end"] - half - t - delay * 0.4) / 0.43)
                d["fold"] = f
                if f < 0.28:
                    d["h"] *= ease(f / 0.28)
                    if "width" in d:
                        d["width"] *= ease(f / 0.28)
                st.card(name, **d)
        cam = curve(self.cfg["camera"], t)
        eye, target = cam[:3], cam[3:6]
        if not 1 < cam[6] < 160:
            raise ValueError(f"invalid interpolated FOV at {t}")
        im = st.render(
            eye, target, cam[6], np.linalg.norm(eye - target), max(0.0, cam[7]), t
        )
        self.overlay(im, t)
        return im

    def overlay(self, im, t):
        w, h = im.size
        layer = ImageDraw.Draw(im, "RGBA")
        for event in self.cfg.get("puffs", []):
            start, length, x, y = event
            u = (t - start) / length
            if not 0 <= u < 1:
                continue
            rng = np.random.default_rng(22)
            for angle, speed, r in rng.uniform(0, 1, (130, 3)):
                dx = math.cos(angle * 6.28) * speed
                dy = math.sin(angle * 6.28) * speed
                px = w * (x + 0.16 * dx * (1 - (1 - u) ** 3) - 0.11 * u)
                py = h * (y + 0.23 * dy * (1 - (1 - u) ** 3) - 0.16 * u + 0.22 * u * u)
                size = w * (0.001 + 0.008 * r) * (1 - 0.75 * u)
                layer.ellipse(
                    (px - size, py - size, px + size, py + size),
                    fill=(255, 252, 229, int((1 - u) ** 1.3 * 190)),
                )
        for a, b, line in self.captions:
            if a <= t < b:
                l, top, r, bot = self.font.getbbox(line)
                x = (w - l - r) / 2
                y = 0.91 * h - (bot + top) / 2
                layer.text(
                    (x, y),
                    line,
                    font=self.font,
                    fill="#fff9de",
                    stroke_width=max(1, round(w / 600)),
                    stroke_fill="#482f24",
                )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("story", type=Path)
    cli.add_argument("--width", type=int, default=1920)
    cli.add_argument("--fps", type=int, default=24)
    cli.add_argument("--frames")
    cli.add_argument(
        "--ss", type=int, choices=[1, 2], default=1, help="spatial supersampling"
    )
    cli.add_argument("--no-captions", action="store_true")
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--audio", type=Path)
    opt = cli.parse_args()
    if opt.width % 32 or opt.width < 320 or opt.fps <= 0:
        cli.error("width must be a positive multiple of 32 >=320, fps >0")
    film = Film(opt.story, opt.width * opt.ss, not opt.no_captions)
    if opt.frames:
        opt.out.mkdir(parents=True, exist_ok=True)
        for t in map(float, opt.frames.split(",")):
            frame = film.frame(t)
            if opt.ss == 2:
                frame = frame.resize(
                    (opt.width, opt.width * 9 // 16), Image.Resampling.LANCZOS
                )
            frame.save(opt.out / f"{t:06.3f}.jpg", quality=96)
        return
    w, h = film.stage.wh
    opt.out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-r",
        str(opt.fps),
        "-i",
        "-",
    ]
    if opt.audio:
        cmd += ["-i", str(opt.audio), "-af", "apad", "-c:a", "aac", "-b:a", "192k"]
    if opt.ss == 2:
        cmd += ["-vf", f"scale={w // 2}:{h // 2}:flags=lanczos"]
    cmd += [
        "-t",
        str(film.duration),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "15",
        "-movflags",
        "+faststart",
        str(opt.out),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i in range(round(film.duration * opt.fps)):
            proc.stdin.write(film.frame(i / opt.fps).tobytes())
            if not i % opt.fps:
                print(i // opt.fps, flush=True)
    if proc.returncode:
        raise RuntimeError("FFmpeg failed")


if __name__ == "__main__":
    main()
