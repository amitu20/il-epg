# Project context

This is Amit's personal Xiaomi/TiviMate EPG project, not a Bluevine project.
Read `README.md` and `MAINTENANCE-2026-12-04.md` before changing automation.
The authoritative checkout is `/Users/amituziel/il-epg`; the PyCharmMiscProject
copy and November 20 agent notes are older snapshots.

Verify current `coverage.json` and actual programme expiry before claiming
guide health. A successful workflow or recent file timestamp is insufficient.
FreeTV returned 403 from GitHub hosted runners and worked from the Mac on
December 4. The Mac updater requires the Mac to be awake and online; no
independent always-on runner has been provisioned. Do not claim that dependency
has been removed. Keep source API request counts modest.

Preserve the untracked legacy `local_update.sh`; launchd now uses
`scheduled_update.py`. Do not copy IPTV credentials from device configuration
into public repository files or reports.
