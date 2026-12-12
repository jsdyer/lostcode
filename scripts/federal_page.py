"""Build a static federal repository collection for readers and crawlers."""
from html import escape
import json
from urllib.parse import quote
from xml.etree import ElementTree as ET

from federal import DEPARTMENTS, github_path
from history import PAIRS

BASE = 'https://coolcode.ca/lostcode/'


def a(url, label):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'


def library_link(url):
    return a('../#origin=' + quote(url, safe=''), 'Look up archive visits')


def snapshot_label(record):
    if not record:
        return 'unchecked'
    return record['visit']['status'] if record['visit'] else 'missing'


def coverage(edition):
    if not edition:
        return '<p class="status">The next archive check is pending. Open any listing to look up live visits.</p>', ''
    partial = sum(snapshot_label(r)=='partial' for r in edition['records'])
    bars = []
    for dep in sorted(edition['departments'], key=lambda d: -d['matched']/max(d['total'],1)):
        amount = dep['matched']/max(dep['total'],1)
        bars.append(f"""<button type="button" class="coverage-row" data-dept="{escape(dep['id'])}" aria-pressed="false" disabled>
          <span>{escape(dep['name'])}</span><span class="bar" aria-hidden="true"><span style="width:{amount*100:.2f}%"></span></span>
          <span>{dep['matched']} of {dep['total']} · {amount:.0%}</span></button>""")
    years = ''.join(f'<button type="button" class="pill" data-year="{d["year"]}" aria-pressed="false" disabled>{d["year"]} · {d["matched"]}</button>' for d in edition['years'])
    view = f"""<section id="coverage" class="panel coverage" aria-labelledby="coverage-heading">
    <p class="eyebrow">Software Heritage · {edition['checked_at'][:10]} UTC</p>
    <h2 id="coverage-heading">{edition['matched']} of {edition['total']} listings had a full snapshot</h2>
    <p>Bars show the share of listings with a full snapshot in Software Heritage. Pick a department to see its projects.</p>
    <div class="coverage-bars">{''.join(bars)}</div>
    <div class="actions visit-years"><strong>Latest full snapshot by year</strong>{years}</div>
    <p class="fine">Select a year to see which projects the archive last captured then. A visit can find an unchanged copy, so the code itself may be older.</p>
    <details><summary>How did we check?</summary><p>Each week we check the latest visit with a snapshot at each known GitHub address, including older names. Each federal listing counts once. A full result at any checked address takes priority over partial results.</p><p>{partial} listings returned only a partial snapshot. A missing match can mean that the archive knows a different URL. A GitHub archive flag simply makes that repository read-only.</p>
    <p>Source · <a href="{escape(edition['source'])}">Software Heritage</a> · <a href="../data/heritage.json" download>Download the coverage records (JSON)</a></p></details></section>"""
    filters = """<label>Software Heritage<select id="filter-coverage">
    <option value="">All results</option><option value="full">Full snapshot</option><option value="partial">Partial only</option>
    <option value="missing">No snapshot at checked URLs</option></select></label>"""
    return view,filters


def card(row, match=None):
    listed = row['listed_url']
    current = row.get('current_url')
    source = 'https://github.com/canada-ca/ore-ero/blob/master/_data/code/federal/' + row['department'] + '.yml'
    label = state(row)
    links = [a(source, 'Federal catalogue record'), library_link(listed)]
    if current and current.lower() != listed.lower():
        links.append(a('../#origin=' + quote(current, safe=''), 'Look up current URL in the archive'))
    facts = [('Listed URL', a(listed, listed)), ('Catalogue metadata updated', escape(row['catalogue_updated']))]
    if row.get('listing_state') == 'different_id':
        facts.append(('Listed URL check', 'Now resolves to a different repository ID. The observation follows the previously recorded ID.'))
    elif row.get('listing_state') == 'unavailable':
        facts.append(('Listed URL check', 'GitHub did not return a public record at the listed path.'))
    if current:
        facts.extend([
            ('Last observed public URL', a(current, current)),
            ('GitHub repository ID', a('https://api.github.com/repositories/' + str(row['provider_id']), str(row['provider_id']))),
            ('Last public observation (UTC)', escape(row['last_public'][:10])),
        ])
        if row['status'] != 'public':
            facts.append(('Archive flag at last public observation', 'Archived' if row['archived'] else 'Unarchived'))
    else:
        facts.append(('Last public observation', 'None recorded by this collection'))
    if row.get('previous_urls'):
        facts.append(('Previously observed URLs', '<br>'.join(a(u, u) for u in row['previous_urls'])))
    status = snapshot_label(match)
    year = ''
    if match:
        visit = match['visit']
        if visit:
            stamp = escape(visit['date'][:10])
            year = stamp[:4] if status=='full' else ''
            facts.insert(0, ('Software Heritage', f'{status.title()} snapshot · {stamp} UTC · ' +
                           a('https://archive.softwareheritage.org/browse/snapshot/'+visit['snapshot']+'/', 'Open saved tree')))
            facts.insert(1,('Snapshot address',a(visit['origin'], visit['origin'])))
        else:
            facts.insert(0,('Software Heritage','No snapshot found at the checked addresses.'))
    summary = ''.join(f'<dt>{title}</dt><dd>{value}</dd>' for title, value in facts)
    anchor = f' id="repo-{row["department"]}-{row["provider_id"]}"' if row.get('provider_id') else ''
    return (f'<article{anchor} class="record federal-record" data-state="{label}" data-coverage="{status}" data-year="{year}" data-dept="{escape(row["department"])}">'
            f'<h2>{escape(row["name"])}</h2><p>{escape(DEPARTMENTS[row["department"]])} · <strong>{label}</strong></p>'
            f'<dl>{summary}</dl><div class="actions">{" · ".join(links)}</div></article>')


