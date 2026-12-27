# seo-control

Settings, past topics and run status for the weekly articles on seven websites.
This repository is public. Never put Search Console, Analytics or keyword figures, keys, or messages in it.

## Sites on hold

The owner has not approved publishing on a site before the `on_hold_until` date in its `profile.json`.
Before that date, do not work on the site, do not change its status and do not send an alert about it.
For the week of 28 December 2026 only **farseev-com** is approved.

| Folder | What it holds |
|---|---|
| `customers/<site>/profile.json` | Settings for one site: repository, address pattern, languages, rules |
| `customers/<site>/history.json` | Every article already published, so no topic repeats |
| `customers/<site>/queue.json` | Which new pages have been sent to Google |
| `runs/<Monday date>/status.json` | How far that week's run got, site by site |

## status.json

One file per week, named after the Monday the articles are dated from.

```json
{"week_of": "2027-01-04", "started": "2027-01-03T21:00:00+08:00", "offline_alert_sent": false,
 "sites": {"somin-ai": {"state": "published", "updated": "2027-01-03T22:10:00+08:00", "urls": [], "problem": ""}}}
```

`state` is `waiting`, `working`, `published` or `blocked`. A site marked `working` and updated less than 2.5 hours ago belongs to a run that is still going.
A whole week marked `blocked` with the problem "Not scheduled" is skipped on purpose, and nobody needs an alert about it.

## Insight angles

The owner wants insight angles (`narratives` in `profile.json`) on by default, except for accordion-sg, faithdriven-sg and orthodox-sg, which he keeps off. Where a site has `mode: locked`, use the named workspace on the named connector when choosing topics.
Do not turn those three on unless he asks. A new site stays `off` only while no workspace covers its subject. Never use a client's workspace, and never publish anything marked QA-TEST.
