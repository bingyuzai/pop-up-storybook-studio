"""Offline regression checks and a visual contact sheet from the example."""

import argparse
import copy
import json
from pathlib import Path

import numpy as np
from motion import curve, path, solve
from PIL import Image, ImageDraw
from render import Film, validate
from stage import gutter, leaf


def check():
    story = Path(__file__).resolve().parents[1] / "assets" / "story.json"
    cfg = json.loads(story.read_text(encoding="utf8"))
    validate(cfg)
    for case in range(4):
        bad = copy.deepcopy(cfg)
        if case == 0:
            bad["camera"][1][0] = 0
        elif case == 1:
            bad["camera"][1][7] = -1
        elif case == 2:
            bad["scenes"][-1]["objects"][-2]["stride"] = 0
        else:
            bad["scenes"][-1]["objects"][-1]["catch"][2] = "missing"
        try:
            validate(bad)
        except ValueError:
            continue
        raise AssertionError(f"invalid input passed: {case}")
    for turn in np.linspace(0, 1, 31):
        pos = leaf(1, turn)[:, :, :3]
        assert np.max(np.abs(pos[0, :, 0])) < 1e-6
        length = np.linalg.norm(np.diff(pos, axis=0), axis=2).sum(axis=0)
        assert np.max(abs(length - 6)) < 0.02
    for t, side in [(0, 1), (1, -1)]:
        assert np.max(abs(leaf(1, t)[:, :, :3] - leaf(side)[:, :, :3])) < 0.011
    for time in np.arange(0, 13, 1 / 60):
        k = curve(cfg["camera"], time)
        assert 5 < k[6] < 80 and np.linalg.norm(k[:3] - k[3:6]) > 2
    scene = cfg["scenes"][1]
    paths = {"road": path(scene["paths"]["road"])}

    def at(t):
        return solve(scene["objects"], t, paths)

    assert len({at(t)["rabbit"][0] for t in np.arange(1.1, 3.42, 0.02)}) == 8
    start, contact, owner, (dx, dy, dz), _ = scene["objects"][-1]["catch"]
    assert (
        min(np.diff([at(t)["dough"][1]["x"] for t in np.linspace(start, contact, 80)]))
        > 0
    )
    for t in np.arange(contact, 7, 0.01):
        states = at(t)
        r = states[owner][1]
        d = states["dough"][1]
        assert r["y"] == 0
        a = np.deg2rad(r["tilt"])
        assert abs(d["x"] - r["x"] - dx * np.cos(a) + dy * np.sin(a)) < 1e-6
        assert abs(d["z"] - r["z"] - dz) < 1e-6
        assert (
            abs(
                d["y"]
                + gutter(d["x"])
                - gutter(r["x"])
                - dx * np.sin(a)
                - dy * np.cos(a)
            )
            < 1e-6
        )
    print("PASS validation, spine, arc length, cameras, gait and hand attachment")
    return story


def sheet(story, out):
    film = Film(story, 640, False)
    times = [
        0.4,
        1.28,
        2.8,
        4.27,
        5.84,
        6,
        6.16,
        7.37,
        8.67,
        9.51,
        9.75,
        9.86,
        10.6,
        10.76,
        11.09,
        12.93,
    ]
    im = Image.new("RGB", (4 * 400, 4 * 225))
    for i, t in enumerate(times):
        pic = film.frame(t).resize((400, 225), Image.Resampling.LANCZOS)
        ImageDraw.Draw(pic).text(
            (6, 7), f"{t:.2f}s", fill="white", stroke_fill="black", stroke_width=1
        )
        im.paste(pic, (400 * (i % 4), 225 * (i // 4)))
    # Catch swapped front/back materials by sampling the blue water under the leaf.
    for t in [5.83, 6.17]:
        frame = np.asarray(film.frame(t), dtype=float)
        water = frame[210:240, 395:461]
        assert (water[:, :, 2] - water[:, :, 0]).mean() > 25
    im.save(out, quality=94)
    print("PASS GPU render and river reveal. Review", out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheet", type=Path)
    args = parser.parse_args()
    story = check()
    if args.sheet:
        sheet(story, args.sheet)
