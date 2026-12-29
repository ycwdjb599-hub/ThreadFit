"""Two independently loaded pinned panels. Units are metres and seconds."""
import ctypes as ct
import json
from pathlib import Path
import sys
from time import perf_counter_ns as clock, process_time_ns as cpu
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from threadfit import Cloth, Panel, compile_outfit
from runtime.layers import Layers


def display(c, triangles=False):
    def read(q):
        return c.actor.api.fit_draw_read(c.draw, 0, q)
    ptr, count, dtype = (4, 3, ct.c_int) if triangles else (7, 2, ct.c_float)
    size = read(count) * (1 if triangles else 3)
    address = read(ptr)
    if not address or size <= 0 or size % 3:
        raise ValueError("Unexpected display buffer")
    data = (dtype * size).from_address(address)
    return np.ctypeslib.as_array(data).reshape(-1, 3).copy()


def intersections(a, b):
    """Triangle SAT on final display surfaces, including coplanar edge normals."""
    a, b = a.astype('d'), b.astype('d')
    lo, hi = a.min(1), a.max(1)
    u, v = b.min(1), b.max(1)
    overlap = (lo[:, None, 0] <= v[:, 0]) & (hi[:, None, 0] >= u[:, 0])
    for k in (1, 2):
        overlap &= (lo[:, None, k] <= v[:, k]) & (hi[:, None, k] >= u[:, k])
    i, j = np.where(overlap)
    if not len(i):
        return 0
    p, q = a[i], b[j]
    ep, eq = np.roll(p, 1, 1)-p, np.roll(q, 1, 1)-q
    np_, nq = [np.cross(e[:, :1], e[:, 1:2]) for e in (ep, eq)]
    axes = np.concatenate([np_, nq, np.cross(np_, ep), np.cross(nq, eq),
        np.cross(ep[:, :, None], eq[:, None]).reshape(len(i), 9, 3)], 1)
    s, t = (x @ axes.transpose(0, 2, 1) for x in (p, q))
    separated = (s.max(1) < t.min(1)) | (t.max(1) < s.min(1))
    return int((~separated.any(1)).sum())


def pair(files, base, free, fast, mapped=True):
    axis = np.array([0, 1, 0], 'f')
    depths, frames, failed = [], [], []
    collisions = []
    drift = 0.
    with Cloth(*files[0], accelerated=fast) as a, Cloth(*files[1], accelerated=fast) as b, \
            Layers(2, name='Accelerated' if fast else 'ThreadFit') as group:
        for j, cloth in enumerate((a, b)):
            group.panel(j, free.size, display(cloth, True), movable=free.ravel())
        triangles = display(a, True)
        group.contact(0, 1, gap=.003, search=.04)
        for tick in range(240):
            group.begin(tick)
            a.step(air=axis * (1.5 if tick < 120 else 0))
            inner = display(a)
            group.put(0, tick, inner)
            pose = base[1].reshape(-1, 3)
            planes = group.planes(1, tick, pose, axis)
            if mapped:
                # Identical grids also have known material-point correspondence.
                planes[:, :3] = axis
                planes[:, 3] = np.minimum(planes[:, 3], pose[:, 1]-inner[:, 1]-.003)
            b.step(air=-axis, poses={0: pose}, planes={0: planes})
            group.put(1, tick, display(b), axis)
            result = group.solve()
            if not result['ok']:
                failed.append([tick, result['remaining']*1000])
            outer = group.read(1)
            count = intersections(inner[triangles], outer[triangles])
            if count:
                collisions.append([tick, count])
            frames.append(np.stack([inner, outer]))
            for x, ref in zip((inner, outer), base):
                drift = max(drift, float(abs(x[:10]-ref[0]).max()))
            depths.append(float((outer[:, 1]-inner[:, 1]).min())*1000)
    return np.stack(frames), dict(pin_mm=drift*1000, min_corresponding_y_mm=min(depths),
        worst_tick=int(np.argmin(depths)), unresolved_tick_mm=failed, intersection_tick_pairs=collisions)


def bench(files):
    rows = []
    with Cloth(*files, accelerated=True) as c:
        for tick in range(630):
            start_cpu = cpu()
            start = clock()
            c.step(air=(0, 2, 0), draw=False)
            split = clock()
            c.update()
            end = clock()
            rows.append([split-start, end-split, end-start, cpu()-start_cpu])
    with Cloth(*files, accelerated=True) as c:
        a = c.actor
        a.q[:3] = (0, 2, 0)
        call, args = a.api.fit_step, (a.h, a.q.ctypes.data, None, 0)
        for row in rows:
            start = clock()
            code = call(*args)
            row.append(clock()-start)
            if code:
                raise RuntimeError(code)
    return dict(zip(['step_no_draw', 'draw_update', 'total_wall', 'process_cpu', 'fit_step_ctypes'],
                    np.percentile(np.array(rows[30:])*1e-6,[50,95],axis=0).T.tolist()))


def main(out):
    out.mkdir(parents=True, exist_ok=False)
    i, j = np.mgrid[:14, :10]
    base = [np.stack([j*.03, i*0+y, .7-i*.03], -1).astype('f') for y in (0., .012)]
    free = (i != 0).astype('f')
    files = [compile_outfit(out/name, [Panel(p, free)]) for name,p in zip(('inner','outer'),base)]
    _, control = pair(files, base, free, True, mapped=False)
    ref, r = pair(files, base, free, False)
    fast, f = pair(files, base, free, True)
    delta = float(abs(ref-fast).max())*1000
    report = dict(search_only_control=control, reference=r, accelerated=f, max_component_delta_mm=delta,
                  single_140_p50_p95_ms=bench(files[0]))
    print(json.dumps(report, indent=2), flush=True)
    assert control['intersection_tick_pairs'], 'The negative case must exercise the detector'
    assert np.isfinite(fast).all() and delta < .01
    assert all(d['pin_mm'] < .2 and not d['unresolved_tick_mm'] and not d['intersection_tick_pairs'] and
               d['min_corresponding_y_mm'] > 0 for d in (r,f))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    main(Path(sys.argv[1]))
