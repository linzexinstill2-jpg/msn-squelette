"""Audit a planned parts table in Python or its evaluated assembly in Blender. Units: mm."""
import argparse
import json
import math
import sys
from pathlib import Path

EPS = 1e-5  # floating-point noise in mm, not a fit allowance


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def vector(x, n=3):
    return isinstance(x, list) and len(x) == n and all(number(v) for v in x)


def label(x):
    return isinstance(x, str) and bool(x.strip())


def validate(spec):
    require(isinstance(spec, dict) and spec.get('units') == 'mm', 'Set units to mm')
    parts, pairs = spec.get('parts'), spec.get('pairs')
    require(isinstance(parts, list) and parts, 'Empty parts')
    require(isinstance(pairs, list) and pairs, 'Declare critical pairs')
    rest = spec.get('rest_frame', 1)
    frames = spec.get('sample_frames', [])
    require(type(rest) is int and isinstance(frames, list) and
            all(type(f) is int for f in frames), 'Frames must be integers')
    tol = spec.get('tolerance_mm', 0.01)
    require(number(tol) and tol >= 0, 'Bad tolerance_mm')
    rows, names = {}, set()
    for p in parts:
        require(isinstance(p, dict) and label(p.get('id')), 'Missing part id')
        key = p['id']
        obj = p.get('object', key)
        require(key not in rows, 'Duplicate id: ' + key)
        require(label(obj) and obj not in names, 'Bad or reused object: ' + key)
        require(vector(p.get('center_mm')) and vector(p.get('size_mm')) and min(p['size_mm']) > 0,
                'Bad center_mm or size_mm: ' + key)
        if 'pivot_mm' in p:
            require(vector(p['pivot_mm']), 'Bad pivot: ' + key)
        for field in ('parent', 'material'):
            if field in p:
                require(label(p[field]), 'Bad ' + field + ': ' + key)
        require(p.get('parent') != obj, 'Parent is self: ' + key)
        rows[key] = p
        names.add(obj)
    for j, pair in enumerate(pairs):
        err = 'Invalid pair ' + str(j)
        require(isinstance(pair, dict), err)
        a, b, mode = (pair.get(k) for k in ('a','b','mode'))
        require(label(a) and label(b) and a in rows and b in rows and a != b, err + ' endpoints')
        require(mode in ('gap','seat','surface'), err + ' mode')
        if mode == 'surface':
            require(not {'axis','min_mm','max_mm','probe_mm'}.intersection(pair),
                    err + ': surface checks intersections only')
            continue
        require(pair.get('axis') in ('X','Y','Z'), err + ' axis')
        low, high = pair.get('min_mm', 0), pair.get('max_mm')
        require(number(low) and low >= 0 and (high is None or number(high) and high >= low),
                err + ' limits')
        if mode == 'gap':
            require(low > EPS, err + ': gap needs positive min_mm')
        else:
            require(low == 0 and high is not None and 'probe_mm' in pair,
                    err + ': seat needs max_mm and probe_mm')
        if 'probe_mm' in pair:
            require(vector(pair['probe_mm'], 2), err + ' probe_mm')
    return rows, list(dict.fromkeys([rest] + frames)), tol


def box(row):
    return [[c + sign * s / 2 for c, s in zip(row['center_mm'], row['size_mm'])]
            for sign in (-1, 1)]


def inspect_pair(pair, shapes, mesh):
    a, b = (shapes[pair[k]] for k in ('a','b'))
    mode = pair['mode']
    result = dict(pair=pair, issues=[])
    issues = result['issues']
    if mesh:
        hits = a['tree'].overlap(b['tree'])
        result['bvh_pairs'] = len(hits)
        if hits:
            result['sample_faces'] = list(hits[0])
            if mode != 'seat':
                issues.append('Surface intersection or contact, inspect section')
    if mode == 'surface':
        result['scope'] = 'triangle surfaces only' if mesh else 'deferred to evaluated mesh'
        return result
    k = 'XYZ'.index(pair['axis'])
    u, v = [i for i in range(3) if i != k]
    alo, ahi = a['box']
    blo, bhi = b['box']
    gap = blo[k] - ahi[k]
    result['axis_gap_mm'] = gap
    if gap + EPS < pair.get('min_mm', 0):
        issues.append('Insufficient ordered axial clearance')
    if pair.get('max_mm') is not None and gap > pair['max_mm'] + EPS:
        issues.append('Excessive separation')
    if 'probe_mm' in pair:
        point = pair['probe_mm']
        if any(not(max(alo[i], blo[i])-EPS <= x <= min(ahi[i], bhi[i])+EPS)
               for i, x in zip((u,v), point)):
            issues.append('Probe outside shared projected bounds')
        elif mesh:
            # Shoot from opposite sides toward the two facing surfaces.
            direction = [0., 0., 0.]
            start = [0., 0., 0.]
            start[u], start[v] = point
            def hit(shape, sign, z):
                start[k] = z
                direction[k] = sign
                return shape['tree'].ray_cast(start, direction)[0]
            left = hit(a, -1, ahi[k] + 1)
            right = hit(b, 1, blo[k] - 1)
            if left is None or right is None:
                issues.append('Missing surface at probe')
            else:
                local = right[k] - left[k]
                result['probe_gap_mm'] = local
                if local + EPS < pair.get('min_mm', 0) or (
                   pair.get('max_mm') is not None and local > pair['max_mm'] + EPS):
                    issues.append('Probe gap outside limits')
    return result


