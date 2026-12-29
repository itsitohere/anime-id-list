"""Points new seasons at the show they belong to.

anime-offline-database says which shows are related. If a new season has no
TVDB, TMDB or IMDb ID, a related show has them, and the names match, the new
season gets the same ones. Only shows that are airing or not out yet are looked at.
"""
import re
import unicodedata

LIST_SERIES = {"TV", "ONA", "OVA"}
SITES = {
    "https://myanimelist.net/anime/": "mal_id",
    "https://anilist.co/anime/": "anilist_id",
    "https://anidb.net/anime/": "anidb_id",
    "https://kitsu.app/anime/": "kitsu_id",
}
# Never a real season, so it can't match an episode of the wrong one.
UNKNOWN_SEASON = 99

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


def next_season(tvdb, tmdb, animes):
    """The season after the last, but only if the show has one entry per season."""
    seasons = []
    for item in animes:
        if item.get("type") not in LIST_SERIES:
            continue
        theirs = show_ids(item)
        if not ((tvdb and theirs[0] == tvdb) or (tmdb and theirs[1] == tmdb)):
            continue
        season = item.get("season") or {}
        numbers = {season[k] for k in ("tvdb", "tmdb") if season.get(k) is not None}
        if numbers == {0}:
            continue
        if len(numbers) > 1:
            return UNKNOWN_SEASON
        seasons.append(numbers.pop() if numbers else 1)
    seasons.sort()
    if seasons and seasons == list(range(1, len(seasons) + 1)):
        return len(seasons) + 1
    return UNKNOWN_SEASON


def place(title, kind, row, tvdb, tmdb, imdb, animes):
    """The season to use, and how many of that season's episodes come before it."""
    season = next_season(tvdb, tmdb, animes)
    if row and row.get("imdb_id") in (imdb or []) and isinstance(row.get("fromSeason"), int):
        listed, first = row["fromSeason"], row.get("fromEpisode") or 1
        if first == 1:
            return (season if season == listed else UNKNOWN_SEASON), 0
        # The Kitsu list knows it's a later part of a season, so use that if the show has that season.
        # For web series (ONA), AIOMetadata would then stop recognising the earlier part's episodes.
        for item in animes if kind == "TV" else []:
            theirs = item.get("season") or {}
            same = (not tvdb or (item.get("tvdb_id") == tvdb and theirs.get("tvdb") == listed)) and (
                not tmdb or (show_ids(item)[1] == tmdb and theirs.get("tmdb") == listed)
            )
            if listed >= 1 and same:
                return listed, first - 1
        return UNKNOWN_SEASON, 0
    if season_named(title) not in (None, season):
        season = UNKNOWN_SEASON
    return season, 0


def site_ids(links):
    """The MyAnimeList, AniList, AniDB and Kitsu IDs in a list of links."""
    for address in links:
        for site, field in SITES.items():
            if address.startswith(site) and address[len(site):].isdigit():
                yield field, int(address[len(site):])


def link(animes, database, kitsu):
    """Fills the blanks. Returns a line of text for each new season linked or left alone."""
    known = {(field, item[field]): item for item in animes for field in SITES.values() if item.get(field)}
    titles = {}
    for record in database:
        for key in site_ids(record["sources"]):
            if key in known:
                titles.setdefault(id(known[key]), record["title"])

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
        season, offset = place(record["title"], item.get("type"), kitsu.get(item.get("kitsu_id")), tvdb, tmdb, imdb, animes)
        item["season"] = {}
        if tvdb:
            item["tvdb_id"] = tvdb
            item["season"]["tvdb"] = season
        if tmdb:
            item["themoviedb_id"] = {"tv": tmdb}
            item["season"]["tmdb"] = season
        if offset:
            item["episode_offset"] = {key: offset for key in item["season"]}
        if imdb:
            item["imdb_id"] = imdb
        label = "season not known yet" if season == UNKNOWN_SEASON else f"season {season}"
        if offset:
            label += f" from episode {offset + 1}"
        linked.append(f"{name}: {titles[id(matches[0])]}, TVDB {tvdb}, TMDB {tmdb}, {label}")
    return linked, skipped
