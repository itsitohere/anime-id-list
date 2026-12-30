#!/usr/bin/env python3
"""Builds anime-list-full.json: Fribb's anime list with missing IDs filled in.

Order of trust:
  1. Fribb's list     (never changed, only its blanks are filled)
  2. overrides.json   (yours, used until Fribb's list has the show's IDs)
  3. Kitsu-IMDb list  (Kitsu ID -> IMDb ID)
  4. dins-mappings    (IMDb ID -> TVDB and TMDB IDs)
  5. anime-offline-database (which show a new season belongs to, see sequels.py)

Usage: build.py OUTPUT_FILE [--sources DIR]
"""
import argparse
import csv
import io
import json
import os
import sys
import time
import urllib.request

import sequels

RAW = "https://raw.githubusercontent.com/"
SOURCES = {
    "fribb.json": RAW + "Fribb/anime-lists/refs/heads/master/anime-list-full.json",
    "kitsu.json": RAW + "TheBeastLT/stremio-kitsu-anime/master/static/data/imdb_mapping.json",
    "dins.csv": RAW + "0xConstant1/dins-mappings/main/tv_mappings.csv",
    "aod.jsonl": "https://github.com/cedya77/anime-offline-database/releases/download/latest/anime-offline-database.jsonl",
}
HERE = os.path.dirname(os.path.abspath(__file__))
ID_KEYS = {"mal": "mal_id", "anilist": "anilist_id", "anidb": "anidb_id", "kitsu": "kitsu_id"}
OVERRIDE_KEYS = set(ID_KEYS) | {"title", "type", "tvdb", "tmdb", "imdb", "season", "offset", "tmdb_season", "tmdb_offset", "replace"}
# A download smaller than this is broken, not a real list.
MIN_ENTRIES = {"fribb": 30000, "kitsu": 5000, "dins": 100000, "aod": 30000}


def fail(message):
    sys.exit(f"ERROR: {message}")


def load(name, folder):
    if folder:
        with open(os.path.join(folder, name), encoding="utf-8") as handle:
            return handle.read()
    for attempt in range(4):
        try:
            with urllib.request.urlopen(SOURCES[name], timeout=60) as response:
                return response.read().decode("utf-8")
        except OSError as error:
            if attempt == 3:
                fail(f"could not download {name}: {error}")
            time.sleep(5 * (attempt + 1))


def check_size(name, rows):
    if len(rows) < MIN_ENTRIES[name]:
        fail(f"{name} has only {len(rows)} entries, so the download looks broken")


def is_whole(value):
    return isinstance(value, int) and not isinstance(value, bool)


def to_int(value):
    return int(value) if value and str(value).isdigit() else None


def has_ids(item):
    return bool(item.get("tvdb_id") or item.get("themoviedb_id") or item.get("imdb_id"))


def imdb_ids(item):
    value = item.get("imdb_id") or []
    return value if isinstance(value, list) else [value]


def season_agrees(imdb_id, by_imdb, kitsu):
    """True if Fribb numbers this show's other seasons the way the Kitsu list does."""
    checked = 0
    for item in by_imdb.get(imdb_id, []):
        row = kitsu.get(item.get("kitsu_id")) or {}
        wanted = row.get("fromSeason")
        if item.get("type") != "TV" or not is_whole(wanted) or wanted < 1:
            continue
        season = item.get("season") or {}
        if season.get("tvdb") != wanted or season.get("tmdb") != wanted:
            return False
        checked += 1
    return checked > 0


def fill(animes, kitsu, dins):
    by_imdb = {}
    for item in animes:
        for imdb_id in imdb_ids(item):
            by_imdb.setdefault(imdb_id, []).append(item)

    filled = 0
    for item in animes:
        if has_ids(item) or item.get("type") not in ("TV", "ONA"):
            continue
        row = kitsu.get(item.get("kitsu_id")) or {}
        ids = dins.get(row.get("imdb_id"))
        season = row.get("fromSeason")
        # Without a show in the TV table and a season number it would be a guess.
        if not ids or not is_whole(season) or season < 1:
            continue
        if row.get("fromEpisode") not in (None, 1):
            continue
        if season > 1 and not season_agrees(row["imdb_id"], by_imdb, kitsu):
            continue
        tvdb, tmdb = to_int(ids["tvdb_id"]), to_int(ids["tmdb_id"])
        if not tvdb and not tmdb:
            continue
        item["imdb_id"] = [row["imdb_id"]]
        item["season"] = {}
        if tvdb:
            item["tvdb_id"] = tvdb
            item["season"]["tvdb"] = season
        if tmdb:
            item["themoviedb_id"] = {"tv": tmdb}
            item["season"]["tmdb"] = season
        filled += 1
    return filled


