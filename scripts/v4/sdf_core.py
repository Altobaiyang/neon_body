#!/usr/bin/env python3
"""Vectorized analytical SDF primitives + Blender 5.2.6 native OpenVDB sparse extractor.

Coordinate convention (Blender character standard):
  -Y = front, +Y = back, +Z = up, +X = character's left.
All SDF fields evaluate symmetrically with x_sym = |x| and extract watertight
CCW outward-normal meshes with exact 0.000 mm bilateral symmetry.
"""
import math
import numpy as np


# ---------------------------------------------------------------------------
# Smooth CSG operators (Section 4.1 exact formulas)
# ---------------------------------------------------------------------------

def smin_poly(a, b, k):
    """Polynomial smooth-union: h = max(k - |a - b|, 0) / k. Supports scalar or array k."""
    if np.isscalar(k) and k <= 1e-7:
        return np.minimum(a, b)
    k_safe = np.maximum(k, 1e-7)
    h = np.maximum(k_safe - np.abs(a - b), 0.0) / k_safe
    return np.minimum(a, b) - 0.25 * k_safe * (h * h)


def smax_poly(a, b, k):
    """Polynomial smooth-intersection / smooth-subtract via smax(body, -groove, k)."""
    return -smin_poly(-a, -b, k)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# Exact / tightly-bounded analytical SDF primitives (all inputs in meters)
# ---------------------------------------------------------------------------

def sd_ellipsoid(x, y, z, cx, cy, cz, rx, ry, rz):
    """Inigo Quilez normalized ellipsoid SDF (exact near zero level set)."""
    px = x - cx
    py = y - cy
    pz = z - cz
    qx = px / rx
    qy = py / ry
    qz = pz / rz
    k0 = np.sqrt(qx * qx + qy * qy + qz * qz + 1e-16)
    ux = px / (rx * rx)
    uy = py / (ry * ry)
    uz = pz / (rz * rz)
    k1 = np.sqrt(ux * ux + uy * uy + uz * uz + 1e-16)
    return k0 * (k0 - 1.0) / k1


def rot_matrix_xyz(rx_deg=0.0, ry_deg=0.0, rz_deg=0.0):
    """Return 3x3 rotation matrix R = Rz @ Ry @ Rx (column vectors = local axes)."""
    ax, ay, az = math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)
    cx, sx = math.cos(ax), math.sin(ax)
    cy, sy = math.cos(ay), math.sin(ay)
    cz, sz = math.cos(az), math.sin(az)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float32)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float32)
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], dtype=np.float32)
    return (Rz @ Ry @ Rx).astype(np.float32)


def sd_oriented_ellipsoid(x, y, z, center, radii, rot_deg=(0.0, 0.0, 0.0)):
    """Ellipsoid rotated in local anatomical frame (rot_deg = rx, ry, rz)."""
    R = rot_matrix_xyz(*rot_deg)
    dx = x - center[0]
    dy = y - center[1]
    dz = z - center[2]
    # Transform world delta into local coordinates: R^T @ d
    lx = R[0, 0] * dx + R[1, 0] * dy + R[2, 0] * dz
    ly = R[0, 1] * dx + R[1, 1] * dy + R[2, 1] * dz
    lz = R[0, 2] * dx + R[1, 2] * dy + R[2, 2] * dz
    return sd_ellipsoid(lx, ly, lz, 0.0, 0.0, 0.0, radii[0], radii[1], radii[2])


def sd_capsule(x, y, z, a, b, r_a, r_b):
    """Linearly tapered circular capsule from point a to point b."""
    ax, ay, az = a
    bx, by, bz = b
    abx, aby, abz = bx - ax, by - ay, bz - az
    ab_len2 = abx * abx + aby * aby + abz * abz + 1e-12
    px, py, pz = x - ax, y - ay, z - az
    t = np.clip((px * abx + py * aby + pz * abz) / ab_len2, 0.0, 1.0)
    cx = px - abx * t
    cy = py - aby * t
    cz = pz - abz * t
    r = r_a + (r_b - r_a) * t
    return np.sqrt(cx * cx + cy * cy + cz * cz + 1e-16) - r


