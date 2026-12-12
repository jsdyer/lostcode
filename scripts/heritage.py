"""Check saved federal GitHub addresses against Software Heritage. No source downloads."""
from collections import Counter
from datetime import datetime, timezone
from http.client import HTTPSConnection
from pathlib import Path
import json
import os
import re
import sys
import time

from federal import DEPARTMENTS, ROOT, github_path

HOST = 'archive.softwareheritage.org'
USER_AGENT = 'CoolCode-LostCode/1.0 (+https://coolcode.ca/lostcode/)'


class ServiceError(Exception):
    """Safe external service message without request details."""


def read_latest(url, token):
    """Use a fixed TLS host, no redirects, no author data or response-body logging."""
    if not github_path(url):
        raise ValueError('Invalid repository URL')
    path = '/api/1/origin/' + url + '/visit/latest/?require_snapshot=true'
    for attempt in range(3):
        time.sleep(1 + 3*attempt)
        client = HTTPSConnection(HOST, timeout=20)
        try:
            client.request('GET', path, headers={'User-Agent': USER_AGENT, 'Accept': 'application/json',
                                                  'Authorization': 'Bearer ' + token})
            result = client.getresponse()
            if result.status in (502, 503, 504) and attempt < 2:
                continue
            if result.status not in (200, 404):
                raise ServiceError(f'Archive returned HTTP {result.status}. Retaining the previous edition.')
            if 'application/json' not in result.getheader('Content-Type', '').lower():
                raise ServiceError('Archive returned an unexpected format.')
            value = json.loads(result.read(65536))
            if result.status == 404 and isinstance(value, dict):
                return None
            if not isinstance(value, dict) or 'snapshot' not in value:
                raise ServiceError('Unexpected archive visit response.')
            return value
        except (OSError, TimeoutError):
            if attempt == 2:
                raise ServiceError('Archive network error.') from None
        finally:
            client.close()


def addresses(item):
    # A reused path can belong to an entirely different GitHub repository.
    paths = [item.get('current_url'), item['listed_url'], *item.get('previous_urls', [])]
    if item.get('listing_state') == 'different_id':
        paths = [item.get('current_url')]
    return list(dict.fromkeys(v for v in paths if v and github_path(v)))


def visit(raw, url):
    if raw is None:
        return None
    if raw.get('origin') != url or not re.fullmatch(r'[0-9a-f]{40}', raw.get('snapshot') or ''):
        raise ValueError('Invalid snapshot or origin')
    if raw.get('status') not in ('full', 'partial'):
        raise ValueError('Unexpected visit status')
    stamp = datetime.fromisoformat(raw['date'].replace('Z', '+00:00'))
    if not stamp.tzinfo:
        raise ValueError('Missing archive time zone')
    return {'origin': url, 'snapshot': raw['snapshot'], 'status': raw['status'],
            'date': stamp.astimezone(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')}


def collect(federal, checked, read):
    rows, seen = [], {}
    for item in federal['records']:
        urls = addresses(item)
        if not urls or item['department'] not in DEPARTMENTS:
            raise ValueError('Uncheckable listing')
        for url in urls:
            if url not in seen:
                seen[url] = visit(read(url), url)
        # Save just the newest full result per listing, or the partial result if that is all we have.
        best = max((seen[url] for url in urls if seen[url]), default=None,
                   key=lambda v: (v['status'] == 'full', v['date']))
        rows.append({'department': item['department'], 'listed_url': item['listed_url'],
                     'origins': urls, 'visit': best})
    if not any(v for v in seen.values()):
        raise ServiceError('No archive snapshots returned. Check service availability before replacing the edition.')
    def totals(records):
        return {'total': len(records), 'matched': sum(bool(v['visit']) and v['visit']['status']=='full' for v in records)}
    counts = Counter(v['visit']['date'][:4] for v in rows if v['visit'] and v['visit']['status']=='full')
    return {'checked_at': checked, 'federal_checked_at': federal['checked_at'],
            'source': 'https://archive.softwareheritage.org/api/1/origin/visit/latest/doc/',
            'measure': 'Federal GitHub listings with a full visit among the latest snapshot results at checked addresses',
            **totals(rows),
            'departments': [{'id':key,'name':label,**totals([r for r in rows if r['department']==key])}
                            for key,label in DEPARTMENTS.items()],
            'years': [{'year': int(y), 'matched':count} for y,count in sorted(counts.items())],
            'records': rows}


def main():
    token = os.environ.get('SOFTWARE_HERITAGE_TOKEN','').strip()
    if not token:
        raise ServiceError('Software Heritage credential unavailable.')
    source = ROOT / 'data/federal.json'
    stamp = datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
    edition = collect(json.loads(source.read_text()), stamp, lambda url:read_latest(url, token))
    target = ROOT / 'data/heritage.json'
    tmp = target.with_suffix('.tmp')
    tmp.write_text(json.dumps(edition, ensure_ascii=False, indent=2)+'\n')
    tmp.replace(target)
    print(f"Software Heritage full snapshot matches: {edition['matched']} of {edition['total']} listings.")


if __name__ == '__main__':
    try:
        main()
    except ServiceError as exc:
        sys.exit(str(exc))
    except Exception:
        sys.exit('Archive check failed validation. Retaining the previous edition.')