def state(row):
    if row['status'] != 'public':
        return 'Public lookup unavailable'
    return 'Archived on GitHub' if row['archived'] else 'Public, unarchived'


def build_collection(root, dist):
    data = json.loads((root / 'data/federal.json').read_text())
    rows = data['records']
    if not rows or not all(github_path(r['listed_url']) and r['department'] in DEPARTMENTS for r in rows):
        raise ValueError('Federal repository edition contains invalid records')
    target = dist / 'federal-repositories/index.html'
    counts = {name: sum(state(r) == name for r in rows) for name in
              ('Public, unarchived', 'Archived on GitHub', 'Public lookup unavailable')}
    heritage = root / 'data/heritage.json'
    edition = json.loads(heritage.read_text()) if heritage.is_file() else None
    index = {(r['department'], r['listed_url']):r for r in edition['records']} if edition else {}
    if edition and (edition['federal_checked_at'] != data['checked_at'] or
                    set(index) != {(r['department'],r['listed_url']) for r in rows}):
        raise ValueError('Mismatched federal and archive coverage editions')
    chart,filters = coverage(edition)
    replacements = {
        '{{COVERAGE}}': chart,
        '{{SNAPSHOT_FILTER}}': filters,
        '{{CHECKED}}': escape(data['checked_at'][:10]),
        '{{SUMMARY}}': (f'{len(rows)} listed repositories from {len(DEPARTMENTS)} departments. '
                        f'{counts["Public, unarchived"]} public and unarchived, {counts["Archived on GitHub"]} archived on GitHub, '
                        f'{counts["Public lookup unavailable"]} unavailable to the public lookup.'),
        '{{DEPARTMENTS}}': ''.join(f'<option value="{escape(k)}">{escape(v)}</option>' for k,v in DEPARTMENTS.items()),
        '{{STATES}}': ''.join(f'<option>{escape(k)}</option>' for k in counts),
        '{{CARDS}}': ''.join(card(r,index.get((r['department'],r['listed_url']))) for r in rows),
    }
    page = target.read_text()
    # Historical examples keep a working destination if the upstream catalogue retires a listing.
    for ident in (12762372, 116832024):
        if not any(r.get('provider_id') == ident and r['department'] == 'tbs-sct' for r in rows):
            page = page.replace(f'href="#repo-tbs-sct-{ident}"', f'href="https://api.github.com/repositories/{ident}"')
    for key, value in replacements.items():
        if key not in page:
            raise ValueError('Missing collection template value ' + key)
        page = page.replace(key, value)
    target.write_text(page)
    directory = dist / 'data'
    directory.mkdir(exist_ok=True)
    (directory/'federal.json').write_text(json.dumps(data, ensure_ascii=False) + '\n')
    (directory/'federal-status.json').write_text(json.dumps({'checked_at':data['checked_at'], 'count':len(rows)}) + '\n')
    if heritage.is_file():
        (directory/'heritage.json').write_bytes(heritage.read_bytes())
    sitemap = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for url in [BASE, BASE+'federal-repositories/', BASE+'time-machine/', *(BASE+'time-machine/'+s+'/' for s in PAIRS)]:
        ET.SubElement(ET.SubElement(sitemap, 'url'), 'loc').text = url
    ET.ElementTree(sitemap).write(dist/'sitemap.xml', encoding='utf-8', xml_declaration=True)
