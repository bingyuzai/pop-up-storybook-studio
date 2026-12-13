"""OpenGL paper theatre. World x right, y up, z towards the audience."""

import math
import os
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent


def unit(a):
    length = np.linalg.norm(a)
    if length < 1e-8:
        raise ValueError("Degenerate camera axis")
    return a / length


def view(eye, center):
    f = unit(np.subtract(center, eye))
    r = unit(np.cross(f, [0, 1, 0]))
    m = np.eye(4)
    m[:3, :3] = [r, np.cross(r, f), -f]
    m[:3, 3] = -m[:3, :3] @ eye
    return m


def lens(eye, target, fov, aspect):
    s = 1 / math.tan(math.radians(fov) / 2)
    return np.array(
        [[s / aspect, 0, 0, 0], [0, s, 0, 0], [0, 0, -1.004, -0.2004], [0, 0, -1, 0]]
    ) @ view(eye, target)


def strip(lo, hi, u, v0=0.0, v1=1.0):
    p = np.empty((len(u), 2, 5), "f4")
    p[:, 0, :3], p[:, 1, :3] = lo, hi
    p[:, :, 3] = np.asarray(u)[:, None]
    p[:, :, 4] = [v0, v1]
    return p


def gutter(x):
    return 0.065 - 0.088 * np.exp(-np.abs(x) * 4) + 0.025 * np.sin(np.abs(x) * 0.56)


def leaf(side, turn=None):
    """Rotate resting segments, preserving arclength along both edges of the paper."""
    s = np.linspace(0, 1, 129)
    out = []
    for front in [-1, 1]:
        if turn is None:
            x = side * 6 * s
            y = gutter(x)
        else:
            a = math.pi * turn + math.sin(math.pi * turn) * (
                0.86 * (0.5 - s) + front * 0.09 * s
            )
            dx = np.diff(6 * s)
            dy = np.diff(gutter(6 * s))
            tilt = (a[1:] + a[:-1]) * 0.5 + np.arctan2(dy, dx) * math.cos(
                math.pi * turn
            )
            length = np.hypot(dx, dy)
            x = np.r_[0, np.cumsum(length * np.cos(tilt))]
            y = gutter(0) + 0.009 + np.r_[0, np.cumsum(length * np.sin(tilt))]
        out.append(np.stack([x, y, s * 0 + 3 * front], axis=1))
    return strip(*out, 0.5 + side * 0.5 * s)


