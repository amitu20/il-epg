# il-epg

XMLTV guide (לוח שידורים) for an Israeli IPTV channel list, rebuilt every 4 hours by GitHub Actions.

## Reliable local updates

See [the December 4 maintenance report](MAINTENANCE-2026-12-04.md) for applied
changes, device verification, remaining gaps and GitHub-only hosting options.

FreeTV returns HTTP 403 from GitHub runners. The Mac LaunchAgent
`com.amituziel.il-epg` runs `scheduled_update.py` hourly, building when the last
successful local update is at least four hours old. Failed updates retry on
the next hourly run. It uses a temporary clone, a process lock, bounded
timeouts and normal pushes; it never resets the working checkout or force-pushes.
Logs: `~/Library/Logs/il-epg.log`. State: `~/Library/Application Support/il-epg/`.

The Mac must be awake, online and logged in for this user LaunchAgent to run.
GitHub remains a fallback but cannot replenish FreeTV-only schedules. For
operation independent of the Mac, an always-on Israeli host is still required.

`python3 check_health.py` checks generation freshness and actual XML programme
expiry, requiring at least 185 channels with data beyond 24 hours. GitHub runs
this after publishing useful fallback data, marking a degraded run failed.
This exposes degradation; it does not supply unavailable programmes. Local
builds additionally require FreeTV before publication. TiviMate refresh is set
to four hours with update-on-start enabled.

Guide URL (use this in TiviMate / the Xiaomi box):

    https://raw.githubusercontent.com/amitu20/il-epg/main/epg.xml.gz

## Sources (merged per channel, in this priority)

| source | what | horizon |
|---|---|---|
| `freetv` | web.freetv.tv API (Hebrew, with descriptions and images) | ~7 days |
| `yes` | svc.yes.co.il API (Hebrew) | ~7 days |
| `hot` | www.hot.net.il guide API (Hebrew, HOT-only channels; two requests per build) | ~3 days |
| `il1` | epgshare01 IL1 guide | ~1.5 days |
| `x` | iptvx.one (HOT cinema etc.) | ~2 days |
| `prev` | the previously published `epg.xml` | fallback only |

For every channel the highest-priority source wins; the others only fill gaps and extend the horizon.
If a source is down, the previous guide keeps the channel filled until the next successful run.

## Files

- `channels.json` – channel number → TiviMate channel name (output display-names match these).
- `aliases.json` – channel name → list of `source:name` candidates, in priority order. Names without an alias are matched automatically by normalized name.
- `coverage.json` – build report: `summary` (per source / per day counts, channels with a short horizon), `matched` (sources used per channel), `missing`.
- `build_epg.py` – the build; needs only Python 3 and curl. Run it locally with `python3 build_epg.py`.

The workflow can also be started by hand from the Actions tab (`update-epg` → Run workflow).