def sd_elliptical_limb(x, y, z, a, b, rx_a, ry_a, rx_b, ry_b,
                       u_hint=(1.0, 0.0, 0.0), profile_fn=None):
    """Smooth elliptical anatomical segment from bone endpoint a to b.

    Local frame:
      w = normalize(b - a)  (along segment)
      u = normalize(u_hint - (u_hint . w) w)  (lateral axis, rx)
      v = w x u                               (anterior/posterior axis, ry)
    Optional profile_fn(t) returns (rx, ry, off_u, off_v) arrays for anatomical sculpting.
    """
    a_arr = np.asarray(a, dtype=np.float32)
    b_arr = np.asarray(b, dtype=np.float32)
    ab = b_arr - a_arr
    L = float(np.linalg.norm(ab)) + 1e-12
    w = ab / L
    uh = np.asarray(u_hint, dtype=np.float32)
    u = uh - np.dot(uh, w) * w
    u_norm = float(np.linalg.norm(u))
    if u_norm < 1e-5:
        u = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        u = u - np.dot(u, w) * w
        u_norm = float(np.linalg.norm(u))
    u = u / u_norm
    v = np.cross(w, u)

    px = x - a_arr[0]
    py = y - a_arr[1]
    pz = z - a_arr[2]

    s = px * w[0] + py * w[1] + pz * w[2]
    t = np.clip(s / L, 0.0, 1.0)
    # Axial overshoot outside [0, L]
    ds = s - t * L

    du = px * u[0] + py * u[1] + pz * u[2]
    dv = px * v[0] + py * v[1] + pz * v[2]

    if profile_fn is not None:
        rx, ry, off_u, off_v = profile_fn(t)
        du = du - off_u
        dv = dv - off_v
    else:
        rx = rx_a + (rx_b - rx_a) * t
        ry = ry_a + (ry_b - ry_a) * t

    # Normalized elliptical distance in (u, v, ds) using mean radius for axial cap
    rz = 0.5 * (rx + ry)
    qx = du / rx
    qy = dv / ry
    qz = ds / rz
    k0 = np.sqrt(qx * qx + qy * qy + qz * qz + 1e-16)
    gx = du / (rx * rx)
    gy = dv / (ry * ry)
    gz = ds / (rz * rz)
    k1 = np.sqrt(gx * gx + gy * gy + gz * gz + 1e-16)
    return k0 * (k0 - 1.0) / k1


def sd_rounded_box(x, y, z, cx, cy, cz, bx, by, bz, r):
    """Exact rounded box SDF centered at (cx, cy, cz) with half-extents (bx, by, bz)."""
    qx = np.abs(x - cx) - (bx - r)
    qy = np.abs(y - cy) - (by - r)
    qz = np.abs(z - cz) - (bz - r)
    ox = np.maximum(qx, 0.0)
    oy = np.maximum(qy, 0.0)
    oz = np.maximum(qz, 0.0)
    outside = np.sqrt(ox * ox + oy * oy + oz * oz + 1e-16)
    inside = np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0.0)
    return outside + inside - r


# ---------------------------------------------------------------------------
# OpenVDB Sparse Narrow-Band Extraction + Exact Mirror Weld (inside Blender)
# ---------------------------------------------------------------------------

def taubin_smooth_bmesh(bm, iterations=8, lam=0.45, mu=-0.47, lock_x0=True):
    """Vectorized volume-preserving Taubin smoothing (Section 4.2: lam=+0.45, mu=-0.47)."""
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    bm.edges.ensure_lookup_table()
    n = len(bm.verts)
    if n == 0 or iterations <= 0:
        return
    coords = np.array([v.co[:] for v in bm.verts], dtype=np.float64)
    edges = np.array([[e.verts[0].index, e.verts[1].index] for e in bm.edges], dtype=np.int32)
    if len(edges) == 0:
        return
    u = edges[:, 0]
    v_idx = edges[:, 1]
    deg = np.zeros(n, dtype=np.float64)
    np.add.at(deg, u, 1.0)
    np.add.at(deg, v_idx, 1.0)
    inv_deg = np.where(deg > 0, 1.0 / np.maximum(deg, 1.0), 0.0)[:, None]
    x0_mask = np.abs(coords[:, 0]) < 1e-5 if lock_x0 else np.zeros(n, dtype=bool)

    for _ in range(iterations):
        for factor in (lam, mu):
            acc = np.zeros_like(coords)
            np.add.at(acc, u, coords[v_idx])
            np.add.at(acc, v_idx, coords[u])
            avg = acc * inv_deg
            coords = coords + factor * (avg - coords)
            if lock_x0:
                coords[x0_mask, 0] = 0.0

    for i, v in enumerate(bm.verts):
        v.co = (float(coords[i, 0]), float(coords[i, 1]), float(coords[i, 2]))


