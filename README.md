# anime-id-list

[Fribb's anime list](https://github.com/Fribb/anime-lists), but with some of the missing TVDB, TMDB and IMDb IDs filled in. That's it, that's the repo.

It's a personal thing for my own AIOMetadata setup. Other people did the actual work, [Claude](https://claude.ai) wrote the code (and this README), and I mostly just complained about stuff not loading right. It could break, change or vanish whenever, so if you need something dependable, use [Fribb's](https://github.com/Fribb/anime-lists).

## Why does this exist?

I use [AIOMetadata](https://github.com/cedya77/aiometadata), and some anime kept opening wrong. I'd click on something from my AniList catalog, like Spirit Circle, and get a bare-bones page instead of the proper one.

AIOMetadata needs to know a show's TVDB, TMDB or IMDb ID to load the good page, and it mostly gets those from Fribb's list. Brand new or just announced anime often aren't matched up there yet, which is fair, since a lot of that matching is done by volunteers. Eventually they get added and it fixes itself, but I'm impatient and it was annoying me.

So this takes Fribb's list, fills in what it can, and gets out of the way once Fribb's has the show. If you stumbled in here with the same problem, feel free to use it, just know it's made around what I watch.

The list:

```
https://raw.githubusercontent.com/itsitohere/anime-id-list/list/anime-list-full.json
```

It's the same format as Fribb's and rebuilds every 4 hours. AIOMetadata has no setting for swapping the list, so I change the URL in its code when the container starts.

## How it fills the gaps

1. Start with Fribb's list. IDs it already has stay as they are, unless I've forced a fix with `replace` (see below).
2. If a TV show or web series has no TVDB, TMDB or IMDb ID, take its Kitsu ID, find the IMDb ID in the [Kitsu-IMDb list](https://github.com/TheBeastLT/stremio-kitsu-anime), then use that to find the rest in [dins-mappings](https://github.com/0xConstant1/dins-mappings).
3. If it looks iffy, skip it. For example, a later season that the lists number differently.
4. If it's a new season that's airing or announced and still has nothing, check [anime-offline-database](https://github.com/cedya77/anime-offline-database) for related shows. If one has the same name, use its IDs, so the new season opens the main show.
5. Anything still missing that I care about goes in `overrides.json` by hand.

Once Fribb's list has a show's IDs, those win and the guess gets dropped, season number included.

**About season numbers:** a new season gets the number in its title, or the one after the last season. A "part 2" goes in the same season as part 1, after its last episode. TVDB and TMDB are worked out separately, because they don't always split shows the same way. For stuff that isn't out yet, it's a best guess.

If you see season 99, it couldn't work out the number. An episode offset of 500 means it's a second part and the first is still airing. [`new-seasons.txt`](https://github.com/itsitohere/anime-id-list/blob/list/new-seasons.txt) shows what got linked and what got left alone.

## Adding or fixing a show

Mostly a note to self. Edit [`overrides.json`](overrides.json) and the list rebuilds in a minute or two.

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
| `season` | Its season number. Needed for sequels. A new show gets 1. |
| `offset` | Episodes that come before it in that season, for a second cour. |
| `tmdb_season`, `tmdb_offset` | The same two for TMDB, if it counts the show differently from TVDB. |
| `replace` | `true` to correct a wrong ID in Fribb's list. Without it, an override is ignored once Fribb's list has the show's IDs. |
| `type` | `"movie"` for a film. Otherwise leave it out. |
| `title` | A note for yourself. |

Comma between shows, but not after the last one. If I mess it up, the build fails and says where, and the last good list stays up.

## Credits

All the real work is theirs, this just glues their lists together.

**Used directly**

- [Fribb/anime-lists](https://github.com/Fribb/anime-lists): the list this is built on, and nearly everything in it
- [TheBeastLT/stremio-kitsu-anime](https://github.com/TheBeastLT/stremio-kitsu-anime): matches Kitsu IDs to IMDb IDs
- [0xConstant1/dins-mappings](https://github.com/0xConstant1/dins-mappings): matches IMDb IDs to TVDB and TMDB IDs
- [anime-offline-database](https://github.com/cedya77/anime-offline-database), originally by [manami-project](https://github.com/manami-project/anime-offline-database): says which shows are related, and is also behind Fribb's list

**Behind Fribb's list**

- [Anime-Lists/anime-lists](https://github.com/Anime-Lists/anime-lists): AniDB matches kept up by volunteers

**Made for**

- [cedya77/aiometadata](https://github.com/cedya77/aiometadata): the addon that reads this list

The IDs point to entries on MyAnimeList, AniList, AniDB, Kitsu, TheTVDB, TMDB, IMDb and other sites. None of them have anything to do with this repo.

If your work is in here and you want something changed or removed, just [open an issue](https://github.com/itsitohere/anime-id-list/issues).

## License

The list contains information from [Fribb/anime-lists](https://github.com/Fribb/anime-lists), and [anime-offline-database](https://github.com/cedya77/anime-offline-database), which are made available under the [Open Database License (ODbL)](LICENSE). This is a changed version of Fribb's list, and it's shared under the same license.

The Kitsu to IMDb matches come from a project under the [Apache License 2.0](https://github.com/TheBeastLT/stremio-kitsu-anime/blob/master/LICENSE).
