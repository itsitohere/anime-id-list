# anime-id-list

> **A personal test.** I made this for my own AIOMetadata setup, with [Claude](https://claude.ai) writing the code and this README. It isn't an official part of any project below, and it could break, change or disappear at any time. If you need a dependable list, use [Fribb's original](https://github.com/Fribb/anime-lists).

This is [Fribb's anime list](https://github.com/Fribb/anime-lists) with some missing TVDB, TMDB and IMDb IDs filled in. It rebuilds every 4 hours and keeps the same format, so AIOMetadata can use it in place of Fribb's.

The list:

```
https://raw.githubusercontent.com/itsitohere/anime-id-list/list/anime-list-full.json
```

## How the gaps are filled

1. Start with Fribb's list. IDs it already has are never changed.
2. For a TV show or web series with no TVDB, TMDB or IMDb ID, look up its Kitsu ID in the [Kitsu-IMDb list](https://github.com/TheBeastLT/stremio-kitsu-anime), then look up that IMDb ID in [dins-mappings](https://github.com/0xConstant1/dins-mappings).
3. Skip anything uncertain, such as a later season that the lists number differently.
4. Apply `overrides.json`, which always wins.

## Add or correct a show

Edit [`overrides.json`](overrides.json). Saving it rebuilds the list within a minute or two.

```json
[
  {
    "title": "Spirit Circle",
    "mal": 65323,
    "tvdb": 484832,
    "tmdb": 341099,
    "imdb": "tt50591156"
  }
]
```

| Name | Meaning |
|---|---|
| `mal`, `anilist`, `anidb`, `kitsu` | Which anime it is. At least one is needed. |
| `tvdb`, `tmdb`, `imdb` | The IDs to set. At least one is needed. |
| `season` | Its season number on TVDB and TMDB. Needed for sequels. A new show gets 1. |
| `offset` | Episodes that come before it in that season, for a second cour. |
| `type` | `"movie"` for a film. Otherwise leave it out. |
| `title` | A note for yourself. |

Put a comma between shows, but not after the last one. If there's a mistake, the build fails with a message saying where, and the last good list stays up.

## Credits

All the real work is theirs. This repo only joins their lists together.

**Used directly**

- [Fribb/anime-lists](https://github.com/Fribb/anime-lists): the list this is built on, and nearly everything in it
- [TheBeastLT/stremio-kitsu-anime](https://github.com/TheBeastLT/stremio-kitsu-anime): matches Kitsu IDs to IMDb IDs
- [0xConstant1/dins-mappings](https://github.com/0xConstant1/dins-mappings): matches IMDb IDs to TVDB and TMDB IDs

**Behind Fribb's list**

- [Anime-Lists/anime-lists](https://github.com/Anime-Lists/anime-lists): AniDB matches kept up by volunteers
- [anime-offline-database](https://github.com/cedya77/anime-offline-database), originally by [manami-project](https://github.com/manami-project/anime-offline-database)

**Made for**

- [cedya77/aiometadata](https://github.com/cedya77/aiometadata): the addon that reads this list

The IDs point to entries on MyAnimeList, AniList, AniDB, Kitsu, TheTVDB, TMDB, IMDb and other sites. None of them endorse this repo.

If your work is used here and you'd like something changed or removed, please [open an issue](https://github.com/itsitohere/anime-id-list/issues).

## License

The list contains information from [Fribb/anime-lists](https://github.com/Fribb/anime-lists), which is made available under the [Open Database License (ODbL)](LICENSE). This is a changed version of that database, and it's shared under the same license.

The Kitsu to IMDb matches come from a project under the [Apache License 2.0](https://github.com/TheBeastLT/stremio-kitsu-anime/blob/master/LICENSE).