def evaluate(row, dg, factor):
    import bpy
    from mathutils.bvhtree import BVHTree
    name = row.get('object', row['id'])
    obj = bpy.context.view_layer.objects.get(name)
    require(obj is not None and not obj.hide_render, 'Missing or hidden object: ' + name)
    ev = obj.evaluated_get(dg)
    require(ev.type in {'MESH','CURVE','FONT','SURFACE'}, 'Not a surface: ' + name)
    me = ev.to_mesh()
    try:
        require(me and me.polygons, 'Empty mesh: ' + name)
        mx = ev.matrix_world
        points = [(mx @ vert.co) * factor for vert in me.vertices]
        require(all(math.isfinite(x) for pt in points for x in pt), 'Nonfinite geometry: ' + name)
        bounds = [[fn(pt[i] for pt in points) for i in range(3)] for fn in (min, max)]
        faces = [tuple(p.vertices) for p in me.polygons]
        slots = ev.material_slots
        used = sorted({slots[i].material.name for i in {p.material_index for p in me.polygons}
                       if i < len(slots) and slots[i].material})
        return dict(box=bounds, pivot=list(mx.translation * factor),
                    parent=ev.parent.name if ev.parent else None, materials=used,
                    tree=BVHTree.FromPolygons(points, faces))
    finally:
        ev.to_mesh_clear()


def run(spec, mesh=False):
    rows, frames, tol = validate(spec)
    report = {'stage': 'mesh' if mesh else 'plan', 'units': 'mm', 'errors': [], 'checks': []}
    errors = report['errors']
    if mesh:
        import bpy
        sc = bpy.context.scene
        require(sc.unit_settings.system == 'METRIC', 'Set Blender scene units to METRIC')
        factor = sc.unit_settings.scale_length * 1000
        report['mm_per_blender_unit'] = factor
        prev = sc.frame_current, sc.frame_subframe
    try:
        for frame in (frames if mesh else frames[:1]):
            shapes, checks = {}, []
            if mesh:
                sc.frame_set(frame)
                dg = bpy.context.evaluated_depsgraph_get()
            for key, row in rows.items():
                target = box(row)
                if not mesh:
                    shapes[key] = {'box': target}
                    continue
                try:
                    info = evaluate(row, dg, factor)
                except ValueError as exc:
                    errors.append(f'{frame} {key}: {exc}')
                    continue
                shapes[key] = info
                if frame == frames[0]:
                    if any(abs(x-y) > tol + EPS for got, want in zip(info['box'], target)
                           for x, y in zip(got, want)):
                        errors.append(f'{frame} {key}: rest bounds differ from design')
                    if 'pivot_mm' in row and any(abs(x-y) > tol + EPS
                            for x, y in zip(info['pivot'], row['pivot_mm'])):
                        errors.append(f'{frame} {key}: pivot mismatch')
                    if 'parent' in row and info['parent'] != row['parent']:
                        errors.append(f'{frame} {key}: parent mismatch')
                if 'material' in row and row['material'] not in info['materials']:
                    errors.append(f'{frame} {key}: material not used')
            for pair in spec['pairs']:
                if pair['a'] not in shapes or pair['b'] not in shapes:
                    continue  # missing object already reported
                result = inspect_pair(pair, shapes, mesh)
                checks.append(result)
                for issue in result['issues']:
                    errors.append(f"{frame} {pair['a']} -> {pair['b']}: {issue}")
            report['checks'].append(dict(frame=frame, pairs=checks, parts={
                key:{k:v for k,v in value.items() if k != 'tree'} for key,value in shapes.items()}))
    finally:
        if mesh:
            sc.frame_set(prev[0], subframe=prev[1])
    report['passed'] = not errors
    return report


def main():
    mesh = 'bpy' in sys.modules
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('spec', type=Path)
    cli.add_argument('report', type=Path)
    if mesh and '--' not in sys.argv:
        raise ValueError("Blender needs -- parts.json report.json")
    opts = cli.parse_args(sys.argv[sys.argv.index('--')+1:] if mesh else None)
    try:
        result = run(json.loads(opts.spec.read_text(encoding='utf-8-sig')), mesh)
    except (ValueError, OSError) as exc:
        result = {'passed': False, 'stage': 'mesh' if mesh else 'plan', 'errors': [str(exc)]}
    opts.report.parent.mkdir(parents=True, exist_ok=True)
    with opts.report.open('x', encoding='utf8') as fp:
        json.dump(result, fp, ensure_ascii=False, indent=2, allow_nan=False)
    print('Parts check', result['stage'], 'PASS' if result['passed'] else 'FAIL', result['errors'][:8])
    if not result['passed']:
        if mesh:
            raise ValueError('Parts check failed. See report.')
        raise SystemExit(1)


if __name__ == '__main__':
    main()
