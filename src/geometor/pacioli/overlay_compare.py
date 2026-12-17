"""3D-to-drawing perspective calibration, overlay SVG generation, and proof sheets for Leonardo's polyhedra."""

from __future__ import annotations

import argparse
import json
import math
import xml.etree.ElementTree as ET
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
from geometor.polyhedra import Solid3D, build_catalog_solid, elevate
from PIL import Image, ImageDraw, ImageFilter

from geometor.pacioli.polyhedra_3d import (
    Plate3DSpec,
    _plate_specs,
    build_dome_72_solid,
    build_regular_prism,
    build_regular_pyramid,
    build_scalene_triangular_pyramid,
)

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)

PILOT_PLATES: tuple[int, ...] = (1, 2, 7, 8, 15, 16, 21, 22, 27, 28, 35, 36)
PLATONIC_PLATES: frozenset[int] = frozenset({1, 2, 7, 8, 15, 16, 21, 22, 27, 28})
ARCHIMEDEAN_PLATES: frozenset[int] = frozenset({3, 4, 9, 10, 17, 18, 23, 24, 29, 30, 35, 36})
ELEVATED_PLATES: frozenset[int] = frozenset({5, 6, 11, 12, 13, 14, 19, 20, 25, 26, 31, 32, 33, 34, 37, 38})


