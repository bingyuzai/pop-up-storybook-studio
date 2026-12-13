"""Timing in seconds. Ground paths in normalized image coordinates."""

import math

import numpy as np
from stage import gutter


def clamp(x):
    return max(0.0, min(1.0, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def curve(keys, t):
    if t <= keys[0][0]:
        return np.array(keys[0][1:], float)
    if t >= keys[-1][0]:
        return np.array(keys[-1][1:], float)
    i = next(i for i in range(len(keys) - 1) if keys[i + 1][0] > t)
    a, b = keys[i : i + 2]
    dt = b[0] - a[0]
    s = (t - a[0]) / dt

    def slope(k):
        if k == 0 or k == len(keys) - 1:
            return 0.0
        p, q = keys[k - 1], keys[k + 1]
        return np.subtract(q[1:], p[1:]) / (q[0] - p[0])

    return np.add(a[1:], np.subtract(b[1:], a[1:]) * ease(s)) + dt * s * (1 - s) * (
        (1 - s) * slope(i) - s * slope(i + 1)
    )


def path(points):
    uv = np.asarray(points)
    if np.any((uv < 0) | (uv > 1)) or len(uv) < 2:
        raise ValueError("invalid UV path")
    xy = (uv - 0.5) * [12, 6]
    samples = np.asarray(
        [
            curve([[i, *p] for i, p in enumerate(xy)], u)
            for u in np.linspace(0, len(xy) - 1, 256)
        ]
    )
    dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(samples, axis=0), axis=1))]
    if dist[-1] < 1e-6:
        raise ValueError("path has zero length")

    def at(u):
        return np.array(
            [np.interp(clamp(u) * dist[-1], dist, col) for col in samples.T]
        )

    return at, dist[-1]


def travel(start, end, t, ramp=0.12):
    u = clamp((t - start) / (end - start))
    if u < ramp:
        return 0.5 * u * u / ramp / (1 - ramp)
    if u > 1 - ramp:
        return 1 - 0.5 * (1 - u) ** 2 / ramp / (1 - ramp)
    return (u - 0.5 * ramp) / (1 - ramp)


def pose(obj, t, paths):
    data = {
        k: obj[k]
        for k in (
            "x",
            "z",
            "h",
            "y",
            "yaw",
            "tilt",
            "width",
            "pin",
            "shade",
            "bow",
            "thick",
            "cast",
            "reverse",
        )
        if k in obj
    }
    name = obj.get("art")
    if "keys" in obj:
        for key, values in obj["keys"].items():
            data[key] = float(curve(values, t)[0])
    if "route" in obj:
        point, length = paths[obj["route"]]
        begin, end, u0, u1 = obj["walk"]
        s = travel(begin, end, t)
        data["x"], data["z"] = point(u0 + (u1 - u0) * s)
        distance = abs(u1 - u0) * length * s
        if "cycle" in obj:
            seq = obj["cycle"]
            idx = int(distance / obj["stride"] * len(seq)) % len(seq)
            name, scale, lift = seq[idx]
            data["h"] *= scale
            data["y"] = data.get("y", 0) + lift
        if "bounce" in obj:
            count, lift = obj["bounce"]
            phase = (s * count) % 1
            data["y"] = 4 * phase * (1 - phase) * lift
            data["tilt"] = 12 * math.sin(math.tau * s * count)
            k = 1 - 0.11 * math.exp(-min(phase, 1 - phase) * 18)
            data["width"] = data["h"] * obj.get("ratio", 1.2) / k
            data["h"] *= k
    for when, art in obj.get("poses", []):
        if t >= when:
            name = art
            if "cycle" in obj:
                data.update(h=obj["h"], y=obj.get("y", 0.0))
    for when, flip in obj.get("mirrors", []):
        if t >= when:
            data["reverse"] = flip
    if "sway" in obj:
        data["tilt"] = data.get("tilt", 0) + obj["sway"] * math.sin(
            t * 2.8 + 3 * data["x"]
        )
    return name, data


def solve(objects, t, paths):
    states = {}
    for o in objects:
        name, d = pose(o, t, paths)
        if "catch" in o:
            start, end, owner, offset, arc = o["catch"]
            if t >= start:
                parent = states[owner][1]
                u = clamp((t - start) / (end - start))
                # Freeze the launch point. Aim at where the hand will be at contact.
                at = parent
                if u < 1.0:
                    anchor = next(p for p in objects if p["id"] == owner)
                    at = pose(anchor, end, paths)[1]
                    _, initial = pose(o, start, paths)
                    for field in ["x", "y", "z"]:
                        d[field] = initial.get(field, 0.0)
                angle = math.radians(at.get("tilt", 0.0))
                x, y, z = offset
                tx = at["x"] + x * math.cos(angle) - y * math.sin(angle)
                tz = at["z"] + z
                ty = (
                    at.get("y", 0)
                    + x * math.sin(angle)
                    + y * math.cos(angle)
                    + gutter(at["x"])
                    - gutter(tx)
                )
                d["x"] += (tx - d["x"]) * u
                d["z"] += (tz - d["z"]) * u
                d["y"] = d.get("y", 0) * (1 - u) + ty * u + arc * 4 * u * (1 - u)
                d["tilt"] = 12 * math.sin(math.tau * u) + parent.get("tilt", 0.0) * u
                # Keep contact through the impact compression.
                k = 1 - 0.135 * math.exp(-(((t - end - 0.055) / 0.059) ** 2))
                compression = 0.89 if "bounce" in o else 1.0
                d["h"] = o["h"] * (compression + (1 - compression) * ease(u * 6))
                d["width"] = d["h"] * o.get("ratio", 1.2) / k
                d["h"] *= k
        states[o["id"]] = (name, d)
    return states