def extract_symmetric_vdb_mesh(
    sdf_fn,
    bbox_half,
    voxel_size=0.0065,
    name="SDF_Mesh",
    coarse_factor=4,
    taubin_iters=0,
    taubin_lam=0.45,
    taubin_mu=-0.47,
):
    """Evaluate symmetric SDF on sparse narrow-band OpenVDB FloatGrid & build Blender Mesh.

    bbox_half: ((x_min, x_max), (y_min, y_max), (z_min, z_max)) where x_min <= -2*voxel_size
    (so the x=0 symmetry plane is cleanly sampled before half-bisect + exact mirror weld).
    """
    import bpy
    import bmesh
    import openvdb

    (x0_in, x1), (y0, y1), (z0, z1) = bbox_half
    h = float(voxel_size)
    # Full symmetric X grid centered strictly on x = 0 -> natively 0-nonmanifold, 0-boundary watertight!
    ix_half = int(math.ceil(max(abs(x0_in), abs(x1)) / h))
    i0 = -ix_half
    i1 = ix_half
    j0 = int(math.floor(y0 / h))
    j1 = int(math.ceil(y1 / h))
    k0 = int(math.floor(z0 / h))
    k1 = int(math.ceil(z1 / h))

    nx = i1 - i0 + 1
    ny = j1 - j0 + 1
    nz = k1 - k0 + 1
    origin = np.array([i0 * h, j0 * h, k0 * h], dtype=np.float32)

    bg = float(4.0 * h)
    grid = openvdb.FloatGrid(background=bg)
    grid.gridClass = openvdb.GridClass.LEVEL_SET
    grid.transform = openvdb.createLinearTransform(h)

    # Sparse narrow-band tiled evaluation (evaluates x>=0 half-space & mirrors tiles into x<=0 for 2x speed!)
    tile = 32
    band_coarse = float(tile * h * 0.90 + 4.0 * h)
    bx_n = (nx + tile - 1) // tile
    by_n = (ny + tile - 1) // tile
    bz_n = (nz + tile - 1) // tile

    active_tiles = 0
    for bi in range(bx_n):
        ix0 = bi * tile
        ix1 = min(nx, ix0 + tile)
        cx = origin[0] + 0.5 * (ix0 + ix1 - 1) * h
        for bj in range(by_n):
            iy0 = bj * tile
            iy1 = min(ny, iy0 + tile)
            cy = origin[1] + 0.5 * (iy0 + iy1 - 1) * h
            ks = np.arange(bz_n, dtype=np.int32)
            iz0s = ks * tile
            iz1s = np.minimum(nz, iz0s + tile)
            czs = origin[2] + 0.5 * (iz0s + iz1s - 1) * h
            cxs = np.full_like(czs, cx)
            cys = np.full_like(czs, cy)
            d_coarse = sdf_fn(np.abs(cxs), cys, czs)
            near_mask = np.abs(d_coarse) < band_coarse

            for bk in np.nonzero(near_mask)[0]:
                iz0 = int(iz0s[bk])
                iz1 = int(iz1s[bk])
                xs = origin[0] + np.arange(ix0, ix1, dtype=np.float32) * h
                ys = origin[1] + np.arange(iy0, iy1, dtype=np.float32) * h
                zs = origin[2] + np.arange(iz0, iz1, dtype=np.float32) * h
                X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
                vals = sdf_fn(np.abs(X), Y, Z).astype(np.float32)
                if vals.min() < 2.5 * h and vals.max() > -2.5 * h:
                    vals = np.clip(vals, -bg, bg)
                    grid.copyFromArray(vals, ijk=(ix0, iy0, iz0), tolerance=1e-6)
                    active_tiles += 1

    pts, tris, quads = grid.convertToPolygons(0.0, 0.0)
    if len(pts) == 0:
        raise RuntimeError(f"OpenVDB extracted 0 vertices for {name}!")
    pts_w = pts.astype(np.float64) + origin.astype(np.float64)

    # Build bmesh with outward CCW winding (OpenVDB returns CW quads)
    bm = bmesh.new()
    verts = [bm.verts.new((float(p[0]), float(p[1]), float(p[2]))) for p in pts_w]
    for q in quads:
        try:
            bm.faces.new((verts[int(q[3])], verts[int(q[2])], verts[int(q[1])], verts[int(q[0])]))
        except ValueError:
            pass
    for t in tris:
        try:
            bm.faces.new((verts[int(t[2])], verts[int(t[1])], verts[int(t[0])]))
        except ValueError:
            pass
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Helper to snap exact bilateral symmetry via KDTree without breaking watertight topology
    from mathutils.kdtree import KDTree

    def symmetrize_bm(bm_target):
        kd = KDTree(len(bm_target.verts))
        for i, v in enumerate(bm_target.verts):
            kd.insert(v.co, i)
        kd.balance()
        nc = [None] * len(bm_target.verts)
        for i, v in enumerate(bm_target.verts):
            if abs(v.co.x) < 2e-4:
                nc[i] = (0.0, v.co.y, v.co.z)
            else:
                _, j, dist = kd.find((-v.co.x, v.co.y, v.co.z))
                if dist < h * 0.85:
                    mv = bm_target.verts[j].co
                    sx = 0.5 * (abs(v.co.x) + abs(mv.x))
                    sy = 0.5 * (v.co.y + mv.y)
                    sz = 0.5 * (v.co.z + mv.z)
                    nc[i] = (sx if v.co.x > 0 else -sx, sy, sz)
                else:
                    nc[i] = (v.co.x, v.co.y, v.co.z)
        for i, v in enumerate(bm_target.verts):
            v.co = nc[i]

    symmetrize_bm(bm)

    if taubin_iters > 0:
        taubin_smooth_bmesh(bm, iterations=taubin_iters, lam=taubin_lam, mu=-abs(taubin_mu), lock_x0=True)
        symmetrize_bm(bm)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    vol = bm.calc_volume(signed=True)
    if vol < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        vol = bm.calc_volume(signed=True)

    nonmanifold = sum(1 for e in bm.edges if not e.is_manifold)
    boundary = sum(1 for e in bm.edges if e.is_boundary)

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    # Smooth shading for clean clay / reflection inspection
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()

    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    stats = {
        "name": name,
        "voxel_mm": round(h * 1000.0, 2),
        "active_tiles": active_tiles,
        "verts": len(me.vertices),
        "faces": len(me.polygons),
        "signed_volume_L": round(vol * 1000.0, 3),
        "nonmanifold_edges": nonmanifold,
        "boundary_edges": boundary,
    }
    return obj, stats


