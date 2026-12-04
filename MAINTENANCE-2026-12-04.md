# Guide recovery and automation — 4 December 2026

## Findings

- The published guide was fresh, but the GitHub build contained only 178 of
  233 configured channels; 55 had no listings. FreeTV supplied zero programmes.
- GitHub run [47348358450](https://github.com/amitu20/il-epg/actions/runs/47348358450)
  logged HTTP 403 for FreeTV, yet concluded successfully. The existing builder
  only rejected coverage below 50 percent. A successful job did not mean the
  guide was healthy.
- The Mac retrieved the same FreeTV channel-list endpoint successfully (HTTP
  200). This proves an environment-dependent access failure; geographic or
  datacenter filtering is a hypothesis, not a confirmed FreeTV policy.
- The existing Mac LaunchAgent plist was present but was not loaded. No updater
  log existed. Thus FreeTV listings were not being replenished by that updater.
- The Xiaomi's clock and automatic time settings were correct; 2.3 GB was free.
  TiviMate 5.3.3 had a 24-hour refresh interval and update-on-start enabled.
- Direct UI inspection showed a partial failure: several channels had listings,
  while HOT Real displayed “No information.” Both the provider EPG and the
  custom GitHub EPG were configured. Provider credentials are intentionally
  excluded from this report.

## Applied changes

1. Rebuilt and published the guide from the Mac's working connection. Coverage
   rose to 200/233, with 196 channels having programmes beyond the next 24 hours.
2. Added `scheduled_update.py`. It uses a temporary clone, exclusive process
   lock, command timeouts, normal non-force pushes and a success timestamp.
   It never resets the developer checkout. A failed update is retried on the
   next hourly launch. Successful updates are spaced at least four hours apart.
3. Updated and loaded `~/Library/LaunchAgents/com.amituziel.il-epg.plist`:
   runs `/usr/local/bin/python3 ~/il-epg/scheduled_update.py`, on login and every
   3,600 seconds. The old plist is preserved as `.plist.before-20261204`.
   The old untracked `local_update.sh` is preserved but is no longer scheduled.
4. Added `check_health.py`. It checks generation age (maximum 12 hours) and actual
   XML programme end times (at least 185 channels beyond 24 hours). Local builds
   also require FreeTV programmes before publication. These thresholds allow
   known unavailable channels; they do not promise complete coverage.
5. Added a post-publication health check to the GitHub workflow. Useful fallback
   data is still published, but degraded future coverage now makes the job fail.
   No separate email/Slack alert was configured; notification delivery depends
   on the repository owner's GitHub notification settings.
6. Changed TiviMate's EPG refresh interval from 24 to 4 hours; verified the saved
   value. Update-on-start and update-on-playlist-change were already enabled.
7. Triggered a device refresh. TiviMate reported successful EPG update for
   **264 channels at 16:31 Israel time** across its configured sources. This is
   a different count from the custom guide's 200-channel coverage.

## Validation

- Manual recovery passed the health check; stale generation, expired schedules
  and missing FreeTV were also tested and correctly rejected using a fixture.
- The first real LaunchAgent run cloned, fetched all sources, built, validated,
  committed and pushed successfully without interaction. Commit: `a04f151`.
  launchd reported exit code 0. The updated remote coverage was verified.
- Implementation and recovery commit: `ac6cbaa`.
- TiviMate's visible listings refreshed. HOT Real still had no information;
  unavailable source coverage was not fabricated or marked fixed.
- The new GitHub workflow step is committed; it has not yet been exercised by
  a subsequent hosted scheduled run during this maintenance session.

## Remaining limits and GitHub-only operation

33 configured channels still lack listings in the custom guide. Some others
have short horizons. A previous guide is only a temporary fallback: its
programmes eventually expire, even if the file is repeatedly regenerated.

The Mac must be awake, online and logged in. This repair makes the existing
setup automatic, but does **not** eliminate that dependency or guarantee no
future upstream outage.

GitHub can orchestrate the entire process using a
[self-hosted runner](https://docs.github.com/en/actions/concepts/runners/self-hosted-runners)
on an always-on host whose network can access FreeTV. An Israeli host is a
candidate, but access must be tested before relying on it: an Israeli cloud IP
is not guaranteed to work. A runner on this same Mac retains the same sleep
dependency. Alternatively, replace FreeTV with a suitable source accessible
from GitHub-hosted runners. No server, paid service, proxy, or runner has been
provisioned by this change.

## Operational pointers

- Authoritative checkout: `/Users/amituziel/il-epg` (not the older
  `/Users/amituziel/PyCharmMiscProject` copy).
- Logs: `~/Library/Logs/il-epg.log`.
- Lock and last successful publication: `~/Library/Application Support/il-epg/`.
- Check scheduler: `launchctl print gui/501/com.amituziel.il-epg`.
- Check guide: `python3 check_health.py` in the checkout.
- Xiaomi was reachable through ADB at `192.168.1.217:5555`; DHCP may change it.
- Keep API request volume modest; do not repeatedly rebuild merely to poll status.
