"""Points new seasons at the show they belong to.

anime-offline-database says which shows are related. If a new season has no
TVDB, TMDB or IMDb ID, a related show has them, and the names match, the new
season gets the same ones. Only shows that are airing or not out yet are looked at.
"""
import re
import unicodedata
from datetime import date

LIST_SERIES = {"TV", "ONA", "OVA"}
SITES = {
    "https://myanimelist.net/anime/": "mal_id",
    "https://anilist.co/anime/": "anilist_id",
    "https://anidb.net/anime/": "anidb_id",
    "https://kitsu.app/anime/": "kitsu_id",
}
# Only for a season that can't be worked out. No real season has this number.
UNKNOWN_SEASON = 99
# Stands for "after the first half", while its number of episodes isn't known.
LATER = 500
# A second half starts at most this many seasons of the year after the first.
SPLIT_GAP = 5

ROMAN = ["", "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix"]
NUMBER = r"(?:[1-9]\d?|ii|iii|iv|v|vi|vii|viii|ix|first|second|third|fourth|fifth|sixth|final|last|new)"
KIND = r"(?:season|stage|series|cour|part|ki|shou|act)"
# What may follow a show's name in the title of a later season.
MARKER = re.compile(
    rf"^(?:the )?(?:{NUMBER}(?:st|nd|rd|th)?(?: {KIND})?|{KIND}(?: {NUMBER})?"
    rf"|zoku(?: hen)?|kan(?:ketsu)?(?: hen)?|s[1-9])(?: |$)"
)


# Small extras that share a season's name.
EXTRA = re.compile(r"\b(?:mini|specials?|movie|short|shorts|recap)\b")


def plain(title):
    text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.replace("'", "")).split())


def base(title):
    """The title without a season number at its end."""
    words = plain(title).split()
    for start in range(1, len(words)):
        rest = " ".join(words[start:]) + " "
        match = MARKER.match(rest)
        if match and match.end() >= len(rest):
            return " ".join(words[:start])
    return " ".join(words)


def same_show(new, old):
    """True if the new title is the old one, or the old one plus a season marker."""
    name, show = plain(new), base(old)
    if not show or not (name + " ").startswith(show + " "):
        return False
    rest = name[len(show):].strip()
    return not rest or bool(MARKER.match(rest + " ") and not EXTRA.search(rest))


def season_named(title):
    """The season number in a title, 0 if it's only part of a season, None if it has neither."""
    text = plain(title)
    if re.search(r"\b(?:part|cour|kouhan)\b", text):
        return 0
    found = re.search(r"\bseason (\d{1,2})\b|\b(\d{1,2})(?:st|nd|rd|th) (?:season|stage)\b|\b(\d{1,2})$", text)
    if found:
        return int(found.group(1) or found.group(2) or found.group(3))
    last = text.split()[-1] if text else ""
    return ROMAN.index(last) if last in ROMAN[2:] else None


def show_ids(item):
    tmdb = item.get("themoviedb_id")
    return item.get("tvdb_id"), tmdb.get("tv") if isinstance(tmdb, dict) else None


def finished(record):
    return record["status"] == "FINISHED" and record["episodes"]


def quarter(record):
    """When a show started, counted in seasons of the year, or None."""
    when = record["animeSeason"]
    names = ["WINTER", "SPRING", "SUMMER", "FALL"]
    return when["year"] * 4 + names.index(when["season"]) if when.get("year") and when["season"] in names else None


def follows_on(record, old):
    """True if a "part 2" comes soon enough to be the same season's second half."""
    before = quarter(old)
    if before is None:
        return True
    start = quarter(record)
    if start is None:
        year = record["animeSeason"].get("year")
        start = year * 4 if year else date.today().year * 4 + (date.today().month - 1) // 3
    return start - before <= SPLIT_GAP