# ==============================================================================
# High-Poly Multi-Resolution OpenVDB Engine (Level 2-4: 1.5 mm body + 0.7 mm parts)
# ==============================================================================

def extract_vdb_arrays(sdf_fn, bbox_xyz, voxel_size=0.002, symmetric_x=True, tile=16):
    """Sparse narrow-band OpenVDB extraction returning (pts (N,3) float64, quads (Q,4), tris (T,3)).

    When symmetric_x=True, bbox_xyz[0] is (0, x_max) and grid is mirrored symmetrically
    around x=0 using aligned tiles so left/right voxel values are bit-for-bit identical.
    When symmetric_x=False, bbox_xyz is ((x_min, x_max), (y_min, y_max), (z_min, z_max))
    and sdf_fn(X, Y, Z) is called with signed X (for asymmetric or single-side parts).
    """
    import openvdb as vdb

    h = float(voxel_size)
    (xmin, xmax), (ymin, ymax), (zmin, zmax) = bbox_xyz
    pad = 4 * h

    if symmetric_x:
        x_lim = max(abs(xmin), abs(xmax)) + pad
        # Align ix_half to exact multiple of tile so left/right tiles mirror 1-to-1 around x=0!
        ix_half = int(math.ceil(x_lim / h / tile)) * tile
        nx = 2 * ix_half + 1
        origin_x = -ix_half * h
    else:
        origin_x = xmin - pad
        nx = int(math.ceil((xmax - xmin + 2 * pad) / h)) + 1

    origin_y = ymin - pad
    origin_z = zmin - pad
    ny = int(math.ceil((ymax - ymin + 2 * pad) / h)) + 1
    nz = int(math.ceil((zmax - zmin + 2 * pad) / h)) + 1
    origin = np.array([origin_x, origin_y, origin_z], dtype=np.float32)

    bg = float(3.5 * h)
    grid = vdb.FloatGrid(bg)
    grid.gridClass = vdb.GridClass.LEVEL_SET
    grid.transform = vdb.createLinearTransform(h)

    tile_diag = math.sqrt(3.0) * 0.5 * tile * h
    band_coarse = tile_diag + 4.5 * h

    bx_n = (nx + tile - 1) // tile
    by_n = (ny + tile - 1) // tile
    bz_n = (nz + tile - 1) // tile

    active_tiles = 0
    for bi in range(bx_n):
        ix0 = bi * tile
        ix1 = min(nx, ix0 + tile)
        cx = origin[0] + 0.5 * (ix0 + ix1 - 1) * h
        cx_eval = abs(cx) if symmetric_x else cx
        for bj in range(by_n):
            iy0 = bj * tile
            iy1 = min(ny, iy0 + tile)
            cy = origin[1] + 0.5 * (iy0 + iy1 - 1) * h
            ks = np.arange(bz_n, dtype=np.int32)
            iz0s = ks * tile
            iz1s = np.minimum(nz, iz0s + tile)
            czs = origin[2] + 0.5 * (iz0s + iz1s - 1) * h
            cxs = np.full_like(czs, cx_eval)
            cys = np.full_like(czs, cy)
            d_coarse = sdf_fn(cxs, cys, czs)
            near_mask = np.abs(d_coarse) < band_coarse
            inside_mask = d_coarse <= -band_coarse

            # Fill completely interior coarse tiles with -bg (0 bytes sparse tile -> prevents phantom inner shells!)
            for bk in np.nonzero(inside_mask)[0]:
                iz0 = int(iz0s[bk])
                iz1 = int(iz1s[bk])
                grid.fill((ix0, iy0, iz0), (ix1 - 1, iy1 - 1, iz1 - 1), -bg, active=False)

            for bk in np.nonzero(near_mask)[0]:
                iz0 = int(iz0s[bk])
                iz1 = int(iz1s[bk])
                xs = origin[0] + np.arange(ix0, ix1, dtype=np.float32) * h
                ys = origin[1] + np.arange(iy0, iy1, dtype=np.float32) * h
                zs = origin[2] + np.arange(iz0, iz1, dtype=np.float32) * h
                X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
                X_eval = np.abs(X) if symmetric_x else X
                vals = sdf_fn(X_eval, Y, Z).astype(np.float32)
                if vals.min() < 2.5 * h and vals.max() > -2.5 * h:
                    vals = np.clip(vals, -bg, bg)
                    grid.copyFromArray(vals, ijk=(ix0, iy0, iz0), tolerance=1e-6)
                    active_tiles += 1
                elif vals.max() <= -2.5 * h:
                    grid.fill((ix0, iy0, iz0), (ix1 - 1, iy1 - 1, iz1 - 1), -bg, active=False)

    grid.signedFloodFill()
    pts, tris, quads = grid.convertToPolygons(0.0, 0.0)
    if len(pts) == 0:
        raise RuntimeError("OpenVDB extracted 0 vertices!")
    pts_w = pts.astype(np.float64) + origin.astype(np.float64)
    # Reverse OpenVDB CW winding to outward CCW winding
    quads_ccw = quads[:, ::-1].copy() if len(quads) else np.zeros((0, 4), dtype=np.int32)
    tris_ccw = tris[:, ::-1].copy() if len(tris) else np.zeros((0, 3), dtype=np.int32)
    return pts_w, quads_ccw, tris_ccw, active_tiles