@dataclass
class CameraPose:
    """Pinhole perspective camera pose registering a 3D solid onto a drawing image."""

    yaw_deg: float = 32.0
    pitch_deg: float = 22.0
    roll_deg: float = 0.0
    camera_dist: float = 5.2
    focal_length: float = 4.4
    cx_norm: float = 0.50
    cy_norm: float = 0.62
    scale_norm: float = 0.25
    shift_x: float = 0.0
    shift_y: float = 0.0
    aperture: float = 0.60
    shell: float = 0.80

    def to_dict(self) -> dict[str, float]:
        """Serialize pose fields rounded to clean precision."""
        return {
            "yaw_deg": round(float(self.yaw_deg), 3),
            "pitch_deg": round(float(self.pitch_deg), 3),
            "roll_deg": round(float(self.roll_deg), 3),
            "camera_dist": round(float(self.camera_dist), 3),
            "focal_length": round(float(self.focal_length), 3),
            "cx_norm": round(float(self.cx_norm), 5),
            "cy_norm": round(float(self.cy_norm), 5),
            "scale_norm": round(float(self.scale_norm), 5),
            "shift_x": round(float(self.shift_x), 4),
            "shift_y": round(float(self.shift_y), 4),
            "aperture": round(float(self.aperture), 4),
            "shell": round(float(self.shell), 4),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CameraPose:
        """Deserialize pose from a JSON mapping."""
        return cls(
            yaw_deg=float(data.get("yaw_deg", 32.0)),
            pitch_deg=float(data.get("pitch_deg", 22.0)),
            roll_deg=float(data.get("roll_deg", 0.0)),
            camera_dist=float(data.get("camera_dist", 5.2)),
            focal_length=float(data.get("focal_length", 4.4)),
            cx_norm=float(data.get("cx_norm", 0.50)),
            cy_norm=float(data.get("cy_norm", 0.62)),
            scale_norm=float(data.get("scale_norm", 0.25)),
            shift_x=float(data.get("shift_x", 0.0)),
            shift_y=float(data.get("shift_y", 0.0)),
            aperture=float(data.get("aperture", 0.60)),
            shell=float(data.get("shell", 0.80)),
        )


@dataclass(frozen=True)
class AlignmentMetrics:
    """Quantitative registration metrics between projected model edges and drawing ink."""

    chamfer_px: float
    chamfer_model_to_draw_px: float
    chamfer_draw_to_model_px: float
    edge_overlap: float
    edge_overlap_4px: float

    def to_dict(self) -> dict[str, float]:
        """Serialize metrics rounded for JSON manifest storage."""
        return {k: round(float(v), 4) for k, v in asdict(self).items()}


@dataclass(frozen=True)
class SolidMesh:
    """Precomputed float64 mesh representation of a Solid3D for fast camera projection."""

    verts_norm: np.ndarray
    faces: tuple[tuple[int, ...], ...]
    face_roles: tuple[str, ...]
    face_normals: np.ndarray
    face_centroids: np.ndarray
    edges: np.ndarray
    edge_faces: tuple[tuple[int, ...], ...]
    mode: str


@dataclass(frozen=True)
class ProjectedMesh:
    """2D perspective projection of a SolidMesh with HLR front/back edge separation."""

    screen_xy: np.ndarray
    verts_depth: np.ndarray
    front_edges: np.ndarray
    back_edges: np.ndarray
    visible_faces: list[tuple[float, int, str, float, np.ndarray]]


@dataclass(frozen=True)
class InkEvidence:
    """Extracted ruled ink contours and Euclidean distance field from a manuscript page."""

    width_px: int
    height_px: int
    downsample: int
    ink_mask: np.ndarray
    ink_pts_full: np.ndarray
    dist_map_full: np.ndarray


def plate_category(plate_num: int) -> str:
    """Return high-level geometric family tag for a polyhedron plate number."""
    if plate_num in PLATONIC_PLATES:
        return "platonic"
    if plate_num in ARCHIMEDEAN_PLATES:
        return "archimedean"
    if plate_num in ELEVATED_PLATES:
        return "elevated"
    return "prism_pyramid"


def build_base_solid_for_spec(spec: Plate3DSpec) -> Solid3D:
    """Build the unvacuated exact symbolic Solid3D for a plate specification."""
    if spec.catalog_slug is not None:
        return build_catalog_solid(spec.catalog_slug)
    if spec.local_kind == "elev-rhombicuboctahedron":
        return elevate(build_catalog_solid("rhombicuboctahedron"))
    if spec.local_kind == "dome-72":
        return build_dome_72_solid(meridians=12, bands=6)
    if spec.local_kind == "prism-3":
        return build_regular_prism(3)
    if spec.local_kind == "pyramid-3":
        return build_regular_pyramid(3)
    if spec.local_kind == "prism-4":
        return build_regular_prism(4)
    if spec.local_kind == "prism-5":
        return build_regular_prism(5)
    if spec.local_kind == "prism-6":
        return build_regular_prism(6)
    if spec.local_kind == "scalene-pyramid":
        return build_scalene_triangular_pyramid()
    if spec.local_kind == "cylinder-20":
        return build_regular_prism(20)
    if spec.local_kind == "cone-20":
        return build_regular_pyramid(20)
    if spec.local_kind == "sphere-96":
        return build_dome_72_solid(meridians=16, bands=6)
    raise ValueError(f"Unknown polyhedron spec for plate_{spec.plate_num:02d}")


def solid_to_mesh(solid: Solid3D, mode: str) -> SolidMesh:
    """Convert an exact Solid3D into a normalized unit-radius float64 SolidMesh."""
    verts = np.array(
        [[float(v.x.evalf()), float(v.y.evalf()), float(v.z.evalf())] for v in solid.vertices],
        dtype=np.float64,
    )
    center = verts.mean(axis=0)
    centered = verts - center
    max_r = float(np.max(np.linalg.norm(centered, axis=1)))
    if max_r <= 1e-9:
        max_r = 1.0
    verts_norm = centered / max_r

    faces = tuple(tuple(int(i) for i in f) for f in solid.faces)
    roles = (
        tuple(solid.face_roles)
        if solid.face_roles and len(solid.face_roles) == len(faces)
        else ("base",) * len(faces)
    )

    normals = np.zeros((len(faces), 3), dtype=np.float64)
    centroids = np.zeros((len(faces), 3), dtype=np.float64)
    edge_map: dict[tuple[int, int], list[int]] = {}

    for fi, f in enumerate(faces):
        pts = verts_norm[list(f)]
        centroids[fi] = pts.mean(axis=0)
        p_next = np.roll(pts, -1, axis=0)
        nx = np.sum(pts[:, 1] * p_next[:, 2] - pts[:, 2] * p_next[:, 1])
        ny = np.sum(pts[:, 2] * p_next[:, 0] - pts[:, 0] * p_next[:, 2])
        nz = np.sum(pts[:, 0] * p_next[:, 1] - pts[:, 1] * p_next[:, 0])
        normals[fi] = (nx, ny, nz)
        k = len(f)
        for i in range(k):
            u, v = f[i], f[(i + 1) % k]
            key = (u, v) if u < v else (v, u)
            edge_map.setdefault(key, []).append(fi)

    edges = np.array(sorted(edge_map.keys()), dtype=np.int32)
    edge_faces = tuple(tuple(edge_map[(int(u), int(v))]) for u, v in edges)
    return SolidMesh(
        verts_norm=verts_norm,
        faces=faces,
        face_roles=roles,
        face_normals=normals,
        face_centroids=centroids,
        edges=edges,
        edge_faces=edge_faces,
        mode=mode,
    )


def vacuate_base_mesh(base_solid: Solid3D, aperture: float, shell: float) -> SolidMesh:
    """Fast numeric float64 equivalent of ``geometor.polyhedra.vacuate`` for calibration."""
    verts_raw = np.array(
        [[float(v.x.evalf()), float(v.y.evalf()), float(v.z.evalf())] for v in base_solid.vertices],
        dtype=np.float64,
    )
    n_orig = len(verts_raw)
    all_verts: list[np.ndarray] = [verts_raw, verts_raw * shell]

    faces: list[tuple[int, ...]] = []
    roles: list[str] = []
    v_idx = 2 * n_orig

    for f in base_solid.faces:
        k = len(f)
        f_pts = verts_raw[list(f)]
        c_f = f_pts.mean(axis=0)
        w_pts = c_f + aperture * (f_pts - c_f)
        iw_pts = w_pts * shell
        pair_pts = np.empty((2 * k, 3), dtype=np.float64)
        pair_pts[0::2] = w_pts
        pair_pts[1::2] = iw_pts
        all_verts.append(pair_pts)

        w_ids = [v_idx + 2 * m for m in range(k)]
        iw_ids = [v_idx + 2 * m + 1 for m in range(k)]
        v_idx += 2 * k

        for m in range(k):
            m_next = (m + 1) % k
            faces.append((f[m], f[m_next], w_ids[m_next], w_ids[m]))
            roles.append("outer_frame")
            faces.append((n_orig + f[m_next], n_orig + f[m], iw_ids[m], iw_ids[m_next]))
            roles.append("inner_frame")
            faces.append((w_ids[m], w_ids[m_next], iw_ids[m_next], iw_ids[m]))
            roles.append("window_reveal")

    verts = np.vstack(all_verts)
    center = verts.mean(axis=0)
    centered = verts - center
    max_r = float(np.max(np.linalg.norm(centered, axis=1)))
    if max_r <= 1e-9:
        max_r = 1.0
    verts_norm = centered / max_r

    normals = np.zeros((len(faces), 3), dtype=np.float64)
    centroids = np.zeros((len(faces), 3), dtype=np.float64)
    edge_map: dict[tuple[int, int], list[int]] = {}
    for fi, f in enumerate(faces):
        pts = verts_norm[list(f)]
        centroids[fi] = pts.mean(axis=0)
        p_next = np.roll(pts, -1, axis=0)
        normals[fi, 0] = np.sum(pts[:, 1] * p_next[:, 2] - pts[:, 2] * p_next[:, 1])
        normals[fi, 1] = np.sum(pts[:, 2] * p_next[:, 0] - pts[:, 0] * p_next[:, 2])
        normals[fi, 2] = np.sum(pts[:, 0] * p_next[:, 1] - pts[:, 1] * p_next[:, 0])
        k = len(f)
        for i in range(k):
            u, v = f[i], f[(i + 1) % k]
            key = (u, v) if u < v else (v, u)
            edge_map.setdefault(key, []).append(fi)

    edges = np.array(sorted(edge_map.keys()), dtype=np.int32)
    edge_faces = tuple(tuple(edge_map[(int(u), int(v))]) for u, v in edges)
    return SolidMesh(
        verts_norm=verts_norm,
        faces=tuple(faces),
        face_roles=tuple(roles),
        face_normals=normals,
        face_centroids=centroids,
        edges=edges,
        edge_faces=edge_faces,
        mode="vacuum",
    )


def _camera_basis(pose: CameraPose) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Compute camera position and orthonormal (right, up, forward) basis matching svg3d.py."""
    yaw = math.radians(pose.yaw_deg)
    pitch = math.radians(pose.pitch_deg)
    roll = math.radians(pose.roll_deg)

    cam_pos = np.array(
        [
            pose.camera_dist * math.cos(pitch) * math.sin(yaw),
            -pose.camera_dist * math.cos(pitch) * math.cos(yaw),
            pose.camera_dist * math.sin(pitch),
        ],
        dtype=np.float64,
    )
    forward = -cam_pos / max(float(np.linalg.norm(cam_pos)), 1e-12)
    world_up = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    if abs(float(np.dot(forward, world_up))) > 0.99:
        world_up = np.array([0.0, 1.0, 0.0], dtype=np.float64)

    right = np.cross(forward, world_up)
    right /= max(float(np.linalg.norm(right)), 1e-12)
    up = np.cross(right, forward)

    cr, sr = math.cos(roll), math.sin(roll)
    right_r = cr * right + sr * up
    up_r = -sr * right + cr * up
    return cam_pos, right_r, up_r, forward


def project_points_3d(
    pts_3d: np.ndarray,
    pose: CameraPose,
    width: int,
    height: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Project normalized 3D points into drawing pixel coordinates ``(N, 2)`` and depths ``(N,)``."""
    cam_pos, right_r, up_r, forward = _camera_basis(pose)
    d = pts_3d - cam_pos[None, :]
    xc = d @ right_r
    yc = d @ up_r
    zc = np.maximum(d @ forward, 0.15)

    dist = max(float(pose.camera_dist), 0.5)
    u = dist * (xc + pose.shift_x) / zc - pose.shift_x
    v = dist * (yc + pose.shift_y) / zc - pose.shift_y

    scale_px = pose.scale_norm * float(width)
    px = pose.cx_norm * float(width) + u * scale_px
    py = pose.cy_norm * float(height) - v * scale_px
    return np.column_stack([px, py]), zc


def _build_vacuum_zbuffer(
    screen_xy: np.ndarray,
    verts_depth: np.ndarray,
    faces: tuple[tuple[int, ...], ...],
    face_visible: np.ndarray,
    width: int,
    height: int,
    z_ds: int = 4,
) -> np.ndarray:
    """Rasterize a fast coarse depth buffer for hollow polyhedron hidden-line removal."""
    zw = max(1, width // z_ds)
    zh = max(1, height // z_ds)
    zbuf = np.full((zh, zw), 1e9, dtype=np.float32)

    sx = screen_xy[:, 0] / float(z_ds)
    sy = screen_xy[:, 1] / float(z_ds)

    tri_idx: list[tuple[int, int, int]] = []
    for fi, vis in enumerate(face_visible):
        if not vis:
            continue
        f = faces[fi]
        v0 = f[0]
        for i in range(1, len(f) - 1):
            tri_idx.append((v0, f[i], f[i + 1]))

    if not tri_idx:
        return zbuf

    t_arr = np.asarray(tri_idx, dtype=np.int32)
    px = sx[t_arr]
    py = sy[t_arr]
    pd = verts_depth[t_arr]

    area2 = (px[:, 1] - px[:, 0]) * (py[:, 2] - py[:, 0]) - (px[:, 2] - px[:, 0]) * (py[:, 1] - py[:, 0])
    ix0 = np.floor(px.min(axis=1)).astype(np.int32)
    ix1 = np.ceil(px.max(axis=1)).astype(np.int32)
    iy0 = np.floor(py.min(axis=1)).astype(np.int32)
    iy1 = np.ceil(py.max(axis=1)).astype(np.int32)
    keep = (np.abs(area2) >= 0.25) & (ix1 >= 0) & (ix0 < zw) & (iy1 >= 0) & (iy0 < zh)
    if not np.any(keep):
        return zbuf

    px_k, py_k, pd_k, area_k = px[keep], py[keep], pd[keep], area2[keep]
    ix0_k = np.maximum(0, ix0[keep])
    ix1_k = np.minimum(zw - 1, ix1[keep])
    iy0_k = np.maximum(0, iy0[keep])
    iy1_k = np.minimum(zh - 1, iy1[keep])

    for i in range(len(px_k)):
        x0, x1, y0, y1 = int(ix0_k[i]), int(ix1_k[i]), int(iy0_k[i]), int(iy1_k[i])
        if x1 < x0 or y1 < y0:
            continue
        ax, bx, cx = float(px_k[i, 0]), float(px_k[i, 1]), float(px_k[i, 2])
        ay, by, cy = float(py_k[i, 0]), float(py_k[i, 1]), float(py_k[i, 2])
        da, db, dc = float(pd_k[i, 0]), float(pd_k[i, 1]), float(pd_k[i, 2])
        inv_a = 1.0 / float(area_k[i])
        gx = np.arange(x0, x1 + 1, dtype=np.float32)[None, :] + 0.5
        gy = np.arange(y0, y1 + 1, dtype=np.float32)[:, None] + 0.5
        w0 = ((bx - gx) * (cy - gy) - (cx - gx) * (by - gy)) * inv_a
        w1 = ((cx - gx) * (ay - gy) - (ax - gx) * (cy - gy)) * inv_a
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        if np.any(inside):
            dz = w0 * da + w1 * db + w2 * dc
            sub = zbuf[y0 : y1 + 1, x0 : x1 + 1]
            sub[inside] = np.minimum(sub[inside], dz[inside])

    padded = np.pad(zbuf, 1, mode="edge")
    return np.minimum.reduce(
        [
            padded[:-2, :-2],
            padded[:-2, 1:-1],
            padded[:-2, 2:],
            padded[1:-1, :-2],
            padded[1:-1, 1:-1],
            padded[1:-1, 2:],
            padded[2:, :-2],
            padded[2:, 1:-1],
            padded[2:, 2:],
        ]
    )


def project_mesh(
    mesh: SolidMesh,
    pose: CameraPose,
    width: int,
    height: int,
    *,
    use_hlr: bool = True,
    z_ds: int = 4,
) -> ProjectedMesh:
    """Project a SolidMesh to 2D with visible faces and HLR front/back edges."""
    cam_pos, right_r, up_r, forward = _camera_basis(pose)
    screen_xy, verts_depth = project_points_3d(mesh.verts_norm, pose, width, height)

    v_to_cam = cam_pos[None, :] - mesh.face_centroids
    dots = np.sum(mesh.face_normals * v_to_cam, axis=1)
    face_visible = dots > 1e-9
    face_dists = np.linalg.norm(v_to_cam, axis=1)

    l_cam = np.array([-0.45, 0.55, 0.70], dtype=np.float64)
    l_cam /= np.linalg.norm(l_cam)
    l_dir = l_cam[0] * right_r + l_cam[1] * up_r + l_cam[2] * forward
    l_dir /= max(float(np.linalg.norm(l_dir)), 1e-12)

    norms = np.linalg.norm(mesh.face_normals, axis=1, keepdims=True)
    n_unit = mesh.face_normals / np.maximum(norms, 1e-12)
    face_light = 0.38 + 0.62 * np.maximum(0.0, n_unit @ l_dir)

    visible_faces: list[tuple[float, int, str, float, np.ndarray]] = []
    for fi in np.flatnonzero(face_visible):
        idx_list = list(mesh.faces[int(fi)])
        visible_faces.append(
            (
                float(face_dists[fi]),
                int(fi),
                mesh.face_roles[int(fi)],
                float(face_light[fi]),
                screen_xy[idx_list],
            )
        )
    visible_faces.sort(key=lambda item: item[0], reverse=True)

    front_mask = np.zeros(len(mesh.edges), dtype=bool)
    for ei, adj in enumerate(mesh.edge_faces):
        if any(bool(face_visible[fi]) for fi in adj):
            front_mask[ei] = True

    if mesh.mode == "vacuum" and use_hlr and np.any(front_mask):
        zbuf = _build_vacuum_zbuffer(screen_xy, verts_depth, mesh.faces, face_visible, width, height, z_ds=z_ds)
        zh, zw = zbuf.shape
        cand_edges = mesh.edges[front_mask]
        p0 = screen_xy[cand_edges[:, 0]] / float(z_ds)
        p1 = screen_xy[cand_edges[:, 1]] / float(z_ds)
        d0 = verts_depth[cand_edges[:, 0]]
        d1 = verts_depth[cand_edges[:, 1]]
        hits = np.zeros(len(cand_edges), dtype=np.int32)
        for t in (0.15, 0.32, 0.50, 0.68, 0.85):
            pt = p0 + t * (p1 - p0)
            dt = d0 + t * (d1 - d0)
            ix = np.clip(np.round(pt[:, 0]).astype(np.int32), 0, zw - 1)
            iy = np.clip(np.round(pt[:, 1]).astype(np.int32), 0, zh - 1)
            hits += (dt <= zbuf[iy, ix] + 0.045).astype(np.int32)
        front_indices = np.flatnonzero(front_mask)
        occluded = hits < 2
        front_mask[front_indices[occluded]] = False

    front_edges = screen_xy[mesh.edges[front_mask]] if np.any(front_mask) else np.zeros((0, 2, 2), dtype=np.float64)
    back_mask = ~front_mask
    back_edges = screen_xy[mesh.edges[back_mask]] if np.any(back_mask) else np.zeros((0, 2, 2), dtype=np.float64)

    return ProjectedMesh(
        screen_xy=screen_xy,
        verts_depth=verts_depth,
        front_edges=front_edges,
        back_edges=back_edges,
        visible_faces=visible_faces,
    )


def jfa_distance_transform(mask: np.ndarray) -> np.ndarray:
    """Compute exact-style 2D Euclidean distance transform using Jump Flooding in pure NumPy."""
    h, w = mask.shape
    inf = float(h * h + w * w + 10)
    yy, xx = np.mgrid[0:h, 0:w]
    seed_x = np.where(mask, xx, -100000).astype(np.int32)
    seed_y = np.where(mask, yy, -100000).astype(np.int32)
    best_d2 = np.where(mask, 0.0, inf).astype(np.float32)

    max_dim = max(h, w)
    step = 1
    while step < max_dim:
        step *= 2
    step //= 2

    offsets = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    while step >= 1:
        for dy_unit, dx_unit in offsets:
            dy = dy_unit * step
            dx = dx_unit * step
            y_src_start = max(0, -dy)
            y_src_end = min(h, h - dy)
            x_src_start = max(0, -dx)
            x_src_end = min(w, w - dx)
            if y_src_start >= y_src_end or x_src_start >= x_src_end:
                continue

            y_dst_start = y_src_start + dy
            y_dst_end = y_src_end + dy
            x_dst_start = x_src_start + dx
            x_dst_end = x_src_end + dx

            cand_sx = seed_x[y_src_start:y_src_end, x_src_start:x_src_end]
            cand_sy = seed_y[y_src_start:y_src_end, x_src_start:x_src_end]
            dst_x = xx[y_dst_start:y_dst_end, x_dst_start:x_dst_end]
            dst_y = yy[y_dst_start:y_dst_end, x_dst_start:x_dst_end]

            valid = cand_sx >= 0
            d2 = (dst_x - cand_sx).astype(np.float32) ** 2 + (dst_y - cand_sy).astype(np.float32) ** 2
            cur_d2 = best_d2[y_dst_start:y_dst_end, x_dst_start:x_dst_end]
            better = valid & (d2 < cur_d2)
            if np.any(better):
                cur_d2[better] = d2[better]
                seed_x[y_dst_start:y_dst_end, x_dst_start:x_dst_end][better] = cand_sx[better]
                seed_y[y_dst_start:y_dst_end, x_dst_start:x_dst_end][better] = cand_sy[better]
        step //= 2

    return np.sqrt(np.maximum(0.0, best_d2))


def _filter_small_components(mask: np.ndarray, min_pixels: int = 18) -> np.ndarray:
    """Keep only 8-connected ink strokes with at least ``min_pixels`` pixels."""
    h, w = mask.shape
    visited = np.zeros((h, w), dtype=bool)
    out = np.zeros((h, w), dtype=bool)
    ys, xs = np.nonzero(mask)
    for start_y, start_x in zip(ys.tolist(), xs.tolist()):
        if visited[start_y, start_x]:
            continue
        stack = [(start_y, start_x)]
        visited[start_y, start_x] = True
        comp: list[tuple[int, int]] = []
        while stack:
            cy, cx = stack.pop()
            comp.append((cy, cx))
            for ny in range(max(0, cy - 1), min(h, cy + 2)):
                for nx in range(max(0, cx - 1), min(w, cx + 2)):
                    if mask[ny, nx] and not visited[ny, nx]:
                        visited[ny, nx] = True
                        stack.append((ny, nx))
        if len(comp) >= min_pixels:
            for cy, cx in comp:
                out[cy, cx] = True
    return out


def extract_drawing_ink(image_path: Path, downsample: int = 2) -> InkEvidence:
    """Extract Leonardo's ruled ink edges while masking cartouche, gloss, red cord, and mold stains."""
    with Image.open(image_path) as im:
        width_px, height_px = im.size
        rgb = im.convert("RGB")
        ds = max(1, int(downsample))
        w_ds = max(1, width_px // ds)
        h_ds = max(1, height_px // ds)
        im_ds = rgb.resize((w_ds, h_ds), Image.Resampling.BILINEAR)

    arr = np.asarray(im_ds, dtype=np.float32)
    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    # Local high-pass (black-hat) + gradient magnitude isolates sharp ruled ink lines over washes/bleed-through
    bg_img = Image.fromarray(np.clip(gray, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=3))
    bg = np.asarray(bg_img, dtype=np.float32)
    blackhat = np.maximum(0.0, bg - gray)

    g_pad = np.pad(gray, 1, mode="edge")
    gx = (g_pad[1:-1, 2:] - g_pad[1:-1, :-2]) * 0.5
    gy = (g_pad[2:, 1:-1] - g_pad[:-2, 1:-1]) * 0.5
    grad = np.hypot(gx, gy)

    # Mask out red ink (suspension cord, Roman plate numeral, Greek rubricated initial)
    red_raw = ((arr[:, :, 0] - arr[:, :, 1]) > 22.0) & ((arr[:, :, 0] - arr[:, :, 2]) > 32.0)
    red_dilated = np.asarray(
        Image.fromarray((red_raw.astype(np.uint8) * 255)).filter(ImageFilter.MaxFilter(5))
    ) > 0

    # Only mask very dark, low-chroma mold centers (never thin ink lines where blackhat >= 5)
    chroma = np.max(arr, axis=2) - np.min(arr, axis=2)
    mold_blob = (gray < 115.0) & (chroma < 15.0) & (blackhat < 5.0)

    yy, xx = np.mgrid[0:h_ds, 0:w_ds]
    roi = (
        (yy >= int(0.32 * h_ds))
        & (yy <= int(0.85 * h_ds))
        & (xx >= int(0.14 * w_ds))
        & (xx <= int(0.86 * w_ds))
        & (~red_dilated)
        & (~mold_blob)
    )
    # Require crisp gradient on moderate blackhat so soft verso bleed-through (p27) is rejected
    ink_mask = roi & ((blackhat > 7.5) | ((blackhat > 3.8) & (grad > 9.5)))
    ink_mask = _filter_small_components(ink_mask, min_pixels=14)
    if int(ink_mask.sum()) < 220:
        ink_mask = roi & ((blackhat > 4.2) | (grad > 7.0))
        ink_mask = _filter_small_components(ink_mask, min_pixels=8)

    # Keep ink within a generous padded box around the dense central drawing cluster
    iy, ix = np.nonzero(ink_mask)
    if len(iy) > 200:
        med_x = float(np.median(ix))
        med_y = float(np.median(iy))
        keep_core = (np.abs(ix - med_x) <= 0.36 * w_ds) & (np.abs(iy - med_y) <= 0.28 * h_ds)
        if int(keep_core.sum()) > 150:
            clean = np.zeros_like(ink_mask)
            clean[iy[keep_core], ix[keep_core]] = True
            ink_mask = clean
            iy, ix = np.nonzero(ink_mask)

    dist_ds = jfa_distance_transform(ink_mask)
    dist_full = dist_ds * float(ds)

    if len(iy) > 0:
        step = max(1, len(iy) // 1200)
        sel = slice(None, None, step)
        ink_pts_full = np.column_stack([(ix[sel] + 0.5) * ds, (iy[sel] + 0.5) * ds]).astype(np.float64)
    else:
        ink_pts_full = np.zeros((0, 2), dtype=np.float64)

    return InkEvidence(
        width_px=width_px,
        height_px=height_px,
        downsample=ds,
        ink_mask=ink_mask,
        ink_pts_full=ink_pts_full,
        dist_map_full=dist_full,
    )


def _sample_edge_points(edges: np.ndarray, step_px: float = 5.0) -> np.ndarray:
    """Sample points uniformly along 2D edge segments ``(K, 2, 2)``."""
    if len(edges) == 0:
        return np.zeros((0, 2), dtype=np.float64)
    p0 = edges[:, 0, :]
    p1 = edges[:, 1, :]
    lens = np.linalg.norm(p1 - p0, axis=1)
    pts_list: list[np.ndarray] = []
    for i in range(len(edges)):
        n = max(3, min(40, int(math.ceil(lens[i] / step_px)) + 1))
        t = np.linspace(0.0, 1.0, n, dtype=np.float64)[:, None]
        pts_list.append(p0[i][None, :] + t * (p1[i] - p0[i])[None, :])
    return np.vstack(pts_list)


def _point_to_segments_distance(pts: np.ndarray, segs: np.ndarray) -> np.ndarray:
    """Compute exact minimum Euclidean distance from each point ``(M, 2)`` to segments ``(K, 2, 2)``."""
    if len(pts) == 0 or len(segs) == 0:
        return np.full(len(pts), 500.0, dtype=np.float64)
    a = segs[:, 0, :]
    b = segs[:, 1, :]
    ab = b - a
    ab2 = np.sum(ab * ab, axis=1)
    safe_ab2 = np.where(ab2 > 1e-9, ab2, 1.0)

    # Chunk over points to keep peak memory tiny
    out = np.empty(len(pts), dtype=np.float64)
    chunk = 400
    for start in range(0, len(pts), chunk):
        p = pts[start : start + chunk]  # (C, 2)
        ap = p[:, None, :] - a[None, :, :]  # (C, K, 2)
        t = np.sum(ap * ab[None, :, :], axis=2) / safe_ab2[None, :]
        t = np.clip(t, 0.0, 1.0)
        proj = a[None, :, :] + t[:, :, None] * ab[None, :, :]
        d2 = np.sum((p[:, None, :] - proj) ** 2, axis=2)
        out[start : start + chunk] = np.sqrt(np.min(d2, axis=1))
    return out


def evaluate_alignment(
    mesh: SolidMesh,
    pose: CameraPose,
    evidence: InkEvidence,
    *,
    use_hlr: bool = True,
    z_ds: int = 4,
) -> AlignmentMetrics:
    """Evaluate quantitative Chamfer distance and edge overlap for ``pose``."""
    proj = project_mesh(mesh, pose, evidence.width_px, evidence.height_px, use_hlr=use_hlr, z_ds=z_ds)
    edges = proj.front_edges
    if len(edges) == 0:
        return AlignmentMetrics(999.0, 999.0, 999.0, 0.0, 0.0)

    sample_pts = _sample_edge_points(edges, step_px=6.0)
    ds = evidence.downsample
    h_ds, w_ds = evidence.dist_map_full.shape
    ix = np.clip((sample_pts[:, 0] / ds).astype(np.int32), 0, w_ds - 1)
    iy = np.clip((sample_pts[:, 1] / ds).astype(np.int32), 0, h_ds - 1)
    d_m2d = evidence.dist_map_full[iy, ix].astype(np.float64)

    # Penalize points projecting outside image bounds
    oob = (
        np.maximum(0.0, -sample_pts[:, 0])
        + np.maximum(0.0, sample_pts[:, 0] - evidence.width_px)
        + np.maximum(0.0, -sample_pts[:, 1])
        + np.maximum(0.0, sample_pts[:, 1] - evidence.height_px)
    )
    d_m2d = d_m2d + oob

    d_d2m = _point_to_segments_distance(evidence.ink_pts_full, edges)

    # Trimmed/clipped mean ignores residual isolated foxing flecks far from the drawing
    m2d_mean = float(np.mean(np.minimum(d_m2d, 60.0)))
    # Keep closest 92% of ink points for d2m so isolated foxing speckles never pull pose away
    if len(d_d2m) > 20:
        d_d2m_sorted = np.sort(d_d2m)
        n_keep = max(10, int(0.92 * len(d_d2m_sorted)))
        d2m_mean = float(np.mean(np.minimum(d_d2m_sorted[:n_keep], 60.0)))
    else:
        d2m_mean = float(np.mean(np.minimum(d_d2m, 60.0)))

    chamfer = 0.45 * m2d_mean + 0.55 * d2m_mean
    overlap_6 = float(np.mean(d_m2d <= 6.0))
    overlap_4 = float(np.mean(d_m2d <= 4.0))
    return AlignmentMetrics(
        chamfer_px=chamfer,
        chamfer_model_to_draw_px=m2d_mean,
        chamfer_draw_to_model_px=d2m_mean,
        edge_overlap=overlap_6,
        edge_overlap_4px=overlap_4,
    )


def _nelder_mead(
    fn: Callable[[np.ndarray], float],
    x0: np.ndarray,
    steps: np.ndarray,
    *,
    max_iter: int = 160,
    tol: float = 1e-3,
) -> tuple[np.ndarray, float]:
    """Derivative-free Nelder-Mead simplex optimizer in pure NumPy."""
    n = len(x0)
    simplex = np.tile(x0, (n + 1, 1))
    for i in range(n):
        simplex[i + 1, i] += steps[i]
    vals = np.array([fn(simplex[i]) for i in range(n + 1)], dtype=np.float64)

    for _ in range(max_iter):
        order = np.argsort(vals)
        simplex = simplex[order]
        vals = vals[order]
        if float(vals[-1] - vals[0]) < tol and float(np.max(np.abs(simplex[1:] - simplex[0]))) < tol:
            break

        centroid = np.mean(simplex[:-1], axis=0)
        xr = centroid + 1.0 * (centroid - simplex[-1])
        vr = fn(xr)
        if vals[0] <= vr < vals[-2]:
            simplex[-1], vals[-1] = xr, vr
            continue
        if vr < vals[0]:
            xe = centroid + 2.0 * (xr - centroid)
            ve = fn(xe)
            if ve < vr:
                simplex[-1], vals[-1] = xe, ve
            else:
                simplex[-1], vals[-1] = xr, vr
            continue

        # Contraction
        if vr < vals[-1]:
            xc = centroid + 0.5 * (xr - centroid)
            vc = fn(xc)
            if vc <= vr:
                simplex[-1], vals[-1] = xc, vc
                continue
        else:
            xc = centroid + 0.5 * (simplex[-1] - centroid)
            vc = fn(xc)
            if vc < vals[-1]:
                simplex[-1], vals[-1] = xc, vc
                continue

        # Shrink
        for i in range(1, n + 1):
            simplex[i] = simplex[0] + 0.5 * (simplex[i] - simplex[0])
            vals[i] = fn(simplex[i])

    best_idx = int(np.argmin(vals))
    return simplex[best_idx], float(vals[best_idx])


def _initial_pilot_candidates(plate_num: int, evidence: InkEvidence) -> list[CameraPose]:
    """Return visually grounded multi-start camera poses for the 12 pilot plates."""
    iy, ix = np.nonzero(evidence.ink_mask)
    if len(iy) > 0:
        cx_est = float(np.mean(ix) * evidence.downsample / evidence.width_px)
        cy_est = float(np.mean(iy) * evidence.downsample / evidence.height_px)
        span_x = float((np.percentile(ix, 98) - np.percentile(ix, 2)) * evidence.downsample / evidence.width_px)
        scale_est = max(0.18, min(0.36, 0.52 * span_x))
    else:
        cx_est, cy_est, scale_est = 0.50, 0.61, 0.25

    def _p(
        yaw: float,
        pitch: float,
        roll: float,
        dist: float = 5.2,
        sx: float = 0.0,
        sy: float = 0.0,
        ap: float = 0.65,
        sh: float = 0.82,
        sc: float | None = None,
        cx: float | None = None,
        cy: float | None = None,
    ) -> CameraPose:
        return CameraPose(
            yaw_deg=yaw,
            pitch_deg=pitch,
            roll_deg=roll,
            camera_dist=dist,
            focal_length=4.4,
            cx_norm=cx_est if cx is None else cx,
            cy_norm=cy_est if cy is None else cy,
            scale_norm=scale_est if sc is None else sc,
            shift_x=sx,
            shift_y=sy,
            aperture=ap,
            shell=sh,
        )

    if plate_num == 1:
        # Solid Tetrahedron: apex straight up suspended by cord, vertical-ish front edge
        return [
            _p(y, p, r, dist=d, sc=sc, cx=0.53, cy=0.67)
            for y in (-46.0, -38.0, -30.0, 45.0)
            for p in (-72.0, -64.0, -56.0)
            for r in (0.0, 8.0, 16.0)
            for d in (6.5, 9.5)
            for sc in (0.37, 0.42)
        ]
    if plate_num == 2:
        # Hollow Tetrahedron: upright equilateral triangle facing viewer, back vertex near lower center
        return [
            _p(y, p, r, dist=d, ap=ap, sh=0.82, sc=sc, cx=0.50, cy=0.68)
            for y in (42.0, 45.0, 48.0, 135.0)
            for p in (26.0, 32.0, 36.0)
            for r in (58.0, 60.0, 62.0)
            for d in (5.0, 7.0)
            for ap in (0.68, 0.74)
            for sc in (0.34, 0.38)
        ]
    if plate_num == 7:
        # Solid Cube: 1-point perspective matching Plate 08, front square right-lower, back top-left
        return [
            _p(y, p, r, dist=d, sx=sx, sy=sy, ap=0.60, sh=0.80, sc=sc, cx=cx, cy=cy)
            for y in (-1.0, 0.0)
            for p in (-1.0, 0.0)
            for r in (0.0,)
            for d in (4.8, 5.6)
            for sx in (1.45, 1.7)
            for sy in (-1.65, -1.45)
            for sc in (0.30, 0.32)
            for cx in (0.51, 0.53)
            for cy in (0.625, 0.64)
        ]
    if plate_num == 8:
        # Hollow Cube: near one-point perspective, back face shifted upper-left (shift_x > 0, shift_y < 0)
        return [
            _p(y, p, r, dist=d, sx=sx, sy=sy, ap=0.83, sh=0.86, sc=sc, cx=0.50, cy=0.62)
            for y in (-1.0, 0.0, 1.0)
            for p in (-1.0, 0.0, 1.0)
            for r in (-0.5, 0.0, 0.5)
            for d in (4.8, 5.6, 6.4)
            for sx in (1.3, 1.65)
            for sy in (-1.7, -1.4)
            for sc in (0.29, 0.32)
        ]
    if plate_num in (15, 16):
        # Octahedron: 4 equatorial vertices form trapezoid with horizontal top/bottom, front pole upper-center
        ap = 0.70 if plate_num == 16 else 0.60
        cx_v = 0.46 if plate_num == 15 else 0.47
        cy_v = 0.615 if plate_num == 15 else 0.625
        sc_vals = (0.365, 0.385) if plate_num == 15 else (0.34, 0.36)
        return [
            _p(y, p, r, dist=d, sx=0.0, sy=0.0, ap=ap, sh=0.82, sc=sc, cx=cx_v, cy=cy_v)
            for y in (42.5, 44.5, 46.5)
            for p in (56.0, 60.0, 64.0)
            for r in (-1.0, 0.0, 1.0)
            for d in (4.8, 5.8)
            for sc in sc_vals
        ]
    if plate_num in (21, 22):
        # Icosahedron: top vertex up, bottom vertex down, central inverted triangle with horizontal top edge
        ap = 0.68 if plate_num == 22 else 0.60
        return [
            _p(y, p, r, dist=d, ap=ap, sh=0.82, sc=sc, cx=0.49, cy=0.62)
            for y in (-90.0, 90.0)
            for p in (28.0, 32.0, 36.0)
            for r in (-1.5, 0.0, 1.5)
            for d in (5.5, 6.8)
            for sc in (0.28, 0.31, 0.33)
        ]
    if plate_num == 27:
        # Solid Dodecahedron: outer decagon centered at (0.455, 0.590), radius ~0.305*W
        return [
            _p(y, p, r, dist=d, ap=0.60, sh=0.80, sc=sc, cx=cx, cy=cy)
            for y in (0.0, 3.0)
            for p in (-22.0, -18.0)
            for r in (0.0, 2.0)
            for d in (5.6, 6.8)
            for sc in (0.295, 0.31)
            for cx in (0.452, 0.462)
            for cy in (0.585, 0.595)
        ]
    if plate_num == 28:
        # Hollow Dodecahedron: front pentagon horizontal top edge & vertex down, outer decagon radius ~0.315*W
        return [
            _p(y, p, r, dist=d, ap=0.75, sh=0.83, sc=sc, cx=0.505, cy=cy)
            for y in (0.0, 3.0)
            for p in (-21.0, -17.0)
            for r in (0.5, 2.5)
            for d in (5.4, 6.4)
            for sc in (0.31, 0.325)
            for cy in (0.615, 0.628)
        ]
    if plate_num in (35, 36):
        # Rhombicuboctahedron: yaw ~ +-45 deg (diagonal square front-center), upright triangle above center square
        ap = 0.68 if plate_num == 36 else 0.60
        return [
            _p(y, p, r, dist=d, ap=ap, sh=0.82, sc=sc, cx=0.52, cy=0.63)
            for y in (43.0, 45.0, 47.0, -45.0)
            for p in (22.0, 26.0, 30.0)
            for r in (-2.0, 0.0, 2.0)
            for d in (5.2, 6.5)
            for sc in (0.26, 0.28, 0.30)
        ]
    return [_p(32.0, 22.0, 0.0)]


def calibrate_plate_pose(
    spec: Plate3DSpec,
    base_solid: Solid3D,
    image_path: Path,
    *,
    seed_pose: CameraPose | None = None,
) -> tuple[CameraPose, AlignmentMetrics]:
    """Calibrate perspective camera pose for a plate against its manuscript drawing."""
    evidence = extract_drawing_ink(image_path, downsample=2)
    is_vac = spec.mode == "vacuum"

    if is_vac:
        def _build_mesh(ap: float, sh: float) -> SolidMesh:
            return vacuate_base_mesh(base_solid, ap, sh)
    else:
        fixed_mesh = solid_to_mesh(base_solid, "solidum")

        def _build_mesh(ap: float, sh: float) -> SolidMesh:
            return fixed_mesh

    candidates = _initial_pilot_candidates(spec.plate_num, evidence)
    if seed_pose is not None:
        candidates = [seed_pose, *candidates]

    allow_shift = spec.plate_num in (7, 8)

    # Coarse multi-start screen (use coarse HLR for vacuum so interior windows match accurately)
    scored: list[tuple[float, CameraPose]] = []
    for cand in candidates:
        mesh = _build_mesh(cand.aperture, cand.shell)
        m = evaluate_alignment(mesh, cand, evidence, use_hlr=is_vac, z_ds=8)
        scored.append((m.chamfer_px, cand))
    scored.sort(key=lambda item: item[0])

    top_starts = [item[1] for item in scored[:3]]
    if seed_pose is not None and seed_pose not in top_starts:
        top_starts[-1] = seed_pose
    best_pose = top_starts[0]
    best_loss = 1e9

    def _vec_to_pose(vec: np.ndarray, ref: CameraPose) -> CameraPose:
        sx = float(np.clip(vec[7], -2.2, 2.2)) if allow_shift else 0.0
        sy = float(np.clip(vec[8], -2.2, 2.2)) if allow_shift else 0.0
        return CameraPose(
            yaw_deg=float(vec[0]),
            pitch_deg=float(np.clip(vec[1], -85.0, 85.0)),
            roll_deg=float(vec[2]),
            camera_dist=float(np.clip(vec[3], 2.2, 14.0)),
            focal_length=ref.focal_length,
            cx_norm=float(np.clip(vec[4], 0.25, 0.75)),
            cy_norm=float(np.clip(vec[5], 0.35, 0.80)),
            scale_norm=float(np.clip(vec[6], 0.16, 0.48)),
            shift_x=sx,
            shift_y=sy,
            aperture=float(np.clip(vec[9], 0.48, 0.86)) if is_vac else ref.aperture,
            shell=ref.shell,
        )

    for start in top_starts:
        mesh_cache: dict[float, SolidMesh] = {}

        def _get_mesh(ap_val: float) -> SolidMesh:
            key = round(ap_val, 3)
            if key not in mesh_cache:
                mesh_cache[key] = _build_mesh(key, start.shell)
            return mesh_cache[key]

        def _obj(vec: np.ndarray) -> float:
            pose = _vec_to_pose(vec, start)
            mesh = _get_mesh(pose.aperture)
            m = evaluate_alignment(mesh, pose, evidence, use_hlr=is_vac, z_ds=8)
            reg = 0.05 * (pose.shift_x**2 + pose.shift_y**2) if allow_shift else 0.0
            return m.chamfer_px + reg

        if is_vac:
            x0 = np.array(
                [
                    start.yaw_deg,
                    start.pitch_deg,
                    start.roll_deg,
                    start.camera_dist,
                    start.cx_norm,
                    start.cy_norm,
                    start.scale_norm,
                    start.shift_x,
                    start.shift_y,
                    start.aperture,
                ],
                dtype=np.float64,
            )
            steps = np.array([3.0, 3.0, 3.0, 0.5, 0.018, 0.018, 0.022, 0.15, 0.15, 0.04], dtype=np.float64)
        else:
            x0 = np.array(
                [
                    start.yaw_deg,
                    start.pitch_deg,
                    start.roll_deg,
                    start.camera_dist,
                    start.cx_norm,
                    start.cy_norm,
                    start.scale_norm,
                    start.shift_x,
                    start.shift_y,
                ],
                dtype=np.float64,
            )
            steps = np.array([3.0, 3.0, 3.0, 0.5, 0.018, 0.018, 0.022, 0.15, 0.15], dtype=np.float64)

        x_opt, f_opt = _nelder_mead(_obj, x0, steps, max_iter=135, tol=5e-4)
        if f_opt < best_loss:
            best_loss = f_opt
            best_pose = _vec_to_pose(x_opt, start)

    # Final exact HLR evaluation
    final_mesh = _build_mesh(best_pose.aperture, best_pose.shell)
    final_metrics = evaluate_alignment(final_mesh, best_pose, evidence, use_hlr=True, z_ds=3)
    return best_pose, final_metrics


def _shade_hex(hex_code: str, intensity: float) -> str:
    """Modulate a hex fill color by directional lighting intensity."""
    clean = hex_code.lstrip("#")
    r = int(clean[0:2], 16)
    g = int(clean[2:4], 16)
    b = int(clean[4:6], 16)
    factor = 0.50 + 0.50 * intensity
    return f"#{max(0, min(255, int(r * factor))):02x}{max(0, min(255, int(g * factor))):02x}{max(0, min(255, int(b * factor))):02x}"


def render_overlay_svg(
    proj: ProjectedMesh,
    width: int,
    height: int,
    *,
    plate_num: int,
) -> str:
    """Render a 1:1 drawing-registered transparent SVG with toggleable vector layers."""
    role_colors = {
        "base": "#38bdf8",
        "outer_frame": "#38bdf8",
        "window_reveal": "#0284c7",
        "inner_frame": "#0369a1",
        "truncation": "#818cf8",
        "pyramid": "#22d3ee",
    }

    root = ET.Element(
        f"{{{SVG_NS}}}svg",
        {
            "viewBox": f"0 0 {width} {height}",
            "width": str(width),
            "height": str(height),
            "class": "euclid-graphic leonardo-overlay",
            "data-graphic-id": f"overlay_{plate_num:02d}",
            "data-coord-space": "pixel",
            "style": "background: transparent;",
        },
    )

    g_faces = ET.SubElement(root, f"{{{SVG_NS}}}g", {"id": "faces", "data-layer": "faces"})
    for _, fi, role, light, pts in proj.visible_faces:
        pts_str = " ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in pts)
        col = _shade_hex(role_colors.get(role, "#38bdf8"), light)
        ET.SubElement(
            g_faces,
            f"{{{SVG_NS}}}polygon",
            {
                "id": f"ov-face-{fi}",
                "points": pts_str,
                "fill": col,
                "fill-opacity": "0.18",
                "stroke": "none",
                "data-face-role": role,
            },
        )

    g_back = ET.SubElement(
        root,
        f"{{{SVG_NS}}}g",
        {
            "id": "back-edges",
            "data-layer": "back-edges",
            "fill": "none",
            "stroke": "#f59e0b",
            "stroke-width": "2.2",
            "stroke-dasharray": "8 6",
            "stroke-linecap": "round",
            "stroke-opacity": "0.78",
        },
    )
    if len(proj.back_edges):
        d_back = " ".join(
            f"M{seg[0,0]:.1f},{seg[0,1]:.1f}L{seg[1,0]:.1f},{seg[1,1]:.1f}" for seg in proj.back_edges
        )
        ET.SubElement(g_back, f"{{{SVG_NS}}}path", {"id": "ov-back-path", "d": d_back})

    g_front = ET.SubElement(
        root,
        f"{{{SVG_NS}}}g",
        {
            "id": "front-edges",
            "data-layer": "front-edges",
            "fill": "none",
            "stroke": "#06b6d4",
            "stroke-width": "3.0",
            "stroke-linecap": "round",
            "stroke-linejoin": "round",
            "stroke-opacity": "0.94",
        },
    )
    if len(proj.front_edges):
        d_front = " ".join(
            f"M{seg[0,0]:.1f},{seg[0,1]:.1f}L{seg[1,0]:.1f},{seg[1,1]:.1f}" for seg in proj.front_edges
        )
        ET.SubElement(g_front, f"{{{SVG_NS}}}path", {"id": "ov-front-path", "d": d_front})

    g_verts = ET.SubElement(root, f"{{{SVG_NS}}}g", {"id": "vertices", "data-layer": "vertices"})
    for vi, (px, py) in enumerate(proj.screen_xy):
        ET.SubElement(
            g_verts,
            f"{{{SVG_NS}}}circle",
            {
                "id": f"ov-v-{vi}",
                "cx": f"{px:.1f}",
                "cy": f"{py:.1f}",
                "r": "3.5",
                "fill": "#22d3ee",
                "fill-opacity": "0.85",
            },
        )

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    return ET.tostring(root, encoding="unicode") + "\n"


def render_pilot_diagnostic_tile(
    plate_num: int,
    title: str,
    image_path: Path,
    proj: ProjectedMesh,
    pose: CameraPose,
    metrics: AlignmentMetrics,
    *,
    tile_w: int = 920,
    tile_h: int = 760,
) -> Image.Image:
    """Render a dual Onion-Skin + Red-Drawing vs. Cyan-Model diagnostic tile."""
    evidence = extract_drawing_ink(image_path, downsample=2)
    with Image.open(image_path) as im:
        src_rgb = im.convert("RGB")
        src_w, src_h = src_rgb.size

    # Crop vertically around the drawing region (y 0.30..0.88) for crisp edge inspection
    crop_y0 = int(0.30 * src_h)
    crop_y1 = int(0.88 * src_h)
    crop_x0 = int(0.08 * src_w)
    crop_x1 = int(0.92 * src_w)
    crop_w = crop_x1 - crop_x0
    crop_h = crop_y1 - crop_y0

    hdr_h = 46
    pane_w = (tile_w - 18) // 2
    pane_h = tile_h - hdr_h - 12
    scale = min(pane_w / float(crop_w), pane_h / float(crop_h))
    pw = max(1, int(round(crop_w * scale)))
    ph = max(1, int(round(crop_h * scale)))

    cropped = src_rgb.crop((crop_x0, crop_y0, crop_x1, crop_y1)).resize((pw, ph), Image.Resampling.BILINEAR)

    # Left pane: Onion-Skin (lifted drawing + translucent cyan model edges & faces)
    onion = Image.new("RGBA", (pw, ph), (255, 255, 255, 255))
    onion.paste(cropped.convert("RGBA"), (0, 0))
    odraw = ImageDraw.Draw(onion, "RGBA")
    for _, _, _, _, pts in proj.visible_faces:
        poly_xy = [((p[0] - crop_x0) * scale, (p[1] - crop_y0) * scale) for p in pts]
        odraw.polygon(poly_xy, fill=(6, 182, 212, 34))
    for seg in proj.back_edges:
        odraw.line(
            [
                ((seg[0, 0] - crop_x0) * scale, (seg[0, 1] - crop_y0) * scale),
                ((seg[1, 0] - crop_x0) * scale, (seg[1, 1] - crop_y0) * scale),
            ],
            fill=(245, 158, 11, 110),
            width=1,
        )
    for seg in proj.front_edges:
        odraw.line(
            [
                ((seg[0, 0] - crop_x0) * scale, (seg[0, 1] - crop_y0) * scale),
                ((seg[1, 0] - crop_x0) * scale, (seg[1, 1] - crop_y0) * scale),
            ],
            fill=(6, 182, 212, 235),
            width=2,
        )

    # Right pane: Red-Drawing vs. Cyan-Model Edge Diagnostic
    gray_bg = np.asarray(cropped.convert("L"), dtype=np.float32)
    lifted = 255.0 - (255.0 - gray_bg) * 0.35
    diag_arr = np.stack([lifted, lifted, lifted], axis=-1).astype(np.uint8)
    diag = Image.fromarray(diag_arr).convert("RGBA")

    # Paint extracted Red drawing ink
    ink_full = Image.fromarray((evidence.ink_mask.astype(np.uint8) * 255)).resize(
        (src_w, src_h), Image.Resampling.NEAREST
    )
    ink_crop = ink_full.crop((crop_x0, crop_y0, crop_x1, crop_y1)).resize((pw, ph), Image.Resampling.NEAREST)
    ink_arr = np.asarray(ink_crop) > 80
    red_layer = np.zeros((ph, pw, 4), dtype=np.uint8)
    red_layer[ink_arr] = (225, 29, 72, 215)
    diag = Image.alpha_composite(diag, Image.fromarray(red_layer, "RGBA"))

    # Paint Cyan model edges
    cyan_overlay = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    cdraw = ImageDraw.Draw(cyan_overlay, "RGBA")
    for seg in proj.front_edges:
        cdraw.line(
            [
                ((seg[0, 0] - crop_x0) * scale, (seg[0, 1] - crop_y0) * scale),
                ((seg[1, 0] - crop_x0) * scale, (seg[1, 1] - crop_y0) * scale),
            ],
            fill=(6, 210, 240, 235),
            width=2,
        )
    diag = Image.alpha_composite(diag, cyan_overlay)

    tile = Image.new("RGB", (tile_w, tile_h), (15, 23, 42))
    tdraw = ImageDraw.Draw(tile)
    tdraw.rectangle([0, 0, tile_w, hdr_h], fill=(20, 30, 48))
    tdraw.text(
        (14, 8),
        f"Plate {plate_num:02d} — {title}   |   yaw {pose.yaw_deg:.1f}°  pitch {pose.pitch_deg:.1f}°  roll {pose.roll_deg:.1f}°  d={pose.camera_dist:.2f}",
        fill=(248, 250, 252),
    )
    tdraw.text(
        (14, 25),
        f"Chamfer: {metrics.chamfer_px:.2f} px (M->D {metrics.chamfer_model_to_draw_px:.2f} / D->M {metrics.chamfer_draw_to_model_px:.2f})   |   Overlap<=6px: {metrics.edge_overlap * 100:.1f}%   |   [LEFT] Onion-Skin   [RIGHT] Red=Ink vs Cyan=Model",
        fill=(125, 211, 252),
    )
    x_left = 6 + (pane_w - pw) // 2
    x_right = 12 + pane_w + (pane_w - pw) // 2
    y_pane = hdr_h + 6 + (pane_h - ph) // 2
    tile.paste(onion.convert("RGB"), (x_left, y_pane))
    tile.paste(diag.convert("RGB"), (x_right, y_pane))
    return tile


def load_geneva_mapping(geneva_dir: Path) -> dict[int, dict[str, Any]]:
    """Load ``geneva_1498/mapping.json`` keyed by ``plate_num``."""
    data = json.loads((geneva_dir / "mapping.json").read_text(encoding="utf-8"))
    return {int(rec["plate_num"]): rec for rec in data.get("plates", [])}


def build_pilot_and_manifest(
    repo_root: Path,
    *,
    calibrate_plates: tuple[int, ...] = PILOT_PLATES,
    reuse_existing: bool = True,
) -> dict[str, Any]:
    """Calibrate pilot plates, generate 60 overlays + ``poses.json``, and build ``proof_pilot_12.jpg``."""
    res_dir = repo_root / "resources" / "de_divina_proportione"
    geneva_dir = res_dir / "geneva_1498"
    overlays_dir = res_dir / "overlays"
    overlays_dir.mkdir(parents=True, exist_ok=True)
    poses_path = geneva_dir / "poses.json"

    existing_by_num: dict[int, dict[str, Any]] = {}
    if reuse_existing and poses_path.is_file():
        old = json.loads(poses_path.read_text(encoding="utf-8"))
        for rec in old.get("plates", []):
            existing_by_num[int(rec["plate_num"])] = rec

    mapping = load_geneva_mapping(geneva_dir)
    specs = _plate_specs()
    cal_set = set(calibrate_plates)

    # Cache base solids so solidum+vacuum pairs do not recompute heavy SymPy solids
    base_cache: dict[tuple[str | None, str | None], Solid3D] = {}
    for spec in specs:
        key = (spec.catalog_slug, spec.local_kind)
        if key not in base_cache:
            base_cache[key] = build_base_solid_for_spec(spec)

    # Calibrate vacuum pilot plates before paired solidum pilot plates so solidum can use vacuum pose as an extra seed
    calibrated_poses: dict[int, CameraPose] = {}
    calibrated_metrics: dict[int, AlignmentMetrics] = {}
    spec_by_num = {s.plate_num: s for s in specs}

    cal_order = sorted(
        cal_set,
        key=lambda n: (0 if spec_by_num[n].mode == "vacuum" else 1, n),
    )
    for pnum in cal_order:
        spec = spec_by_num[pnum]
        ms_path = geneva_dir / str(mapping[pnum]["file"])
        base_solid = base_cache[(spec.catalog_slug, spec.local_kind)]
        seed = calibrated_poses.get(pnum + 1) if (spec.mode == "solidum" and pnum in (7, 15, 21, 27, 35)) else None
        pose, metrics = calibrate_plate_pose(spec, base_solid, ms_path, seed_pose=seed)
        calibrated_poses[pnum] = pose
        calibrated_metrics[pnum] = metrics

    plate_entries: list[dict[str, Any]] = []
    pilot_tiles: list[Image.Image] = []

    for spec in specs:
        pnum = spec.plate_num
        mrec = mapping[pnum]
        ms_file = str(mrec["file"])
        ms_path = geneva_dir / ms_file
        with Image.open(ms_path) as im:
            w_px, h_px = im.size

        base_solid = base_cache[(spec.catalog_slug, spec.local_kind)]
        old_rec = existing_by_num.get(pnum)

        if pnum in calibrated_poses:
            pose = calibrated_poses[pnum]
            metrics = calibrated_metrics[pnum]
            status = "calibrated"
        elif old_rec and old_rec.get("status") == "calibrated":
            pose = CameraPose.from_dict(old_rec["camera"])
            mesh = vacuate_base_mesh(base_solid, pose.aperture, pose.shell) if spec.mode == "vacuum" else solid_to_mesh(base_solid, "solidum")
            evidence = extract_drawing_ink(ms_path, downsample=2)
            metrics = evaluate_alignment(mesh, pose, evidence, use_hlr=True)
            status = "calibrated"
        else:
            yaw = 48.0 if pnum == 48 else 32.0
            pitch = 24.0 if pnum == 48 else 22.0
            pose = CameraPose(yaw_deg=yaw, pitch_deg=pitch, roll_deg=0.0)
            mesh = vacuate_base_mesh(base_solid, pose.aperture, pose.shell) if spec.mode == "vacuum" else solid_to_mesh(base_solid, "solidum")
            evidence = extract_drawing_ink(ms_path, downsample=2)
            metrics = evaluate_alignment(mesh, pose, evidence, use_hlr=(spec.mode == "vacuum"))
            status = "baseline"

        mesh = vacuate_base_mesh(base_solid, pose.aperture, pose.shell) if spec.mode == "vacuum" else solid_to_mesh(base_solid, "solidum")
        proj = project_mesh(mesh, pose, w_px, h_px, use_hlr=(spec.mode == "vacuum"))
        svg_text = render_overlay_svg(proj, w_px, h_px, plate_num=pnum)
        overlay_name = f"overlay_{pnum:02d}.svg"
        (overlays_dir / overlay_name).write_text(svg_text, encoding="utf-8")

        if pnum in PILOT_PLATES:
            pilot_tiles.append(
                render_pilot_diagnostic_tile(
                    pnum,
                    spec.title_en,
                    ms_path,
                    proj,
                    pose,
                    metrics,
                )
            )

        plate_entries.append(
            {
                "plate_num": pnum,
                "unit": spec.catalog_slug and f"plates/polyhedra/plate_{pnum:02d}" or f"plates/polyhedra/plate_{pnum:02d}",
                "ms_file": ms_file,
                "ms_folio": str(mrec.get("ms_folio", "")),
                "ms_roman": str(mrec.get("ms_roman", "")),
                "woodcut_file": f"{spec.folio}.g1.png",
                "folio": spec.folio,
                "title_latin": spec.title_latin,
                "title_en": spec.title_en,
                "mode": spec.mode,
                "category": plate_category(pnum),
                "is_pilot": pnum in PILOT_PLATES,
                "status": status,
                "width_px": w_px,
                "height_px": h_px,
                "overlay_svg": f"overlays/{overlay_name}",
                "camera": pose.to_dict(),
                "metrics": metrics.to_dict(),
            }
        )

    manifest = {
        "schema_version": "geometor.pacioli.poses.v1",
        "source": "geneva_1498",
        "pilot_plates": list(PILOT_PLATES),
        "plates": plate_entries,
    }
    poses_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    # Assemble 3x4 diagnostic proof sheet for the 12 pilot plates
    if len(pilot_tiles) == 12:
        cols, rows = 3, 4
        tw, th = pilot_tiles[0].size
        pad = 16
        sheet_w = cols * tw + (cols + 1) * pad
        sheet_h = rows * th + (rows + 1) * pad + 56
        sheet = Image.new("RGB", (sheet_w, sheet_h), (8, 12, 22))
        sdraw = ImageDraw.Draw(sheet)
        sdraw.text(
            (pad, 18),
            "GEOMETOR x Leonardo da Vinci (Ms. l.e. 210, 1498) — 12-Plate Pilot Pose Calibration Proof Sheet (Onion-Skin & Red-Drawing vs. Cyan-Model)",
            fill=(248, 250, 252),
        )
        for idx, tile in enumerate(pilot_tiles):
            r_idx, c_idx = divmod(idx, cols)
            x = pad + c_idx * (tw + pad)
            y = 56 + pad + r_idx * (th + pad)
            sheet.paste(tile, (x, y))
        proof_path = overlays_dir / "proof_pilot_12.jpg"
        sheet.save(proof_path, quality=92)

    return manifest


def load_calibrated_poses(repo_root: Path) -> dict[int, CameraPose]:
    """Load calibrated ``CameraPose`` instances keyed by ``plate_num`` from ``poses.json``."""
    poses_path = repo_root / "resources" / "de_divina_proportione" / "geneva_1498" / "poses.json"
    if not poses_path.is_file():
        return {}
    data = json.loads(poses_path.read_text(encoding="utf-8"))
    out: dict[int, CameraPose] = {}
    for rec in data.get("plates", []):
        if rec.get("status") == "calibrated" and isinstance(rec.get("camera"), dict):
            out[int(rec["plate_num"])] = CameraPose.from_dict(rec["camera"])
    return out


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for calibrating Leonardo polyhedra poses and generating overlays."""
    parser = argparse.ArgumentParser(description="Calibrate Leonardo Ms. l.e. 210 polyhedra camera poses.")
    parser.add_argument("--repo", default=None, help="Repository root path")
    parser.add_argument("--plates", default="pilot", help="Comma-separated plate numbers or 'pilot' or 'none'")
    parser.add_argument("--no-reuse", action="store_true", help="Do not reuse previously calibrated poses")
    args = parser.parse_args(argv)

    root = Path(args.repo).resolve() if args.repo else Path(__file__).resolve().parents[3]
    if args.plates == "pilot":
        cal = PILOT_PLATES
    elif args.plates == "none":
        cal = ()
    else:
        cal = tuple(int(x.strip()) for x in args.plates.split(",") if x.strip())

    manifest = build_pilot_and_manifest(root, calibrate_plates=cal, reuse_existing=not args.no_reuse)
    cal_rows = [p for p in manifest["plates"] if p["status"] == "calibrated"]
    print(f"Plates: {len(manifest['plates'])} total, {len(cal_rows)} calibrated")
    for p in cal_rows:
        c = p["camera"]
        m = p["metrics"]
        print(
            f"  Plate {p['plate_num']:02d} ({p['title_en']:30s}): "
            f"yaw={c['yaw_deg']:6.1f} pitch={c['pitch_deg']:6.1f} roll={c['roll_deg']:6.1f} "
            f"dist={c['camera_dist']:4.2f} shift=({c['shift_x']:+.2f},{c['shift_y']:+.2f}) "
            f"chamfer={m['chamfer_px']:5.2f}px ovlp={m['edge_overlap']*100:5.1f}%"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
