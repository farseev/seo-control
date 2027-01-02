# seo-control

Settings, past topics and run status for the weekly articles on sixteen websites: seven main sites, and nine group sites added on 30 December 2026.
This repository is public. Never put Search Console, Analytics or keyword figures, keys, or messages in it.

| Folder | What it holds |
|---|---|
| `customers/<site>/profile.json` | Settings for one site: repository, address pattern, languages, rules |
| `customers/<site>/history.json` | Every article already published, so no topic repeats |
| `customers/<site>/queue.json` | Which new pages have been sent to Google |
| `runs/<Monday date>/status.json` | How far that week's run got, site by site, for all sixteen sites |
| `tools/` | Helpers that add articles and covers to the eight SOMIN Group sites |
| `tools/seo-skill/` | Social listening guide and topic scorer, for runs whose copy of the seo-aeo-geo-autopilot skill does not have them yet |

## status.json

One file per week, named after the Monday the articles are dated from.

```json
{"week_of": "2027-01-04", "started": "2027-01-03T21:00:00+08:00", "offline_alert_sent": false,
 "sites": {"somin-ai": {"state": "published", "updated": "2027-01-03T22:10:00+08:00", "urls": [], "problem": ""}}}
```

`state` is `waiting`, `working`, `published` or `blocked`. A site marked `working` and updated less than 2.5 hours ago belongs to a run that is still going.
A whole week marked `blocked` with the problem "Not scheduled" is skipped on purpose, and nobody needs an alert about it.

## Main sites and group sites

The same weekly tasks do all sixteen, main sites first:

- **Main sites:** somin-ai, touchigh-ai, defygroup-ai, accordion-sg, faithdriven-sg, orthodox-sg, farseev-com.
- **Group sites:** mondays-marketing, somonitor-ai, fmedia-marketing, agentc-marketing, gpt3-marketing, gpt5-marketing, mindfuse-sg, snmrush-com, impact-capital-vc.

The group sites sit close together in subject. Each profile's `site.notes` gives the site its own subject. Before picking topics, read `history.json` of every site here: the same question is never answered on two of these websites.

Two sites are published with a button in the browser, because Claude cannot push to their repositories: defygroup-ai (staging branch `defy-website-sync` in farseev/defy) and impact-capital-vc (staging branch `impact-capital-sync` in this repository). The button is the workflow "Sync from staging branch" in each site's repository, and works in any Chrome signed in to GitHub as farseev. The branch `impact-capital-sync` holds website files only and is never merged into `main`.

## All sites run the same way

The owner decided on 30 December 2026 that all seven main sites run alike: same steps, same checks, same day, no special conditions for one site. Everything a run needs is in the site's `profile.json` and in the site's own repository. A run never needs a document from a Claude project, and never marks a site `blocked` because such a document cannot be read, or because a picture cannot be made. Notes in `runs/` from before that date that say otherwise are out of date.

The only difference is in the links:

| Site | Extra step before the translations are built |
|---|---|
| `accordion-sg` | `tools/crosslinks.py`: each article to the shop, the Score Library, videos and related articles |
| `orthodox-sg` | `tools/crosslinks.py`: each Reading to the calendar, fasting, Liturgy, Audio Bible or parishes, and to related Readings |

Pictures: a site whose articles each have their own picture gets a new one per article. Where a profile has `images`, it gives the style, sizes and spending limit; without a name in `approved_by`, make no paid pictures and use an existing one.

## Social listening

Decided on 3 January 2027, for all sixteen sites: when a connected browser is signed in to Brandwatch, a run looks at recent posts about the site's topics in several countries, and chooses topics and angles from what people struggle with (pains) and what makes them happy (joys). Nobody signed in: the run carries on without it. A site can set `listening` in its profile (`mode`, `countries`, `terms`). Never commit listening data, figures or posts here.

## Insight angles

The owner wants insight angles (`narratives` in `profile.json`) on by default, except for accordion-sg, faithdriven-sg and orthodox-sg, which he keeps off. Where a site has `mode: locked`, use the named workspace on the named connector when choosing topics.
Do not turn those three on unless he asks. A new site stays `off` only while no workspace covers its subject. Never use a client's workspace, and never publish anything marked QA-TEST.