def apply_overrides(animes, overrides):
    """Returns the titles of overrides that did nothing because Fribb's list has the IDs."""
    unused = []
    if not isinstance(overrides, list):
        fail("overrides.json must be a list: [ {...}, {...} ]")
    for number, entry in enumerate(overrides, 1):
        if not isinstance(entry, dict):
            fail(f"overrides.json entry {number} must be a {{...}} block")
        label = f"overrides.json entry {number} ({entry.get('title', 'no title')})"
        unknown = set(entry) - OVERRIDE_KEYS
        if unknown:
            fail(f"{label}: unknown name {', '.join(sorted(unknown))}")
        if not isinstance(entry.get("replace", False), bool):
            fail(f"{label}: replace must be true or false, without quotes")
        for key in set(entry) - {"title", "type", "imdb", "replace"}:
            if not is_whole(entry[key]) or entry[key] < 0:
                fail(f"{label}: {key} must be a number without quotes")
        kind = entry.get("type", "tv")
        if kind not in ("tv", "movie"):
            fail(f"{label}: type must be \"tv\" or \"movie\"")
        imdb = entry.get("imdb")
        if imdb is not None and not (isinstance(imdb, str) and imdb.startswith("tt") and imdb[2:].isdigit()):
            fail(f"{label}: imdb must look like \"tt1234567\"")
        given = {field: entry[key] for key, field in ID_KEYS.items() if key in entry}
        if not given:
            fail(f"{label}: needs at least one of mal, anilist, anidb, kitsu")
        if not any(key in entry for key in ("tvdb", "tmdb", "imdb")):
            fail(f"{label}: needs at least one of tvdb, tmdb, imdb")

        matches = [a for a in animes if any(a.get(f) == v for f, v in given.items())]
        # Fribb sometimes lists one show twice, each with part of its IDs. Join those.
        for field in ID_KEYS.values():
            if len({a[field] for a in matches if a.get(field)}) > 1:
                fail(f"{label}: its IDs belong to {len(matches)} different shows in the list")
        for extra in matches[1:]:
            for key, value in extra.items():
                matches[0].setdefault(key, value)
        gone = {id(extra) for extra in matches[1:]}
        animes[:] = [a for a in animes if id(a) not in gone]
        matches = matches[:1]

        # A sequel left on the default season 1 would be mixed up with the first season.
        shared = "tvdb" in entry and any(
            a.get("tvdb_id") == entry["tvdb"] and a not in matches for a in animes
        )
        if kind == "tv" and shared and "season" not in entry:
            fail(f"{label}: other entries use this tvdb show, so add its season number")
        if matches and (matches[0].get("tvdb_id") or matches[0].get("themoviedb_id")) and not entry.get("replace"):
            unused.append(entry.get("title") or str(given))
            continue
        if matches:
            item = matches[0]
        else:
            item = {"type": "MOVIE" if kind == "movie" else "TV"}
            animes.append(item)
        item.update(given)

        if imdb:
            item["imdb_id"] = [imdb]
        if "tvdb" in entry:
            item["tvdb_id"] = entry["tvdb"]
        if "tmdb" in entry:
            item["themoviedb_id"] = {kind: [entry["tmdb"]] if kind == "movie" else entry["tmdb"]}
        if kind == "tv":
            targets = [k for k, f in (("tvdb", "tvdb_id"), ("tmdb", "themoviedb_id")) if item.get(f)]
            if "season" in entry or not item.get("season"):
                item["season"] = {k: entry.get("season", 1) for k in targets}
            if "offset" in entry:
                item["episode_offset"] = {k: entry["offset"] for k in targets}
            # TMDB sometimes numbers a show differently.
            if "tmdb" in targets and "tmdb_season" in entry:
                item["season"]["tmdb"] = entry["tmdb_season"]
            if "tmdb" in targets and "tmdb_offset" in entry:
                item.setdefault("episode_offset", {})["tmdb"] = entry["tmdb_offset"]
    return unused


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output")
    parser.add_argument("--sources", help="read the lists from this folder")
    parser.add_argument("--overrides", default=os.path.join(HERE, "overrides.json"))
    args = parser.parse_args()

    animes = json.loads(load("fribb.json", args.sources))
    raw = json.loads(load("kitsu.json", args.sources))
    rows = raw.values() if isinstance(raw, dict) else raw
    kitsu = {int(row["kitsu_id"]): row for row in rows if row.get("kitsu_id")}
    table = csv.DictReader(io.StringIO(load("dins.csv", args.sources)))
    dins = {row["imdb_id"]: row for row in table if row.get("imdb_id")}
    # The first line describes the file; the rest hold one show each.
    database = [json.loads(line) for line in load("aod.jsonl", args.sources).splitlines()[1:] if line]
    for name, data in (("fribb", animes), ("kitsu", kitsu), ("dins", dins), ("aod", database)):
        check_size(name, data)

    try:
        with open(args.overrides, encoding="utf-8") as handle:
            overrides = json.load(handle)
    except json.JSONDecodeError as error:
        fail(f"overrides.json has a typo at line {error.lineno}: {error.msg}")

    before = len(animes)
    unused = apply_overrides(animes, overrides)
    filled = fill(animes, kitsu, dins)
    linked, skipped = sequels.link(animes, database, kitsu)

    folder = os.path.dirname(os.path.abspath(args.output))
    with open(os.path.join(folder, "new-seasons.txt"), "w", encoding="utf-8") as handle:
        for heading, rows in (
            ("Linked to their show", linked),
            ("Left alone", skipped),
            ("Overrides no longer needed, because Fribb's list has the IDs now", unused),
        ):
            handle.write(f"{heading}:\n" + "".join(f"  {row}\n" for row in rows or ["none"]) + "\n")

    # One show per line keeps the file readable and searchable.
    lines = ",\n".join(json.dumps(a, ensure_ascii=False, separators=(",", ":")) for a in animes)
    with open(args.output, "w", encoding="utf-8") as handle:
        handle.write("[\n" + lines + "\n]\n")
    print(f"{before} shows from Fribb, {filled} filled in, {len(overrides) - len(unused)} overrides applied, {len(linked)} new seasons linked")


if __name__ == "__main__":
    main()