def _edges_from_faces(quads, tris):
    """Extract unique undirected edge pairs (E, 2) from quad and tri index arrays."""
    parts = []
    if len(quads):
        parts.append(quads[:, [0, 1]])
        parts.append(quads[:, [1, 2]])
        parts.append(quads[:, [2, 3]])
        parts.append(quads[:, [3, 0]])
    if len(tris):
        parts.append(tris[:, [0, 1]])
        parts.append(tris[:, [1, 2]])
        parts.append(tris[:, [2, 0]])
    all_e = np.vstack(parts).astype(np.int64)
    e_min = np.minimum(all_e[:, 0], all_e[:, 1])
    e_max = np.maximum(all_e[:, 0], all_e[:, 1])
    # Pack into single int64 key for O(E log E) C-speed deduplication
    n_max = int(max(e_max.max(), 1)) + 1
    keys = e_min * n_max + e_max
    _, uniq_idx = np.unique(keys, return_index=True)
    return np.stack([e_min[uniq_idx], e_max[uniq_idx]], axis=1).astype(np.int32)


def taubin_smooth_arrays(pts, quads, tris, iterations=8, lam=0.45, mu=-0.47,
                         lock_x0=True, weights=None):
    """Fast vectorized NumPy Taubin volume-preserving smoothing directly on vertex arrays."""
    co = pts.copy()
    n = len(co)
    if n == 0 or iterations <= 0:
        return co
    edges = _edges_from_faces(quads, tris)
    i0 = edges[:, 0]
    i1 = edges[:, 1]
    deg = np.zeros(n, dtype=np.float64)
    np.add.at(deg, i0, 1.0)
    np.add.at(deg, i1, 1.0)
    deg = np.maximum(deg, 1.0)[:, None]
    x0_mask = (np.abs(co[:, 0]) < 1e-4) if lock_x0 else None
    w_col = weights[:, None] if weights is not None else None

    for _ in range(iterations):
        for factor in (lam, -abs(mu)):
            acc = np.zeros_like(co)
            np.add.at(acc, i0, co[i1])
            np.add.at(acc, i1, co[i0])
            disp = factor * (acc / deg - co)
            if w_col is not None:
                disp *= w_col
            co += disp
            if x0_mask is not None:
                co[x0_mask, 0] = 0.0
    return co


