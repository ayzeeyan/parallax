"""Air you can see. Small beads ride the pressure wave, crowd where it squeezes and thin out where it stretches.

Beads are grouped into thin slices across the direction of travel. A slice moves as one rigid body, which is exact for
a plane wave, costs the renderer nothing and allows any signal. Each slice glows with its own pressure.
"""

import bpy
import numpy as np
import stage

AMBER, CYAN, PEARL = np.array((1.0, 0.27, 0.018)), np.array((0.02, 0.55, 1.0)), np.array((0.70, 0.84, 1.0))


def ball(detail):
    import bmesh

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
    v = np.array([p.co[:] for p in bm.verts])
    f = np.array([[p.index for p in q.verts] for q in bm.faces])
    bm.free()
    return v, f


class Air:
    """Slices of beads between two z positions. inside(points) keeps the beads that belong to the volume."""

    def __init__(self, name, box, step, spacing, radius, inside, seed=1, detail=2, body=(0.035, 0.036, 0.040), rough=0.30):
        rng = np.random.default_rng(seed)
        (x0, x1), (y0, y1), (z0, z1) = box
        v, f = ball(detail)
        self.slices = []
        count = round((z1 - z0) / step)
        total = 0
        # A shaken grid: even coverage without clumps that could pass for a squeeze.
        lo, hi = np.array((x0, y0, z0)), np.array((x1, y1, z1))
        cells = np.maximum(1, np.round((hi - lo) / spacing)).astype(int)
        grid = np.stack(np.meshgrid(*(np.arange(c) for c in cells), indexing="ij"), -1).reshape(-1, 3)
        points = lo + (grid + 0.5 + rng.uniform(-0.46, 0.46, grid.shape)) / cells * (hi - lo)
        points = points[inside(points)]
        which = np.minimum(((points[:, 2] - z0) / step).astype(int), count - 1)
        for i in range(count):
            at = points[which == i]
            if not len(at):
                continue
            mid = z0 + (i + 0.5) * step
            size = radius * rng.uniform(0.8, 1.15, len(at))
            local = at - (0, 0, mid)
            verts = (local[:, None] + size[:, None, None] * v[None]).reshape(-1, 3)
            faces = (f[None] + (np.arange(len(at)) * len(v))[:, None, None]).reshape(-1, 3)
            mesh = bpy.data.meshes.new(f"{name} {i}")
            mesh.from_pydata(verts.tolist(), [], faces.tolist())
            g_ = stage.sh.Graph(f"{name} {i}")
            glow = g_.node("ShaderNodeValue")
            tone = g_.bsdf.inputs["Emission Color"]
            g_.set(Base_Color=(*body, 1), Roughness=rough, Emission_Strength=glow.outputs[0])
            o = stage.sp.link(f"{name} {i}", mesh, g_.mat, None, 0)
            o.location.z = mid
            o.visible_shadow = False
            self.slices.append((mid, o, glow.outputs[0], tone))
            total += len(at)
        self.z = np.array([s[0] for s in self.slices])
        print(f"AIR {name}: {total} beads in {len(self.slices)} slices", flush=True)

    def pose(self, f, shift, glow, tone=None, show=None):
        """Arrays over slices for frame f: displacement, emission, colour and visibility."""
        for i, (mid, o, level, color) in enumerate(self.slices):
            seen = show is None or show[i] > 0.004
            o.location.z = mid + float(shift[i])
            o.keyframe_insert("location", index=2, frame=f)
            if show is not None:
                o.hide_render = not seen
                o.keyframe_insert("hide_render", frame=f)
            level.default_value = float(glow[i]) * (1 if show is None else float(show[i]))
            level.keyframe_insert("default_value", frame=f)
            if tone is not None:
                color.default_value = (*map(float, tone[i] if tone.ndim > 1 else tone), 1)
                if tone.ndim > 1 or f == 1:
                    color.keyframe_insert("default_value", frame=f)