def place(record, row, site, show, animes, records):
    """A new season's number on one site, and how many of that season's episodes come before it."""
    seasons = {}
    for item in animes:
        if item.get("type") not in LIST_SERIES or show_ids(item)[site == "tmdb"] != show:
            continue
        number = (item.get("season") or {}).get(site, 1)
        if number and number != UNKNOWN_SEASON:
            offset = (item.get("episode_offset") or {}).get(site) or 0
            seasons.setdefault(number, []).append((offset, item))
    if not seasons:
        return UNKNOWN_SEASON, 0
    last = max(seasons)
    offset, newest = max(seasons[last], key=lambda pair: pair[0])
    old = records.get(id(newest))
    # A second half starts after the first. Until that one is over its length isn't known,
    # so the number is set too high, which leaves the first half its episodes.
    after = offset + old["episodes"] if old and finished(old) else LATER

    # The Kitsu list knows when a "season 2" really continues season 1.
    listed, first = (row or {}).get("fromSeason"), (row or {}).get("fromEpisode") or 1
    if listed == last and first > 1:
        return last, first - 1

    named = season_named(record["title"])
    if named == 0:
        return (last, after) if not old or follows_on(record, old) else (last + 1, 0)
    # Some sites keep every season in one, so the next one goes there too.
    titles = [(season_named(records[id(item)]["title"]) or 0) for _, item in seasons[last] if id(item) in records]
    if offset and max(titles, default=0) > last:
        return last, after
    if named == last:
        return last, after
    if named and named < last:
        # "Nian Fan 2" after a "Nian Fan" that was season 3: the number counts from that one.
        if old and season_named(old["title"]) is None and base(old["title"]) == base(record["title"]):
            return last + named - 1, 0
        return UNKNOWN_SEASON, 0
    return named or last + 1, 0


def site_ids(links):
    """The MyAnimeList, AniList, AniDB and Kitsu IDs in a list of links."""
    for address in links:
        for site, field in SITES.items():
            if address.startswith(site) and address[len(site):].isdigit():
                yield field, int(address[len(site):])


def describe(season, offset):
    if season == UNKNOWN_SEASON:
        return "season not known yet"
    if offset == LATER:
        return f"season {season}, after the first part"
    return f"season {season}" + (f" from episode {offset + 1}" if offset else "")


def link(animes, database, kitsu):
    """Fills the blanks. Returns a line of text for each new season linked or left alone."""
    known = {(field, item[field]): item for item in animes for field in SITES.values() if item.get(field)}
    records = {}
    for record in database:
        for key in site_ids(record["sources"]):
            if key in known:
                records.setdefault(id(known[key]), record)
    titles = {key: record["title"] for key, record in records.items()}

    linked, skipped = [], []
    news = [r for r in database if r["type"] in ("TV", "ONA") and r["status"] in ("UPCOMING", "ONGOING")]
    # Lowest MAL number first, so a third season comes after a second one.
    news.sort(key=lambda r: (dict(site_ids(r["sources"])).get("mal_id", 10**9), r["title"]))
    for record in news:
        item = next((known[key] for key in site_ids(record["sources"]) if key in known), None)
        # AIOMetadata finds new seasons by their MyAnimeList ID.
        if not item or not item.get("mal_id") or item.get("tvdb_id") or item.get("themoviedb_id") or item.get("imdb_id"):
            continue
        related = {id(known[key]): known[key] for key in site_ids(record["relatedAnime"]) if key in known}
        related = [r for r in related.values() if r.get("type") in LIST_SERIES and any(show_ids(r)) and id(r) in titles]
        if not related:
            continue
        name = f"{record['title']} (MAL {item.get('mal_id')})"
        matches = [r for r in related if same_show(record["title"], titles[id(r)])]
        shows = {show_ids(r) for r in matches}
        if len(shows) != 1:
            why = "matches more than one show" if shows else f"related to {titles[id(related[0])]}, but the names differ"
            skipped.append(f"{name}: {why}")
            continue
        tvdb, tmdb = shows.pop()
        imdb = next((r["imdb_id"] for r in matches if r.get("imdb_id")), None)
        row = kitsu.get(item.get("kitsu_id")) or {}
        if row.get("imdb_id") not in (imdb or []):
            row = None
        placed = {site: place(record, row, site, show, animes, records)
                  for site, show in (("tvdb", tvdb), ("tmdb", tmdb)) if show}
        if tvdb:
            item["tvdb_id"] = tvdb
        if tmdb:
            item["themoviedb_id"] = {"tv": tmdb}
        item["season"] = {site: season for site, (season, _) in placed.items()}
        offsets = {site: offset for site, (_, offset) in placed.items() if offset}
        if offsets:
            item["episode_offset"] = offsets
        if imdb:
            item["imdb_id"] = imdb
        labels = [f"{site.upper()} {show} {describe(*placed[site])}"
                  for site, show in (("tvdb", tvdb), ("tmdb", tmdb)) if show]
        linked.append(f"{name}: {titles[id(matches[0])]}, {', '.join(labels)}")
    return linked, skipped
