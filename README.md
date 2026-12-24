# Lost Code

<!-- coolcode:guide -->
Open the software time machine to compare Apollo 11’s two computers, find a donkey game in MS-DOS or browse Git’s first 11 files. Select a chart label to filter paths, then open either copy. Choose two archive visits and compare Git branches or tags. Follow a changed reference into each saved copy. A repeated snapshot ID means the visits recorded the same references. Open Canadian archive coverage and choose a department or visit year to see which federal projects have a full Software Heritage snapshot. Follow a saved tree link to inspect the actual copy.
<!-- /coolcode:guide -->

Find preserved source-code snapshots by repository URL, project name or partial repository path. Try MintChip by name, or open the archive history of Linux, PHP or DOOM directly. Select a crawl visit to inspect that snapshot's branches and tags. The official archive links open the preserved objects themselves.

The live lookup runs entirely in the browser and fetches public origin, visit, and snapshot metadata from the Software Heritage API. Name search matches text in archived origin URLs and shows a page of up to eight candidate URLs. The first visit page shows up to 12 results, and additional pages are available up to 120 visits per view. Software Heritage provides the full search and archive views. Snapshot reference pages load when requested.

Visits are archive observations, and snapshot dates refer to capture activity. A missing origin or snapshot does not settle whether the code survives elsewhere. Some origins were partially captured, and some archive URLs are recorded under a different spelling or canonical host.

## Comparing two visits

Choose a public origin with at least two visits linked to snapshots. Select visits A and B, then compare the first page of references, Git branches or Git tags. The controls initially choose a pair of distinct snapshots when possible. Equal snapshot IDs require no further request. Otherwise, each comparison requests at most two [snapshot pages](https://docs.softwareheritage.org/devel/swh-web/uri-scheme-api-snapshot.html) in sequence. The browser reuses up to 20 pages in memory until the next lookup. Nothing is added to the scheduled collector.

Each side requests up to 24 names starting at the selected prefix. Only matching prefixes appear. The table joins exact reference names and compares both target type and target value. An alias compares its referenced name. A changed target alone gives no file count. A partial visit, missing target or page boundary can leave names unresolved. A reference absent from one page cannot establish deletion. See the [Software Heritage data model](https://docs.softwareheritage.org/devel/swh-model/data-model.html) and [origin visit API](https://docs.softwareheritage.org/devel/swh-web/uri-scheme-api-origin.html).

Run `node --test tests/visits.test.mjs` for comparison rules. The browser check exercises repeated and distinct snapshots, partial results, tags, caching and rate limiting with offline fixtures at two screen widths.

## Software time machine

The [seven comparisons](https://coolcode.ca/lostcode/time-machine/) use fixed revisions. [Apollo 11](https://coolcode.ca/lostcode/time-machine/apollo/) compares two transcribed folders from the same mission. [MS-DOS](https://coolcode.ca/lostcode/time-machine/dos/) compares two sets of preserved materials from Microsoft. Linux covers the kernel init directory only. Git, Python, PHP and WordPress use whole repository trees. Each page links directly to the pinned GitHub folders and files. Queries, filters and page numbers travel with the selection link. Summary counts and featured file links also work without JavaScript.

Run `python3 scripts/history.py` only to reproduce the fixed file inventories. It reads GitHub’s public Git commit and tree endpoints, refuses truncated trees and writes JSON to `data/history/` after every comparison succeeds. Revisions and folder names are in `scripts/history.py`. Review the accompanying questions and counts in `scripts/history_page.py` and tests when changing them. Ordinary builds and the weekly collector use the checked-in inventories. No GitHub or Software Heritage request is needed to browse them.

Each JSON row contains a case-sensitive relative path, the two byte counts (null for absence) and one of left, right, same or different. Git blob IDs identify matching contents at the same path. File permissions are ignored. Blobs include documents, binaries and symlink contents. Submodule links and directory entries are excluded. A move appears at two paths. These listings cannot establish how much behaviour changed or whether a particular file shipped.

## Build

Run `python3 scripts/build.py` and serve the resulting `dist/` directory over HTTP. For example, run `python3 -m http.server --directory dist 8000`. Site assets use relative paths for GitHub Pages project subdirectories.

The live archive lookup sends submitted queries and URLs to Software Heritage. The time machine filters saved inventories in the browser. Use public repository URLs without credentials or tokens.

## Sources

- [Software Heritage](https://www.softwareheritage.org/)
- [Software Heritage API](https://archive.softwareheritage.org/api/1/)
- [Software Heritage origin search API](https://archive.softwareheritage.org/api/1/origin/search/doc/)
- [Software Heritage archive FAQ](https://www.softwareheritage.org/software-heritage-faq/)


## Federal repository collection

The [federal collection](https://coolcode.ca/lostcode/federal-repositories/) uses the federal section of the [Open Resource Exchange code feed](https://code.open.canada.ca/code.json). It includes all HTTPS GitHub repository listings from Environment and Climate Change Canada, Shared Services Canada, Statistics Canada, the Treasury Board of Canada Secretariat and Transport Canada. These are reporting departments and can include projects hosted by other organizations. Entries on other hosting services are outside this collection.

The [ckanext-scheming record](https://coolcode.ca/lostcode/federal-repositories/#repo-tbs-sct-12762372) connects the federal listing to a different canonical GitHub URL. Each record keeps its catalogue metadata date, current check, public repository ID, latest observed canonical URL, prior observed URLs, latest publicly observed archive flag and last successful observation. The archive links query Software Heritage separately.

Run `python3 scripts/federal.py` to build a new collection from the official JSON feed and GitHub REST repository metadata. The scheduled workflow sends its repository token only to GitHub. Local runs can set GITHUB_TOKEN to use authenticated rate limits. An HTTP 404 with no public match for the known ID marks a lookup as unavailable and preserves previous public facts. A transport or service error aborts the refresh and leaves the saved edition intact. The weekly Pages workflow runs on Tuesdays at 10:37 UTC, tests and saves the edition, and deploys it in the same run. Manual dispatch also refreshes. Push builds read the committed edition offline. The schedule guard renews the Pages and guard workflows. The [collection health file](https://coolcode.ca/lostcode/data/federal-status.json) reports the last successful collection time and number of listed records. Live Software Heritage lookups run in the browser.

Run `python3 -m unittest discover -s tests -v` before building. For the browser regression check, install Playwright, point `CHROMIUM_PATH` to a Chromium executable and run `python3 tests/browser.py` after the build.

## Software Heritage coverage

The existing Tuesday refresh also checks the [latest visit API](https://archive.softwareheritage.org/api/1/origin/visit/latest/doc/) for each distinct listed, observed and previous public GitHub address. This uses the repository Actions secret `SOFTWARE_HERITAGE_TOKEN` as a bearer token only in the collector. To run just this part, dispatch the Pages workflow on main with `heritage_only` enabled. Ordinary builds and visitor lookups need no credential.

Each check asks for the most recent visit with a snapshot. A listing counts once if at least one checked address returns a full visit. Year groups use the newest matching visit in UTC. These are snapshot dates and cannot establish when a project was written or how complete its history is. A partial visit or a missing address does not rule out other captures. Reassigned paths are excluded when GitHub reports a new ID. The [coverage file](https://coolcode.ca/lostcode/data/heritage.json) stores identifiers, dates, visit status and counts. No source files, author lists or visitor requests are collected. The collector follows [Software Heritage’s API terms](https://www.softwareheritage.org/legal/api-terms-of-use/), sends sequential requests and stops on access or rate-limit errors. Failed checks retain the previous saved edition.