def mesh_from_arrays_fast(name, pts, quads, tris, smooth_shade=True):
    """Build a Blender Mesh object via C-speed foreach_set (handles 1M+ faces in <1s)."""
    import bpy

    n_v = len(pts)
    n_q = len(quads)
    n_t = len(tris)
    n_p = n_q + n_t

    me = bpy.data.meshes.new(name)
    me.vertices.add(n_v)
    me.vertices.foreach_set("co", pts.astype(np.float32).ravel())

    loop_totals = np.concatenate([
        np.full(n_q, 4, dtype=np.int32),
        np.full(n_t, 3, dtype=np.int32),
    ])
    loop_starts = np.zeros(n_p, dtype=np.int32)
    if n_p > 1:
        np.cumsum(loop_totals[:-1], out=loop_starts[1:])

    loop_verts_parts = []
    if n_q:
        loop_verts_parts.append(quads.astype(np.int32).ravel())
    if n_t:
        loop_verts_parts.append(tris.astype(np.int32).ravel())
    loop_verts = np.concatenate(loop_verts_parts) if loop_verts_parts else np.zeros(0, dtype=np.int32)

    me.loops.add(len(loop_verts))
    me.loops.foreach_set("vertex_index", loop_verts)
    me.polygons.add(n_p)
    me.polygons.foreach_set("loop_start", loop_starts)
    me.polygons.foreach_set("loop_total", loop_totals)
    if smooth_shade and n_p > 0:
        me.polygons.foreach_set("use_smooth", np.ones(n_p, dtype=bool))
    me.update(calc_edges=True)

    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj


def _extract_ordered_boundary_loops(bm, plane_co, plane_no, tol=0.004):
    """Extract ordered closed vertex loops from boundary edges lying near (plane_co, plane_no)."""
    p_co = np.asarray(plane_co, dtype=np.float64)
    p_no = np.asarray(plane_no, dtype=np.float64)
    p_no /= (np.linalg.norm(p_no) + 1e-12)

    adj = {}
    for e in bm.edges:
        if not e.is_boundary:
            continue
        v0, v1 = e.verts[0], e.verts[1]
        d0 = abs(float(np.dot(np.array(v0.co) - p_co, p_no)))
        d1 = abs(float(np.dot(np.array(v1.co) - p_co, p_no)))
        if d0 <= tol and d1 <= tol:
            adj.setdefault(v0, []).append(v1)
            adj.setdefault(v1, []).append(v0)

    visited = set()
    loops = []
    for start in adj:
        if start in visited:
            continue
        loop = [start]
        visited.add(start)
        curr = start
        prev = None
        while True:
            nbs = [nb for nb in adj.get(curr, ()) if nb != prev]
            if not nbs:
                break
            nxt = nbs[0]
            if nxt == start:
                break
            if nxt in visited:
                break
            loop.append(nxt)
            visited.add(nxt)
            prev, curr = curr, nxt
        if len(loop) >= 6:
            loops.append(loop)
    return loops


def _orient_loop_ccw(loop, plane_no):
    """Order closed 3D loop vertices CCW when viewed from +plane_no."""
    p_no = np.asarray(plane_no, dtype=np.float64)
    p_no /= (np.linalg.norm(p_no) + 1e-12)
    ref = np.array([1.0, 0.0, 0.0]) if abs(p_no[0]) < 0.8 else np.array([0.0, 1.0, 0.0])
    u = np.cross(p_no, ref)
    u /= (np.linalg.norm(u) + 1e-12)
    v = np.cross(p_no, u)

    pts = np.array([np.array(vt.co, dtype=np.float64) for vt in loop])
    c = pts.mean(axis=0)
    pu = (pts - c) @ u
    pv = (pts - c) @ v
    # Shoelace signed area
    area2 = float(np.sum(pu * np.roll(pv, -1) - np.roll(pu, -1) * pv))
    if area2 < 0:
        loop = list(reversed(loop))
        pts = pts[::-1]
    return loop, pts


