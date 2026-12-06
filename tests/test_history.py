import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from history import PAIRS, compare, tree
from history_page import load, render, url


class History(unittest.TestCase):
    def test_identity_uses_content_and_exact_path(self):
        rows = compare({'a': (0,'x'), 'b': (4,'y'), 'C': (3,'z')},
                       {'a': (0,'x'), 'b': (4,'w'), 'c': (3,'z')})
        self.assertEqual({r[0]:r[3] for r in rows}, {'a':'same','b':'different','C':'left','c':'right'})
        self.assertEqual(rows[0][1:3],[0,0])

    def test_rejects_incomplete_and_wrong_trees(self):
        for sha,truncated in [('bad',False), ('ok',True)]:
            fetch = Mock(side_effect=[dict(sha='a',tree=dict(sha='ok')),dict(sha=sha,truncated=truncated,tree=[])])
            with self.assertRaisesRegex(ValueError,'Incomplete'):
                tree('test/project','a','',fetch)

    def test_subdirectory_and_non_files(self):
        fetch = Mock(side_effect=[
            dict(sha='a',tree=dict(sha='root')),
            dict(sha='root',truncated=False,tree=[dict(path='init',type='tree',sha='sub')]),
            dict(sha='sub',truncated=False,tree=[dict(type='tree'),dict(type='commit'),
                 dict(type='blob',path='empty',size=0,sha='zero')])])
        self.assertEqual(tree('test/project','a','init',fetch), {'empty':(0,'zero')})
        self.assertTrue(fetch.call_args.args[0].endswith('/trees/sub?recursive=1'))

    def test_reviewed_counts_and_static_originals(self):
        expected = {'apollo':(86,91,51,0), 'dos':(35,156,10,0), 'git':(11,433,9,0),
                    'linux':(12,12,10,0), 'wordpress':(161,753,70,0), 'python':(805,2805,433,96),
                    'php':(984,3578,480,93)}
        self.assertEqual(set(expected),set(PAIRS))
        paths = {x['path'] for x in json.loads((ROOT/'tool.json').read_text())['use_cases']}
        for slug,(_,repo,a,b) in PAIRS.items():
            rows = load(slug)
            self.assertEqual((sum(r[1] is not None for r in rows),sum(r[2] is not None for r in rows),
                              sum(r[3]=='different' for r in rows),sum(r[3]=='same' for r in rows)),expected[slug])
            self.assertIn('time-machine/'+slug+'/',paths)
            html = render(slug)
            for side in (a,b):
                self.assertIn(url(repo,side),html)
                self.assertIn('/blob/'+side[1]+'/',html)
            self.assertIn('href="./files.json"',html)

    def test_quoted_file_link(self):
        self.assertEqual(url('foo/bar',('label','abc','dir'),'a b/#.c'),
                         'https://github.com/foo/bar/blob/abc/dir/a%20b/%23.c')
