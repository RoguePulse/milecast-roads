#!/usr/bin/env python3
"""
Builds Milecast's road data for its own turn-by-turn engine.

OpenStreetMap extract (.osm.pbf)  ->  Valhalla routing tiles  ->  one small gzip file per tile.

The phone downloads only the tiles along each trip, straight from plain file hosting,
so no server ever has to work out a route. Only roads you can drive are kept:
footpaths and bike-only paths are left out to keep the files small.

Usage:
  python build_roads.py merged.osm.pbf --out site [--tar tiles.tar]

Output:
  site/2/000/756/425.gph ...      the tiles (gzipped bytes), in Valhalla's own folder layout
  site/manifest.json              when it was built, from what, how many tiles
"""
import argparse
import datetime as dt
import gzip
import json
import os
import shutil
import subprocess
import tarfile
from pathlib import Path


def run(*args):
    print("+", " ".join(str(a) for a in args), flush=True)
    subprocess.run([str(a) for a in args], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pbf", help="OpenStreetMap extract (.osm.pbf)")
    ap.add_argument("--work", default="work", help="scratch folder")
    ap.add_argument("--out", default="site", help="folder for the gzipped tiles to host")
    ap.add_argument("--tar", default=None, help="also write a plain tar of the tiles (for testing)")
    ap.add_argument("--label", default="", help="what area this is, for the manifest")
    a = ap.parse_args()

    work = Path(a.work).resolve()
    tiles = work / "tiles"
    shutil.rmtree(work, ignore_errors=True)
    tiles.mkdir(parents=True)
    (work / "tiles.tar").touch()

    from valhalla import get_config

    cfg = get_config(tile_dir=tiles, tile_extract=work / "tiles.tar")
    m = cfg["mjolnir"]
    m["admin"] = str(work / "admins.sqlite")
    m["timezone"] = str(work / "timezones.sqlite")      # not built; Valhalla works without it
    m["traffic_extract"] = ""
    m["concurrency"] = os.cpu_count() or 2
    m["include_bicycle"] = False                          # cars, trucks and motorcycles only
    m["include_pedestrian"] = False
    m["include_driving"] = True
    m["include_driveways"] = True
    m["data_processing"]["use_rest_area"] = True          # rest areas show up in the directions
    conf = work / "valhalla.json"
    conf.write_text(json.dumps(cfg, indent=1))

    pbf = Path(a.pbf).resolve()
    # Country and state borders go into the tiles (driving rules per state, border crossings).
    run("python", "-m", "valhalla", "valhalla_build_admins", "-c", conf, pbf)
    run("python", "-m", "valhalla", "valhalla_build_tiles", "-c", conf, pbf)

    out = Path(a.out).resolve()
    shutil.rmtree(out, ignore_errors=True)
    count, raw, packed, biggest = 0, 0, 0, 0
    files = sorted(p for p in tiles.rglob("*.gph"))
    for p in files:
        rel = p.relative_to(tiles)
        # Valhalla always asks for ".gph" and, with tile_url_gz on, unzips what it gets,
        # so each file keeps the plain name but holds gzipped bytes.
        dest = out / str(rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = p.read_bytes()
        gz = gzip.compress(data, compresslevel=9, mtime=0)
        dest.write_bytes(gz)
        count += 1
        raw += len(data)
        packed += len(gz)
        biggest = max(biggest, len(gz))

    by_level = {}
    for p in files:
        lvl = p.relative_to(tiles).parts[0]
        by_level[lvl] = by_level.get(lvl, 0) + 1

    manifest = {
        "built": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "area": a.label,
        "source": "OpenStreetMap contributors (ODbL), via Geofabrik",
        "engine": "valhalla",
        "tiles": count,
        "tiles_by_level": by_level,
        "bytes_raw": raw,
        "bytes_gz": packed,
        "biggest_gz": biggest,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    # Long cache: a tile only changes when the whole set is rebuilt.
    tile_rule = "  Cache-Control: public, max-age=604800, no-transform\n  Content-Type: application/octet-stream\n"
    (out / "_headers").write_text(
        "".join(f"/{lvl}/*\n{tile_rule}" for lvl in sorted(by_level))
        + "/manifest.json\n  Cache-Control: public, max-age=3600\n"
    )
    print(json.dumps(manifest, indent=1))

    if a.tar:
        with tarfile.open(a.tar, "w") as t:
            for p in files:
                t.add(p, arcname=str(p.relative_to(tiles)))
        print("wrote", a.tar, os.path.getsize(a.tar), "bytes")


if __name__ == "__main__":
    main()
