from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from federal_page import coverage
from heritage import addresses, collect, read_latest, ServiceError, visit

A = 'https://github.com/one/tools'
B = 'https://github.com/two/tools'
T = '2025-05-09T02:00:00Z'


def result(url, status='full'):
    return dict(origin=url, snapshot='b'*40, date=T, status=status)


class Heritage(unittest.TestCase):
    def test_latest_address_and_listing_not_counted_twice(self):
        rows = [{'department':'eccc', 'listed_url':A,'current_url':B,'previous_urls':[A]},
                {'department':'statcan', 'listed_url':B}]
        read = Mock(side_effect=[result(B, 'partial'),result(A)])
        d = collect({'records':rows,'checked_at':T}, T, read)
        self.assertEqual(read.call_count,2)
        self.assertEqual((d['total'],d['matched']), (2,1))
        self.assertEqual(d['years'],[{'year':2025,'matched':1}])
        self.assertEqual(d['records'][0]['visit']['origin'],A)
        self.assertEqual(d['departments'][0]['matched'],1)
        self.assertEqual(addresses({**rows[0],'listing_state':'different_id'}), [B])

    def test_chart_groups_full_visits_only(self):
        rows = [{'department':'eccc','listed_url':A}, {'department':'tc','listed_url':B}]
        d = collect({'records':rows,'checked_at':T}, T, lambda url:result(A) if url == A else None)
        chart, filters = coverage(d)
        self.assertIn('1 of 2 listings', chart)
        self.assertIn('data-dept="eccc"', chart)
        self.assertIn('2025 · 1', chart)
        self.assertIn('value="missing"', filters)
        self.assertNotIn('data-year', coverage(None)[0])

    def test_no_false_absence(self):
        with self.assertRaises(ServiceError):
            collect({'records':[{'department':'eccc','listed_url':A}],'checked_at':T},T,lambda url:None)
        with self.assertRaises(ValueError):
            visit(result(A),B)
        with self.assertRaises(ValueError):
            visit({**result(A), 'snapshot':'not-a-hash'},A)

    @patch('heritage.time.sleep')
    @patch('heritage.HTTPSConnection')
    def test_no_redirect_no_html_no_raw_error(self, connection, sleep):
        raw=connection.return_value.getresponse.return_value
        for error in (302, 401, 429):
            raw.status=error
            with self.assertRaisesRegex(ServiceError, str(error)):
                read_latest(A,'example')
        raw.status=404
        raw.getheader.return_value='text/html'
        with self.assertRaises(ServiceError):
            read_latest(A,'example')
        raw.getheader.return_value='application/json'
        raw.read.return_value=b'{"reason":"unknown origin"}'
        self.assertIsNone(read_latest(A,'example'))
        self.assertEqual(connection.call_args.args[0],'archive.softwareheritage.org')
        self.assertEqual(connection.return_value.request.call_args.kwargs['headers']['Authorization'],'Bearer example')
        with self.assertRaises(ValueError):
            read_latest('https://example.org/other','example')
