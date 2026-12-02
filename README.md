# Lost Code

<!-- coolcode:guide -->
Search a project name or public repository URL, select an archive visit, and inspect its preserved branches or tags. A visit is an archive observation; missing or partial captures do not establish whether the source survives elsewhere.
The federal collection shows where each project was listed, where GitHub last observed it, and the repository ID. Open both archive searches if the recorded URLs differ.
<!-- /coolcode:guide -->

Find preserved source-code snapshots by repository URL, project name or partial repository path. Try MintChip by name, or open the archive history of Linux, PHP or DOOM directly. Select a crawl visit to inspect that snapshot's branches and tags. The official archive links open the preserved objects themselves.

The application runs entirely in the browser and fetches public origin, visit, and snapshot metadata from the Software Heritage API. Name search matches text in archived origin URLs and shows a page of up to eight candidate URLs. The first visit page shows up to 12 results, and additional pages are available up to 120 visits per view. Software Heritage provides the full search and archive views. Snapshot reference pages load when requested.

Visits are archive observations, and snapshot dates refer to capture activity. A missing origin or snapshot does not settle whether the code survives elsewhere. Some origins were partially captured, and some archive URLs are recorded under a different spelling or canonical host.

## Build

Run `python3 scripts/build.py` and serve the resulting `dist/` directory over HTTP. For example, run `python3 -m http.server --directory dist 8000`. Site assets use relative paths for GitHub Pages project subdirectories.

The site sends submitted queries and URLs to Software Heritage. Use public repository URLs without credentials or tokens.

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
