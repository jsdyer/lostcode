from pathlib import Path
import json
import sys
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from federal import DEPARTMENTS, collect, github_path, observation
from federal_page import card

OLD = 'https://github.com/old/project'
NEW = 'https://github.com/new/project'
DAY = '2026-01-02T00:00:00Z'
LATER = '2026-01-09T00:00:00Z'


def response(ident, url, archived=False):
    return {'id': ident, 'html_url': url, 'private': False, 'archived': archived}


class Observations(unittest.TestCase):
    def test_redirect_observation_and_archive_flag(self):
        observed = observation(OLD, {}, DAY, Mock(return_value=response(41, NEW, True)))
        self.assertEqual(observed['previous_urls'], [OLD])
        self.assertEqual(observed['current_url'], NEW)
        self.assertEqual(observed['last_public'], DAY)
        self.assertTrue(observed['archived'])

    def test_transferred_or_reused_handle(self):
        old = observation(OLD, {}, DAY, Mock(return_value=response(41, OLD)))
        fetch = Mock(side_effect=[response(77, OLD), response(41, NEW)])
        current = observation(OLD, old, LATER, fetch)
        self.assertTrue(fetch.call_args_list[-1].args[0].endswith('/repositories/41'))
        self.assertEqual((current['current_url'], current['provider_id'], current['previous_urls']), (NEW, 41, [OLD]))
        self.assertEqual(current['listing_state'], 'different_id')

    def test_404_never_advances_last_public(self):
        old = observation(OLD, {}, DAY, Mock(return_value=response(41, OLD)))
        missing = observation(OLD, old, LATER, Mock(return_value=None))
        self.assertEqual((missing['status'], missing['last_public']), ('unavailable', DAY))
        self.assertEqual(missing['provider_id'], 41)
        first = observation(OLD, {}, DAY, Mock(return_value=None))
        self.assertNotIn('last_public', first)
        self.assertNotIn('archived', first)

    def test_error_or_private_aborts(self):
        for read in (Mock(side_effect=TimeoutError), Mock(return_value=dict(response(41, OLD), private=True))):
            with self.assertRaises((TimeoutError, ValueError)):
                observation(OLD, {}, DAY, read)
        with self.assertRaises(KeyError):
            collect({}, DAY, Mock(return_value={'federal': {}}))

    def test_only_https_github_origins(self):
        self.assertEqual(github_path(OLD+'.git/'), 'old/project')
        for u in ['https://gitlab.com/a/b','https://github.com/a/b/issues','http://github.com/a/b',
                  'https://github.com/a/b?token=x','https://github.com/../bad']:
            self.assertIsNone(github_path(u))

    def test_catalogue_edit_follows_the_same_public_id(self):
        prior = {'name':'Project','listed_url':OLD, 'department':'tc', **observation(OLD, {}, DAY, Mock(return_value=response(41, OLD)))}
        fake = {'federal': {key: {'adminCode':key, 'releases':[{
            'repositoryURL':{'en': NEW if key == 'tc' else 'https://github.com/example/' + key},
            'name':{'en':'Project'}, 'date':{'metadataLastUpdated':'2025-12-03'}}]} for key in DEPARTMENTS}}
        def read(url):
            if url.endswith('/code.json'):
                return fake
            if url.endswith('/new/project'):
                return response(41, NEW)
            return response(70, 'https://github.com/example/' + url.rsplit('/', 1)[1])
        edition = collect({'records':[prior]}, LATER, read)
        row = next(r for r in edition['records'] if r['department'] == 'tc')
        self.assertEqual((row['provider_id'], row['current_url'], row['previous_urls']), (41, NEW, [OLD]))

    def test_committed_edition_has_source_and_escaped_details(self):
        rows = json.loads((ROOT/'data/federal.json').read_text())['records']
        self.assertEqual({r['department'] for r in rows}, set(DEPARTMENTS))
        for row in rows:
            self.assertTrue(github_path(row['listed_url']))
            if row['status'] == 'public':
                self.assertIsInstance(row['archived'], bool)
                self.assertGreater(row['provider_id'], 0)
                self.assertTrue(row['last_public'].endswith('Z'))
        html = card(dict(rows[0], name='<img>'))
        self.assertIn('&lt;img&gt;', html)
        self.assertNotIn('<img>', html)
        self.assertIn('Look up archive visits', html)