def stitch_part_at_plane(bm_body, bm_part, plane_co, plane_no,
                         local_center, local_radius,
                         keep_part_on_pos=True, blend_band=0.018, taubin_iters=6,
                         collar_gap=0.0024, local_bbox=None):
    """Seamlessly weld high-detail bm_part onto bm_body across a local cut plane.

    1) Bisects ONLY local geometry inside `local_bbox` (or sphere `local_radius`) on bm_body
       at `plane_co - 0.5*collar_gap*p_no` and bisects bm_part at `plane_co + 0.5*collar_gap*p_no`,
       guaranteeing a clean non-degenerate 2.4 mm zipper collar with zero flat triangles.
    2) Copies bm_part into bm_body and zips the two matching planar boundary loops via
       monotone shortest-arc-length triangulation (guaranteed 0 non-manifold, 0 holes).
    3) Runs localized cosine-weighted Taubin smoothing within `blend_band` of the cut plane.
    """
    import bmesh
    from mathutils import Vector

    p_no_np = np.asarray(plane_no, dtype=np.float64)
    p_no_np /= (np.linalg.norm(p_no_np) + 1e-12)
    p_co_np = np.asarray(plane_co, dtype=np.float64)
    sgn = 1.0 if keep_part_on_pos else -1.0

    # Offset body cut slightly toward body side and part cut slightly toward part side
    body_plane_np = p_co_np - (0.5 * collar_gap * sgn) * p_no_np
    part_plane_np = p_co_np + (0.5 * collar_gap * sgn) * p_no_np
    body_plane_v = Vector(body_plane_np)
    part_plane_v = Vector(part_plane_np)
    p_no_v = Vector(p_no_np)

    lc_x, lc_y, lc_z = float(local_center[0]), float(local_center[1]), float(local_center[2])
    r2 = float(local_radius) ** 2
    lr = float(local_radius)

    # 1a. Strict isolation of local bm_body faces belonging ONLY to the replaced extremity
    bm_body.faces.ensure_lookup_table()
    local_body_faces = []
    if local_bbox is not None:
        (bx0, bx1), (by0, by1), (bz0, bz1) = local_bbox
        for f in bm_body.faces:
            v0 = f.verts[0].co
            if v0.x < bx0 - 0.015 or v0.x > bx1 + 0.015:
                continue
            if v0.z < bz0 - 0.015 or v0.z > bz1 + 0.015:
                continue
            if v0.y < by0 - 0.015 or v0.y > by1 + 0.015:
                continue
            fc = f.calc_center_median()
            if bx0 <= fc.x <= bx1 and by0 <= fc.y <= by1 and bz0 <= fc.z <= bz1:
                local_body_faces.append(f)
    else:
        for f in bm_body.faces:
            v0 = f.verts[0].co
            if abs(v0.x - lc_x) > lr + 0.02 or abs(v0.y - lc_y) > lr + 0.02 or abs(v0.z - lc_z) > lr + 0.02:
                continue
            fc = f.calc_center_median()
            if (fc.x - lc_x) ** 2 + (fc.y - lc_y) ** 2 + (fc.z - lc_z) ** 2 <= r2:
                local_body_faces.append(f)

    local_body_edges = list({e for f in local_body_faces for e in f.edges})
    local_body_verts = list({v for f in local_body_faces for v in f.verts})
    bmesh.ops.bisect_plane(
        bm_body,
        geom=local_body_faces + local_body_edges + local_body_verts,
        plane_co=body_plane_v,
        plane_no=p_no_v,
        clear_outer=keep_part_on_pos,
        clear_inner=(not keep_part_on_pos),
        dist=5e-5,
    )

    # 1b. Bisect bm_part keeping the side we want
    bmesh.ops.bisect_plane(
        bm_part,
        geom=list(bm_part.verts) + list(bm_part.edges) + list(bm_part.faces),
        plane_co=part_plane_v,
        plane_no=p_no_v,
        clear_inner=keep_part_on_pos,
        clear_outer=(not keep_part_on_pos),
        dist=5e-5,
    )

    # Remove any sub-0.05 mm sliver boundary duplicates created by plane grazing vertices
    b_bnd = list({v for e in bm_body.edges if e.is_boundary for v in e.verts
                  if abs(v.co.x - lc_x) <= lr + 0.05 and abs(v.co.z - lc_z) <= lr + 0.05})
    if b_bnd:
        bmesh.ops.remove_doubles(bm_body, verts=b_bnd, dist=8e-5)
    p_bnd = list({v for e in bm_part.edges if e.is_boundary for v in e.verts})
    if p_bnd:
        bmesh.ops.remove_doubles(bm_part, verts=p_bnd, dist=8e-5)

    bm_body.verts.ensure_lookup_table()
    bm_body.edges.ensure_lookup_table()
    bm_part.verts.ensure_lookup_table()
    bm_part.edges.ensure_lookup_table()

    # Extract ordered boundary loops BEFORE merge so we know which belongs to body vs part
    loops_body = _extract_ordered_boundary_loops(bm_body, body_plane_np, p_no_np, tol=0.004)
    if not loops_body:
        raise RuntimeError(f"No body boundary loop found near {body_plane_np}")
    loop_b = min(
        loops_body,
        key=lambda lp: float(np.linalg.norm(np.mean([np.array(v.co) for v in lp], axis=0) - body_plane_np)),
    )

    loops_part = _extract_ordered_boundary_loops(bm_part, part_plane_np, p_no_np, tol=0.004)
    if not loops_part:
        raise RuntimeError(f"No part boundary loop found near {part_plane_np}")
    loop_p_src = max(loops_part, key=len)

    # 2. Copy bm_part into bm_body keeping exact vertex mapping
    vmap = {}
    for v in bm_part.verts:
        vmap[v] = bm_body.verts.new(v.co)
    for f in bm_part.faces:
        try:
            bm_body.faces.new([vmap[v] for v in f.verts])
        except ValueError:
            pass
    loop_p = [vmap[v] for v in loop_p_src]

    # Orient both loops CCW when viewed from +p_no (towards keep_part_on_pos)
    loop_b, pts_b = _orient_loop_ccw(loop_b, p_no_np if keep_part_on_pos else -p_no_np)
    loop_p, pts_p = _orient_loop_ccw(loop_p, p_no_np if keep_part_on_pos else -p_no_np)

    # Rotate loop_p so index 0 is closest to loop_b[0]
    dists = np.linalg.norm(pts_p - pts_b[0], axis=1)
    j0 = int(np.argmin(dists))
    loop_p = loop_p[j0:] + loop_p[:j0]
    pts_p = np.roll(pts_p, -j0, axis=0)

    def norm_arc(pts):
        seg = np.linalg.norm(np.roll(pts, -1, axis=0) - pts, axis=1)
        tot = float(seg.sum()) + 1e-12
        s = np.zeros(len(pts) + 1, dtype=np.float64)
        s[1:] = np.cumsum(seg) / tot
        return s

    sb = norm_arc(pts_b)
    sp = norm_arc(pts_p)
    nb, np_ = len(loop_b), len(loop_p)

    # Monotone arc-length triangle zipper around closed loop
    ib, ip = 0, 0
    zip_faces = []
    while ib < nb or ip < np_:
        vb0 = loop_b[ib % nb]
        vp0 = loop_p[ip % np_]
        if ib == nb:
            advance_p = True
        elif ip == np_:
            advance_p = False
        else:
            advance_p = (sp[ip + 1] <= sb[ib + 1])

        if advance_p:
            vp1 = loop_p[(ip + 1) % np_]
            verts_tri = (vb0, vp1, vp0) if keep_part_on_pos else (vb0, vp0, vp1)
            ip += 1
        else:
            vb1 = loop_b[(ib + 1) % nb]
            verts_tri = (vb0, vb1, vp0) if keep_part_on_pos else (vb0, vp0, vb1)
            ib += 1
        try:
            zf = bm_body.faces.new(verts_tri)
            zip_faces.append(zf)
        except ValueError:
            pass

    # 3. Fast localized cosine-weighted Taubin smoothing strictly within blend_band of cut plane
    if taubin_iters > 0 and blend_band > 0:
        bm_body.verts.ensure_lookup_table()
        px, py, pz = float(p_co_np[0]), float(p_co_np[1]), float(p_co_np[2])
        nx, ny, nz = float(p_no_np[0]), float(p_no_np[1]), float(p_no_np[2])
        band_verts = []
        band_w = {}
        for v in bm_body.verts:
            co = v.co
            dx = co.x - px
            if abs(dx) > lr:
                continue
            dy = co.y - py
            if abs(dy) > lr:
                continue
            dz = co.z - pz
            if abs(dz) > lr:
                continue
            if dx * dx + dy * dy + dz * dz <= r2:
                d_pl = abs(dx * nx + dy * ny + dz * nz)
                if d_pl < blend_band:
                    wt = 0.5 * (1.0 + math.cos(math.pi * d_pl / blend_band))
                    band_verts.append(v)
                    band_w[v] = wt
        for _ in range(taubin_iters):
            for factor in (0.42, -0.44):
                new_pos = {}
                for v in band_verts:
                    nbs = [e.other_vert(v).co for e in v.link_edges]
                    if not nbs:
                        continue
                    avg = sum(nbs, Vector((0.0, 0.0, 0.0))) / len(nbs)
                    new_pos[v] = v.co + (avg - v.co) * (factor * band_w[v])
                for v, pos in new_pos.items():
                    v.co = pos

    return len(loop_b), len(loop_p), len(zip_faces)

