"""Rebuild fixed historical file inventories. Never run as part of the weekly collection."""
from functools import lru_cache
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data' / 'history'
DOS = '2d04cacc5322951f187bb17e017c12920ac8ebe2'
APOLLO = 'e7576d50f7c279a707cfaa71be2020592dbf43a8'
# Each side is (label, exact Git revision, directory relative to the repository).
PAIRS = {
    'apollo': ('Apollo 11', 'chrislgarry/Apollo-11',
               ('Command module', APOLLO, 'Comanche055'), ('Lunar module', APOLLO, 'Luminary099')),
    'dos': ('MS-DOS', 'microsoft/MS-DOS',
            ('DOS 1.25', DOS, 'v1.25'), ('DOS 2.0', DOS, 'v2.0')),
    'git': ('Git', 'git/git',
            ('First commit', 'e83c5163316f89bfbde7d9ab23ca2e25604af290', ''),
            ('Git 1.0.0', 'c2f3bf071ee90b01f2d629921bb04c4f798f02fa', '')),
    'linux': ('Linux startup', 'torvalds/linux',
              ('Linux 2.6.12', '9ee1c939d1cb936b1f98e8d81aeffab57bae46ab', 'init'),
              ('Linux 6.0', '4fe89d07dcc2804c8b562f6c7896a45643d34b2f', 'init')),
    'wordpress': ('WordPress', 'WordPress/WordPress',
                  ('WordPress 1.5', '9e03957ccabc7c18521090d01e4ed717d73edc8d', ''),
                  ('WordPress 3.0', '8c9a152a59ee53696ea52adb13c1fa9ced8e7c96', '')),
    'python': ('Python', 'python/cpython',
               ('Python 1.0.1', 'd9193c67d66c63e329d01cea009bace2ae67480e', ''),
               ('Python 2.0', 'ff139a8a44d079a8261292044c82f128343fea09', '')),
    'php': ('PHP', 'php/php-src',
            ('PHP 4.0.0', 'bebb83af0fc3677ac7cf3de360ede344d9fcacbf', ''),
            ('PHP 5.0.0', '2c1949d4e7fb4248c2a6b95b45094951c3607c8d', '')),
}


@lru_cache
def read(url):
    with urlopen(Request(url, headers={'User-Agent': 'CoolCode-LostCode/1.0'}), timeout=90) as response:
        return json.load(response)


def tree(repo, rev, directory, fetch=read):
    root = f'https://api.github.com/repos/{repo}/git/'
    commit = fetch(root + 'commits/' + rev)
    if commit['sha'] != rev:
        raise ValueError('Unexpected revision')
    sha = commit['tree']['sha']
    if directory:
        # Resolve the exact subtree before recursion. The full Linux tree can be truncated.
        parent = fetch(root + 'trees/' + sha)
        if parent['truncated'] or parent['sha'] != sha:
            raise ValueError('Invalid parent tree')
        sha = next(x['sha'] for x in parent['tree'] if x['type'] == 'tree' and x['path'] == directory)
    data = fetch(root + 'trees/' + sha + '?recursive=1')
    if data['truncated'] or data['sha'] != sha:
        raise ValueError('Incomplete or unexpected tree')
    rows = [x for x in data['tree'] if x['type'] == 'blob']
    entries = {x['path']: (x['size'], x['sha']) for x in rows}
    if not entries or len(entries) != len(rows):
        raise ValueError('Empty or duplicate tree')
    return entries


def compare(left, right):
    rows = []
    for path in sorted(left.keys() | right.keys(), key=lambda s: (s.lower(), s)):
        a, b = left.get(path), right.get(path)
        state = 'right' if a is None else 'left' if b is None else 'same' if a[1] == b[1] else 'different'
        rows.append([path, a and a[0], b and b[0], state])
    return rows


def rebuild():
    output = {}
    for slug, (_, repo, a, b) in PAIRS.items():
        rows = compare(tree(repo, *a[1:]), tree(repo, *b[1:]))
        output[slug] = '[\n' + ',\n'.join(json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in rows) + '\n]\n'
        print(slug, len(rows), flush=True)
    OUT.mkdir(exist_ok=True)
    for slug, text in output.items():
        (OUT / (slug + '.json')).write_text(text, encoding='utf-8')


if __name__ == '__main__':
    rebuild()
