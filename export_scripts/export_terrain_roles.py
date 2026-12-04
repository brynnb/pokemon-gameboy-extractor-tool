#!/usr/bin/env python3
"""Export a project-neutral overworld terrain and autotile role catalog."""

from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import sqlite3

from config import DB_PATH, TERRAIN_ROLES_PATH

TERRAIN_ROLES_SCHEMA_VERSION = 1


def _most_common_neighbor(grid, source_ids, dx, dy, *, exclude=()):
    excluded = set(exclude)
    counts = Counter()
    for (x, y), tid in grid.items():
        if tid not in source_ids:
            continue
        neighbor = grid.get((x + dx, y + dy))
        if neighbor is not None and neighbor not in excluded:
            counts[neighbor] += 1
    if not counts:
        return None
    return counts.most_common(1)[0][0]


def _most_common_shared_neighbor(grid, tid_a, da, tid_b, db, *, exclude=()):
    """Find the most common tile sitting at (a + da) AND (b + db)."""
    excluded = set(exclude)
    counts = Counter()
    for (x, y), tid in grid.items():
        if tid in excluded:
            continue
        na = grid.get((x - da[0], y - da[1]))
        nb = grid.get((x - db[0], y - db[1]))
        if na == tid_a and nb == tid_b:
            counts[tid] += 1
    if not counts:
        return None
    return counts.most_common(1)[0][0]