class Stage:
    def __init__(self, folder, w, h):
        self.root = Path(folder)
        self.wh = (w, h)
        c = self.c = gl.create_standalone_context(
            require=330,
            **({"backend": os.environ["BOOK_GL"]} if os.environ.get("BOOK_GL") else {}),
        )
        print(c.info["GL_RENDERER"], w, h, flush=True)
        self.tex = {}
        self.opaque = set()
        self.water = False
        self.white = c.texture((1, 1), 4, b"\xff" * 4)
        self.sm = c.depth_texture((3072, 3072))
        self.sm.repeat_x = self.sm.repeat_y = False
        self.shadows = c.framebuffer(depth_attachment=self.sm)
        self.color = c.texture(self.wh, 4)
        self.depth = c.depth_texture(self.wh)
        self.depth.compare_func = ""
        self.frame = c.framebuffer([self.color], self.depth)
        self.output = c.simple_framebuffer(self.wh)
        self.light = np.diag([1 / 10, 1 / 9, -1 / 17, 1.0]) @ view(
            [-6.0, 12.0, 5.0], [0.0, 0.0, 0.0]
        )
        self.light[2, 3] = 0.0
        self.draws = []
        self.program = c.program(
            vertex_shader="""#version 330
        uniform mat4 vp;
        in vec3 pos;
        in vec2 texcoord;
        out vec2 uv;
        out vec3 world;
        void main(){ world=pos; uv=texcoord; gl_Position=vp*vec4(pos,1.); }
        """,
            fragment_shader=(ROOT / "paper.frag").read_text(),
        )
        self.post = c.program(
            vertex_shader="""#version 330
        out vec2 uv;
        void main(){
          uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
          gl_Position=vec4(uv*2.-1.,0.,1.);
        }""",
            fragment_shader=(ROOT / "finish.frag").read_text(),
        )
        self.full = c.vertex_array(self.post, [])
        self.buf = c.buffer(reserve=1024 * 1024)
        self.vao = c.vertex_array(
            self.program, [(self.buf, "3f 2f", "pos", "texcoord")]
        )
        self.program["shade"] = 1
        self.post["depths"] = 1

    def art(self, name):
        if name not in self.tex:
            with Image.open(self.root / name) as im:
                im = im.convert("RGBA")
                alpha = im.getchannel("A")
                if alpha.getextrema()[0] >= 245:
                    self.opaque.add(name)
                bb = alpha.point(lambda x: 255 if x > 100 else 0).getbbox()
                if bb is None:
                    raise ValueError(f"empty image: {name}")
                im = im.crop(bb)
                data = im.convert("RGBa").tobytes()
                t = self.c.texture(im.size, 4, data)
                t.repeat_x = t.repeat_y = False
                t.build_mipmaps()
                t.anisotropy = 8
                self.tex[name] = t
        return self.tex[name]

    def add(self, geo, kind, tex=None, rgb=(1.0, 1.0, 1.0), cast=True):
        self.draws.append((geo, kind, tex or self.white, rgb, cast))

    def board(self, w, d, y, bottom, rgb, kind):
        for z in [d, -d]:
            self.add(
                strip(
                    [[-w, bottom, z], [w, bottom, z]], [[-w, y, z], [w, y, z]], [0, 1]
                ),
                kind,
                rgb=rgb,
            )
        for x in [-w, w]:
            self.add(
                strip(
                    [[x, bottom, -d], [x, bottom, d]], [[x, y, -d], [x, y, d]], [0, 1]
                ),
                kind,
                rgb=rgb,
            )
        self.add(
            strip([[-w, y, -d], [w, y, -d]], [[-w, y, d], [w, y, d]], [0, 1]),
            kind,
            rgb=rgb,
        )

    def book(self, left, right, turn=None):
        self.board(6.19, 3.17, -0.32, -0.48, (0.52, 0.15, 0.12), 3)
        self.board(6.202, 3.182, -0.385, -0.415, (1.0, 0.69, 0.25), 5)
        self.board(6.04, 3.04, -0.036, -0.32, (0.98, 0.83, 0.64), 2)
        X = np.linspace(-6.0, 6.0, 161)
        for z in [-3.0, 3.0]:
            self.add(
                strip(
                    np.stack([X, X * 0 - 0.038, X * 0 + z], 1),
                    np.stack([X, gutter(X), X * 0 + z], 1),
                    X / 12 + 0.5,
                ),
                2,
                rgb=(1.0, 0.88, 0.69),
            )
        self.add(leaf(-1), 1, self.art(left))
        self.add(leaf(1), 1, self.art(right))
        if turn is not None:
            self.add(leaf(1, turn), 6, self.art(left))
            self.back = self.art(right)

    def card(
        self,
        name,
        x,
        z,
        h,
        y=0.0,
        fold=1.0,
        tilt=0.0,
        yaw=0.0,
        width=None,
        bow=0.014,
        reverse=False,
        thick=0.016,
        cast=True,
        shade=1.0,
        pin=0.5,
    ):
        if fold <= 0.001:
            return
        tex = self.art(name)
        w = width or h * tex.width / tex.height
        t = np.linspace(0.0, 1.0, 17)
        ang = math.radians(tilt)
        b = math.radians(yaw)
        a = (1 - fold) * 1.39 * (-1 if z < 1.45 else 1)

        def points(v, offset):
            dx = w * (t - pin)
            dy = h * v
            dz = w * bow * (2 * t - 1) ** 2 + offset
            u = dx * np.cos(ang) - dy * np.sin(ang)
            v = dy * np.cos(ang) + dx * np.sin(ang)
            j = v * np.cos(a) - dz * np.sin(a)
            k = v * np.sin(a) + dz * np.cos(a)
            return np.stack(
                [
                    x + u * np.cos(b) + k * np.sin(b),
                    j + gutter(x) + y * fold + 0.012,
                    z + k * np.cos(b) - u * np.sin(b),
                ],
                axis=1,
            )

        for offset in [-thick, -thick * 0.5, 0.0] if thick and fold > 0.35 else [0.0]:
            g = strip(points(1, offset), points(0, offset), 1 - t if reverse else t)
            self.add(g, 4 if offset else 0, tex, (shade,) * 3, cast and not offset)
        if cast and y < 0.8 and fold > 0.01:
            r = min(w * 0.55, h * 0.65) * max(0.25, 1 - y * 0.7)
            X = np.linspace(x - r, x + r, 17)
            Y = gutter(X) + 0.007

            def edge(d):
                return np.stack([X, Y, X * 0 + z + d], axis=1)

            self.add(
                strip(edge(-r * 0.33), edge(r * 0.33), np.linspace(0, 1, 17)),
                7,
                rgb=(fold * max(0.0, 1 - y * 1.2), 1, 1),
                cast=False,
            )

    def render(self, eye, target, fov, focus, blur, clock):
        c = self.c
        vp = lens(eye, target, fov, self.wh[0] / self.wh[1])
        p = self.program
        p["light"].write(self.light.T.astype("f4").tobytes())
        p["other"] = 2
        p["time"] = clock
        p["water"] = self.water
        getattr(self, "back", self.white).use(2)
        data = np.concatenate([g for g, *_ in self.draws]).tobytes()
        self.buf.orphan(max(len(data), self.buf.size))
        self.buf.write(data)
        c.enable_only(gl.DEPTH_TEST)
        c.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        for depth, fb, mat in [
            (True, self.shadows, self.light),
            (False, self.frame, vp),
        ]:
            fb.use()
            fb.clear()
            p["depthOnly"] = depth
            p["vp"].write(mat.T.astype("f4").tobytes())
            if not depth:
                self.sm.use(1)
                c.enable(gl.BLEND)
            idx = 0
            for geo, kind, tex, rgb, cast in self.draws:
                if not depth or cast:
                    tex.use(0)
                    p["kind"] = kind
                    p["tint"] = rgb
                    self.vao.render(gl.TRIANGLE_STRIP, len(geo) * 2, idx)
                idx += len(geo) * 2
        self.draws.clear()
        self.output.use()
        c.enable_only(0)
        self.color.use(0)
        self.depth.use(1)
        self.post["focus"] = focus
        self.post["blur"] = blur
        self.post["time"] = clock
        self.full.render(vertices=3)
        raw = self.output.read(components=3, alignment=1)
        return Image.frombytes("RGB", self.wh, raw).transpose(
            Image.Transpose.FLIP_TOP_BOTTOM
        )
