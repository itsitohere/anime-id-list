# anime-id-list

[Fribb's anime list](https://github.com/Fribb/anime-lists) with missing TVDB, TMDB and IMDb IDs filled in. It rebuilds every 4 hours and has the same format, so AIOMetadata can use it in place of Fribb's.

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
| `season` | Its season number on TVDB and TMDB. A show with no season yet gets 1. |
| `offset` | Episodes that come before it in that season, for a second cour. |
| `type` | `"movie"` for a film. Otherwise leave it out. |
| `title` | A note for yourself. |

Put a comma between shows, but not after the last one. If there's a mistake, the build fails with a message saying where, and the last good list stays up.

## Credits

The data comes from [Fribb/anime-lists](https://github.com/Fribb/anime-lists), [Anime-Lists](https://github.com/Anime-Lists/anime-lists), [TheBeastLT/stremio-kitsu-anime](https://github.com/TheBeastLT/stremio-kitsu-anime) and [0xConstant1/dins-mappings](https://github.com/0xConstant1/dins-mappings).

## License

The list is an adapted version of Fribb's anime list, so it's shared under the same [Open Database License](LICENSE).