def build_terrain_roles_catalog(db_path: Path | str) -> dict:
    """Derive deterministic overworld bounds, autotile roles, and exposed borders."""
    conn = sqlite3.connect(str(db_path))
    try:
        cur = conn.cursor()
        tile_images = dict(
            cur.execute("SELECT id, image_path FROM tile_images").fetchall()
        )
        rows = cur.execute(
            """
            SELECT t.x, t.y, t.tile_image_id, t.collision_type,
                   t.raw_encounter_tile_id, m.name
            FROM tiles t
            JOIN maps m ON m.id = t.map_id
            WHERE t.is_overworld = 1
            """
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        return {
            "schemaVersion": TERRAIN_ROLES_SCHEMA_VERSION,
            "overworldBounds": None,
            "roles": {},
            "exposedBorders": [],
        }

    grid: dict[tuple[int, int], int] = {}
    map_by_coord: dict[tuple[int, int], str] = {}
    freq = Counter()
    collision_by_tid: dict[int, Counter] = {}
    encounter_counts = Counter()

    min_x = min(r[0] for r in rows)
    max_x = max(r[0] for r in rows)
    min_y = min(r[1] for r in rows)
    max_y = max(r[1] for r in rows)

    for x, y, tid, col, enc, mname in rows:
        grid[(x, y)] = tid
        map_by_coord[(x, y)] = mname
        freq[tid] += 1
        collision_by_tid.setdefault(tid, Counter())[col] += 1
        if enc and enc != 0:
            encounter_counts[tid] += 1

    # Dominant open water tile: highest-frequency tile with water collision (2)
    water_candidates = [
        (cnt, tid)
        for tid, cnt in freq.items()
        if collision_by_tid[tid].most_common(1)[0][0] == 2
    ]
    water_tid = max(water_candidates)[1] if water_candidates else None

    # Dominant tall grass tile: highest-frequency tile with non-zero encounter flag
    # that is walkable land (collision_type == 1)
    tall_grass_candidates = [
        (cnt, tid)
        for tid, cnt in encounter_counts.items()
        if collision_by_tid[tid].most_common(1)[0][0] == 1
    ]
    tall_grass_tid = max(tall_grass_candidates)[1] if tall_grass_candidates else None

    # Dominant mountain rock tile: most frequent impassable (collision_type == 0)
    # tile whose N/S/W/E non-self neighbors form 4 distinct border tiles.
    impassable_top = [
        tid
        for tid, _ in freq.most_common(25)
        if collision_by_tid[tid].most_common(1)[0][0] == 0
    ]
    mountain_tid = None
    for cand in impassable_top:
        n_t = _most_common_neighbor(grid, {cand}, 0, -1, exclude={cand})
        s_t = _most_common_neighbor(grid, {cand}, 0, 1, exclude={cand})
        w_t = _most_common_neighbor(grid, {cand}, -1, 0, exclude={cand})
        e_t = _most_common_neighbor(grid, {cand}, 1, 0, exclude={cand})
        if n_t and s_t and w_t and e_t and len({n_t, s_t, w_t, e_t}) == 4:
            mountain_tid = cand
            break

    cliff_roles: dict[str, int | None] = {}
    if mountain_tid is not None:
        cliff_n = _most_common_neighbor(grid, {mountain_tid}, 0, -1, exclude={mountain_tid})
        cliff_s = _most_common_neighbor(grid, {mountain_tid}, 0, 1, exclude={mountain_tid})
        cliff_w = _most_common_neighbor(grid, {mountain_tid}, -1, 0, exclude={mountain_tid})
        cliff_e = _most_common_neighbor(grid, {mountain_tid}, 1, 0, exclude={mountain_tid})
        cliff_roles = {
            "interior": mountain_tid,
            "north": cliff_n,
            "south": cliff_s,
            "west": cliff_w,
            "east": cliff_e,
            "nw": _most_common_shared_neighbor(
                grid, cliff_w, (0, -1), cliff_n, (-1, 0), exclude={mountain_tid, cliff_n, cliff_w}
            ),
            "ne": _most_common_shared_neighbor(
                grid, cliff_e, (0, -1), cliff_n, (1, 0), exclude={mountain_tid, cliff_n, cliff_e}
            ),
            "sw": _most_common_shared_neighbor(
                grid, cliff_w, (0, 1), cliff_s, (-1, 0), exclude={mountain_tid, cliff_s, cliff_w}
            ),
            "se": _most_common_shared_neighbor(
                grid, cliff_e, (0, 1), cliff_s, (1, 0), exclude={mountain_tid, cliff_s, cliff_e}
            ),
            "innerSw": _most_common_shared_neighbor(
                grid, mountain_tid, (0, 1), mountain_tid, (-1, 0), exclude={mountain_tid, cliff_s, cliff_w}
            ),
            "innerSe": _most_common_shared_neighbor(
                grid, mountain_tid, (0, 1), mountain_tid, (1, 0), exclude={mountain_tid, cliff_s, cliff_e}
            ),
        }

    def _directional_neighbor(source_ids, dx, dy, opp_dx, opp_dy, exclude=()):
        excluded = set(exclude)
        same_dir = Counter()
        opp_dir = Counter()
        for (x, y), tid in grid.items():
            if tid not in source_ids:
                continue
            nt = grid.get((x + dx, y + dy))
            if nt is not None and nt not in excluded:
                same_dir[nt] += 1
            ot = grid.get((x + opp_dx, y + opp_dy))
            if ot is not None and ot not in excluded:
                opp_dir[ot] += 1
        # Prefer directional edge tiles that strongly favor this side over the opposite side
        directional = [
            (cnt, tid)
            for tid, cnt in same_dir.items()
            if cnt > opp_dir.get(tid, 0) * 2
        ]
        if directional:
            return max(directional)[1]
        return same_dir.most_common(1)[0][0] if same_dir else None

    shore_roles: dict[str, int | None] = {}
    if water_tid is not None:
        shore_n = _directional_neighbor({water_tid}, 0, -1, 0, 1, exclude={water_tid})
        shore_w = _directional_neighbor({water_tid}, -1, 0, 1, 0, exclude={water_tid})
        shore_e = _directional_neighbor({water_tid}, 1, 0, -1, 0, exclude={water_tid})
        shore_roles = {
            "water": water_tid,
            "north": shore_n,
            "west": shore_w,
            "east": shore_e,
            "nw": _most_common_shared_neighbor(
                grid, shore_w, (0, -1), shore_n, (-1, 0), exclude={water_tid, shore_n, shore_w}
            ),
            "ne": _most_common_shared_neighbor(
                grid, shore_e, (0, -1), shore_n, (1, 0), exclude={water_tid, shore_n, shore_e}
            ),
        }

    mountain_set = {v for v in cliff_roles.values() if v is not None}
    water_set = {v for v in shore_roles.values() if v is not None}

    border_counts: dict[str, Counter] = {}
    for (x, y), tid in grid.items():
        if any((x + dx, y + dy) not in grid for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0))):
            mname = map_by_coord[(x, y)]
            bucket = border_counts.setdefault(mname, Counter())
            if tid in mountain_set:
                bucket["mountain"] += 1
            elif tid in water_set:
                bucket["water"] += 1
            else:
                bucket["land"] += 1

    width = max_x - min_x + 1
    height = max_y - min_y + 1
    total_box = width * height

    def _tile_ref(tid: int | None):
        if tid is None:
            return None
        return {"tileImageId": tid, "imagePath": tile_images.get(tid)}

    return {
        "schemaVersion": TERRAIN_ROLES_SCHEMA_VERSION,
        "overworldBounds": {
            "minX": min_x,
            "maxX": max_x,
            "minY": min_y,
            "maxY": max_y,
            "width": width,
            "height": height,
            "canonicalTileCount": len(grid),
            "voidTileCount": total_box - len(grid),
        },
        "roles": {
            "water": _tile_ref(water_tid),
            "tallGrass": _tile_ref(tall_grass_tid),
            "cliff": {k: _tile_ref(v) for k, v in sorted(cliff_roles.items())},
            "shore": {k: _tile_ref(v) for k, v in sorted(shore_roles.items())},
        },
        "topOverworldTiles": [
            {
                "tileImageId": tid,
                "imagePath": tile_images.get(tid),
                "count": cnt,
                "dominantCollisionType": collision_by_tid[tid].most_common(1)[0][0],
            }
            for tid, cnt in freq.most_common(30)
        ],
        "exposedBorders": [
            {
                "mapName": mname,
                "mountainEdgeTiles": counts.get("mountain", 0),
                "waterEdgeTiles": counts.get("water", 0),
                "landEdgeTiles": counts.get("land", 0),
            }
            for mname, counts in sorted(border_counts.items())
        ],
    }


def export_terrain_roles(db_path: Path | str = DB_PATH, out_path: Path | str = TERRAIN_ROLES_PATH) -> dict:
    catalog = build_terrain_roles_catalog(db_path)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(catalog, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return catalog


def main() -> int:
    catalog = export_terrain_roles()
    bounds = catalog.get("overworldBounds") or {}
    print(
        f"Exported terrain roles catalog to {TERRAIN_ROLES_PATH} "
        f"(overworld {bounds.get('width', 0)}x{bounds.get('height', 0)}, "
        f"{len(catalog.get('exposedBorders', []))} maps with exposed borders)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
