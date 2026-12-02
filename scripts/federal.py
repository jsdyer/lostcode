"""Refresh selected federal Open Resource Exchange GitHub records, preserving identity."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = 'https://code.open.canada.ca/code.json'
GITHUB = 'https://api.github.com/'
DEPARTMENTS = {
    'eccc': 'Environment and Climate Change Canada',
    'ssc-spc': 'Shared Services Canada',
    'statcan': 'Statistics Canada',
    'tbs-sct': 'Treasury Board of Canada Secretariat',
    'tc': 'Transport Canada',
}


def github_path(value):
    url = urlsplit(value)
    path = url.path.rstrip('/').removesuffix('.git')
    if url.scheme != 'https' or url.netloc.lower() != 'github.com' or url.query or url.fragment:
        return None
    if any(part in ('.','..') for part in path.split('/')):
        return None
    return path[1:] if re.fullmatch(r'/[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+', path) else None


def fetch(url):
    headers = {'User-Agent': 'LostCode-Federal-Collection', 'Accept': 'application/json'}
    token = os.environ.get('GITHUB_TOKEN')
    if token and url.startswith(GITHUB):
        headers['Authorization'] = 'Bearer ' + token
    try:
        with urlopen(Request(url, headers=headers), timeout=30) as response:
            return json.load(response)
    except HTTPError as error:
        if url.startswith(GITHUB) and error.code == 404:
            return None
        raise


def check_public(response):
    if (not isinstance(response, dict) or type(response.get('id')) is not int or
            response['id'] < 1 or response.get('private') is not False or
            type(response.get('archived')) is not bool or not github_path(response.get('html_url', ''))):
        raise ValueError('GitHub returned an incomplete or non-public repository')
    return response


def observation(listed, previous, checked, read):
    path = github_path(listed)
    old_id = previous.get('provider_id')
    current = read(GITHUB + 'repos/' + path)
    if current is not None:
        check_public(current)
    listed_id = current['id'] if current else None
    listing_state = 'resolved' if listed_id else 'unavailable'
    if listed_id and old_id and listed_id != old_id:
        listing_state = 'different_id'
    # A different repository can later take an old owner/name. Follow the known ID.
    if old_id and (current is None or current['id'] != old_id):
        current = read(GITHUB + 'repositories/' + str(old_id))
        if current is not None and check_public(current)['id'] != old_id:
            raise ValueError('GitHub repository ID changed during lookup')
    if current is None:
        return {**previous, 'status': 'unavailable', 'listing_state': listing_state}
    url = current['html_url']
    aliases = list(previous.get('previous_urls', []))
    known = previous.get('current_url')
    if known and known != url and known not in aliases:
        aliases.append(known)
    if listed_id == current['id'] and listed.lower() != url.lower() and listed not in aliases:
        aliases.append(listed)
    changed_listing = {} if listing_state == 'resolved' else {'listing_state': listing_state}
    return {'status': 'public', **changed_listing, 'provider_id': current['id'], 'current_url': url,
            'archived': current['archived'], 'last_public': checked,
            'previous_urls': [alias for alias in aliases if alias != url]}


def collect(previous, checked, read=fetch):
    catalogue = read(CATALOGUE)['federal']
    previous_rows = previous.get('records', [])
    by_url = {(r['department'], r['listed_url'].lower()): r for r in previous_rows}
    rows, seen = [], set()
    for department in DEPARTMENTS:
        source = catalogue[department]
        if source.get('adminCode') != department or not source.get('releases'):
            raise ValueError('Federal source missing department ' + department)
        for item in source['releases']:
            url, name = item['repositoryURL']['en'], item['name']['en']
            if not github_path(url):
                continue
            key = (department, url.lower())
            if key in seen:
                raise ValueError('Duplicate departmental URL')
            seen.add(key)
            old = by_url.get(key, {})
            if not old:
                # When ORE edits its listed URL, only carry history across a proven ID match.
                candidates = [p for p in previous_rows if p['department'] == department and p['name'] == name and p.get('provider_id')]
                if len(candidates) == 1:
                    candidate = read(GITHUB + 'repos/' + github_path(url))
                    if candidate and check_public(candidate)['id'] == candidates[0]['provider_id']:
                        old = candidates[0]
            old_fields = {k: old[k] for k in ('provider_id','current_url','archived','last_public','previous_urls') if k in old}
            record = observation(url, old_fields, checked, read)
            rows.append({'department': department, 'name': name, 'listed_url': url,
                         'catalogue_updated': item['date']['metadataLastUpdated'], **record})
    if len({r['department'] for r in rows}) != len(DEPARTMENTS) or not any(r['status'] == 'public' for r in rows):
        raise ValueError('Incomplete federal directory or no publicly observed repositories')
    return {'checked_at': checked, 'records': sorted(rows, key=lambda r: (r['department'], r['name'].casefold()))}


def main():
    out = ROOT / 'data/federal.json'
    previous = json.loads(out.read_text()) if out.exists() else {}
    checked = datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
    edition = collect(previous, checked)
    tmp = out.with_suffix('.tmp')
    tmp.write_text(json.dumps(edition, ensure_ascii=False, indent=2) + '\n')
    tmp.replace(out)
    print(f"Observed {len(edition['records'])} listed repositories")


if __name__ == '__main__':
    main()
