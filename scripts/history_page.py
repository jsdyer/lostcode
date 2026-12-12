"""Render linked project guides from reviewed, version-pinned file inventories."""
from collections import Counter
from html import escape as e
import json
from urllib.parse import quote
from history import OUT, PAIRS
from federal_page import BASE, a

GUIDES = {
    'apollo': (
        'Did both Apollo 11 spacecraft run the same software?',
        'Compare the command and lunar modules',
        'The two computers had different jobs. One stayed in lunar orbit while the other helped land the spacecraft. In the transcribed listings, 51 files have matching names. All 51 differ in content, though even a comment counts as a difference.',
        [('LUNAR_LANDING_GUIDANCE_EQUATIONS.agc', 'Where is the landing code?', 'Only the lunar folder has a file with this name. Open it and look for the notes beside the instructions.'),
         ('ALARM_AND_ABORT.agc', 'What happens when something goes wrong?', 'Both folders have an alarm file. Open each copy and compare the comments and sizes.'),
         ('ENTRY_LEXICON.agc', 'What about the trip back?', 'This entry file appears on the command side. Compare the two folders by searching for “entry” below.')],
        'These are modern transcriptions of historical listings. Differences in comments, spacing and transcription count. This comparison cannot establish which machine instructions flew.'),
    'dos': (
        'Was there a donkey game in MS-DOS?',
        'Find the game, a mortgage calculator and the command prompt',
        'Microsoft’s preserved DOS 1.25 folder contains a donkey game, a mortgage calculator and a music example alongside disk utilities. Open the old command interpreter too. Its binary more than tripled in size between these two folders.',
        [('bin/DONKEY.BAS', 'Find the donkey', 'This 3,584-byte BASIC game is stored in tokenized form. GitHub may show a binary file notice. Search for .BAS below to find its neighbours.'),
         ('bin/COMMAND.COM', 'How big was the command interpreter?', 'Compare the two program files. The larger one still takes fewer than 16,000 bytes.'),
         ('source/COMMAND.ASM', 'Read the human-written instructions', 'Open the assembly files. This one source file got smaller even as the program file grew.')],
        'Microsoft preserved different material for each version, including documents and binaries. A missing path here cannot tell us what shipped on every disk.'),
    'git': (
        'How small was Git when it started?',
        'Open all 11 files in the first commit',
        'The first commit on April 7, 2005 contained just 11 files. By the 1.0.0 revision that December, the tree held 433. Compare the instructions people read when they first tried Git.',
        [('README', 'How did the author introduce Git?', 'Read the opening of each README and see how the explanation grew.'),
         ('commit-tree.c', 'Where did Git make a commit?', 'This file appears in both trees. Compare the two versions of the code.'),
         ('Documentation/git-clone.txt', 'When could you read the cloning instructions?', 'This manual page appears in the later tree. Try “Documentation/” to see other commands.')],
        'The two endpoints do not tell us the first day a feature worked. Counts include tests and documentation.'),
    'linux': (
        'What changed when Linux starts up?',
        'See how 12 startup files changed over 17 years',
        'The Linux init folder held 12 files in both of these revisions, from 2005 and 2022. The equal totals hide changes. Ten paths appear in both folders, but none of those ten files stayed byte-for-byte identical.',
        [('main.c', 'Where does the kernel get going?', 'Open either copy and find start_kernel. Compare the steps around it.'),
         ('initramfs.c', 'Where does the early filesystem come from?', 'Look for the routines that unpack an archive during startup.'),
         ('init_task.c', 'Which files only show up on one side?', 'This path appears in the later folder. Use the filters to find its companions.')],
        'This covers only the top-level init directory in the kernel source. Other parts of startup live elsewhere.'),
    'wordpress': (
        'How much did the WordPress login page grow?',
        'Compare the login page and look inside the themes',
        'The familiar wp-login.php path appears in both versions. Its file grew from 9,409 to 26,059 bytes. Follow the same path through the two releases, then explore the themes included with each one.',
        [('wp-login.php', 'Where is the login page?', 'Compare the two files behind the familiar address.'),
         ('wp-content/themes/twentyten/style.css', 'What did a bundled theme look like?', 'Read the Twenty Ten style sheet. Search for themes/ to compare the folders.'),
         ('wp-settings.php', 'What gets loaded?', 'Look at the names of the files this script brings in.')],
        'The files describe these two WordPress distributions. Individual sites may use different themes, plugins and login pages.'),
    'python': (
        'Which Python files survived unchanged?',
        'Find 96 matching files across two early versions',
        'Between the 1.0.1 and 2.0 trees, 96 paths retained the exact same file contents. Try the matching files filter, or look at what appeared in the standard library.',
        [('Demo/classes/Vec.py', 'Find an unchanged example', 'The same vector example appears in both editions, down to the last byte.'),
         ('Lib/zipfile.py', 'Where did ZIP support live?', 'Look for the code that reads a ZIP archive in the later tree.'),
         ('Lib/os.py', 'What changed in a familiar module?', 'Compare the operating system helpers under the same filename.')],
        'These are CPython repository trees. Examples, tests, documentation and platform files all contribute to the totals.'),
    'php': (
        'What came with early PHP?',
        'Trace the PHP engine and its extensions',
        'Compare the 4.0.0 and 5.0.0 source trees. Look in ext/ for the add-ons bundled with the source, from database support to XML.',
        [('main/main.c', 'Where does a request start?', 'Search each file for php_request_startup and compare the surrounding routines.'),
         ('ext/mysql/php_mysql.c', 'How did PHP talk to MySQL?', 'The extension has a file at this path in both versions.'),
         ('ext/simplexml/simplexml.c', 'Where is SimpleXML?', 'This file only appears on the PHP 5 side. Search for simplexml to see nearby examples and tests.')],
        'An extension in a source tree does not tell us whether a particular server had it installed or enabled.'),
}


def url(repo, side, path=None):
    _, rev, directory = side
    location = '/'.join(quote(part, safe='/') for part in (directory, path) if part)
    kind = 'blob' if path is not None else 'tree'
    return f'https://github.com/{repo}/{kind}/{rev}' + ('/' + location if location else '')


def states(left, right):
    return dict(left=left+' only', right=right+' only', different='Both · different contents', same='Both · identical contents')


def load(slug):
    rows = json.loads((OUT / (slug+'.json')).read_text())
    paths = set()
    for path, x, y, state in rows:
        if not path or path in paths or any(p in ('', '.', '..') for p in path.split('/')):
            raise ValueError('Invalid file path')
        paths.add(path)
        if any(n is not None and (type(n) is not int or n < 0) for n in (x, y)):
            raise ValueError('Invalid size')
        if (x is None, y is None) != {'left': (False, True), 'right': (True, False),
                                      'same': (False, False), 'different': (False, False)}[state] or (state == 'same' and x != y):
            raise ValueError('Inconsistent comparison')
    if not all(item[0] in paths for item in GUIDES[slug][3]):
        raise ValueError('Featured path missing in '+slug)
    return rows


def shelf(prefix):
    return ''.join(f'<a class="shelf-item" href="{prefix}{slug}/"><strong>{e(pair[0])}</strong>'
                   f'<span>{e(GUIDES[slug][1])} →</span></a>' for slug, pair in PAIRS.items())


def bars(rows, labels):
    counts = Counter(row[3] for row in rows)
    shared = counts['same'] + counts['different']
    maximum = max(counts['left'], counts['right']) + shared
    html = ''
    for key in ('left', 'right'):
        count = shared + counts[key]
        segments = ''.join(f'<i class="{k}" style="width:{counts[k]/maximum*100:.6f}%"></i>'
                           for k in ('same', 'different', key))
        label = labels[key].removesuffix(' only')
        html += (f'<div class="scale-label"><strong>{e(label)}</strong><b>{count:,} files</b></div>'
                 f'<div class="scale" aria-hidden="true">{segments}</div>')
    legend = ''.join(f'<a class="key {k}" href="?show={k}#files"><b>{counts[k]:,}</b> · {e(label)}</a>'
                     for k, label in labels.items() if counts[k])
    return html + f'<div class="legend">{legend}</div>'


def render(slug):
    title, repo, left, right = PAIRS[slug]
    question, subtitle, intro, picks, caution = GUIDES[slug]
    rows = load(slug)
    lookup = {r[0]: r for r in rows}
    labels = states(left[0], right[0])
    guided = ''
    for path, heading, explanation in picks:
        _, x, y, state = lookup[path]
        links = ''.join(a(url(repo, side, path), f'{side[0]} · {size:,} bytes ↗')
                        for side, size in ((left, x), (right, y)) if size is not None)
        guided += (f'<article class="record"><h3>{e(heading)}</h3><code>{e(path)}</code>'
                   f'<p>{e(explanation)}</p><div class="actions">{links}</div></article>')
    tabs = ''.join(f'<a href="../{key}/"'+(' aria-current="page"' if key == slug else '')+
                   f'>{e(pair[0])}</a>' for key, pair in PAIRS.items())
    options = ''.join(f'<option value="{k}">{e(v)}</option>' for k,v in labels.items())
    sides = ''.join(f'<li>{a(url(repo,s), e(s[0]))} · <code>{s[1][:12]} / {e(s[2] or "(whole repository)")}</code></li>'
                    for s in (left,right))
    config = [{'label': s[0], 'base': url(repo,s,'')+'/'} for s in (left,right)]
    search = '../../#origin=' + quote('https://github.com/'+repo, safe='')
    return f'''<!doctype html>
<html lang="en-CA"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(question)} · Lost Code</title>
<meta name="description" content="{e(subtitle)}. {e(intro)}">
<link rel="canonical" href="{BASE}time-machine/{slug}/"><link rel="stylesheet" href="../../style.css?v=2">
<script type="module" src="../../history.mjs"></script>
<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head>
<body><a class="skip" href="#files">Skip to file search</a>
<header class="masthead"><div class="site"><a class="brand" href="../../">← Lost Code</a><a href="/">CoolCode.ca</a></div></header>
<main class="site history">
<nav class="tabs" aria-label="Compare another project"><a href="../">All projects</a>{tabs}</nav>
<section class="comparison" id="compare"><p class="eyebrow">Software time machine · {e(title)}</p>
<h1>{e(question)}</h1><p>{e(intro)}</p>
<div class="panel chart">{bars(rows,labels)}
<p class="fine">Each bar counts files in one folder. A match requires the same name and location. Choose a label to explore the files.</p></div></section>
<h2>Three files worth opening</h2><div class="picks">{guided}</div>
<section class="panel source" id="files"><h2>Explore {len(rows):,} file paths</h2>
<p>Search names and folders. Open a size link to see that copy on GitHub. Some binary files have no text preview.</p>
<p id="fallback">The search needs JavaScript. You can browse {a(url(repo,left),e(left[0]))} or {a(url(repo,right),e(right[0]))} directly.</p>
<div id="explorer" hidden data-sides="{e(json.dumps(config))}">
<div class="file-controls"><label>File or folder<input type="search" id="name" maxlength="180" placeholder="Part of a filename"></label>
<label>Show<select id="show"><option value="">All paths</option><option value="both">In both folders</option>{options}</select></label>
<button id="clear" class="secondary">Reset</button></div>
<p id="count" role="status"></p><div id="list"></div>
<div class="actions"><button id="back" class="secondary">Previous</button><button id="next" class="secondary">Next</button>
<a id="share-filter" href="#files">Link to this selection</a></div></div>
<p>{a('./files.json','Download all file comparisons (JSON)')}</p></section>
<section class="panel source" id="sources"><h2>Where the files come from</h2>
<p>File lists checked December 6, 2026. These links pin the exact revisions in {a('https://github.com/'+repo,repo)}. {e(caution)}</p><ul>{sides}</ul>
<p>Each row counts one relative path, including the exact capital letters. A path on one side may have a counterpart under another name. The comparison checks Git file identifiers, so even a space or a line ending can make two files differ. Permissions are ignored. Sizes measure stored bytes. A larger file needn’t do more.</p>
<p>The download lists path, first size, second size and match type. A missing file has a null size. Folders and nested repository links are excluded.</p>
<p>{a(search,'Look for this repository in Software Heritage')} · {a('../../federal-repositories/','Explore Canadian government projects')}</p></section></main>
<footer><div class="site"><a href="../../">Lost Code home</a><a href="https://github.com/jsdyer/lostcode">How this comparison works</a>
<a href="/report/?tool=lostcode" referrerpolicy="no-referrer">Report an issue</a></div></footer></body></html>'''


def build_history(dist):
    home = dist/'index.html'
    body = home.read_text()
    if '{{SHELF}}' not in body:
        raise ValueError('Missing time machine links')
    home.write_text(body.replace('{{SHELF}}', shelf('./time-machine/')))
    directory = dist/'time-machine'
    directory.mkdir(exist_ok=True)
    (directory/'index.html').write_text(f'''<!doctype html><html lang="en-CA"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Software time machine · Lost Code</title><meta name="description" content="Compare the original file lists of Apollo 11, MS-DOS, early Git, Linux startup, WordPress, Python and PHP.">
<link rel="canonical" href="{BASE}time-machine/"><link rel="stylesheet" href="../style.css?v=3">
<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head><body class="archive-section">
<header class="masthead"><div class="site"><a class="brand" href="https://coolcode.ca/"><span aria-hidden="true">[cc]</span>CoolCode.ca</a><nav aria-label="Main"><a href="../">Lost Code</a> · <a href="../#sources">Help</a></nav></div></header>
<section class="hero"><div class="site"><p class="eyebrow">Lost Code · History</p><h1>Software time machine</h1><p>Pick a project. Compare two saved folders, find files that survived unchanged and open either copy on GitHub.</p></div></section>
<main class="site"><nav class="tabs archive-nav" aria-label="Explore Lost Code"><a href="../">Search the archive</a><a href="./" aria-current="page">Software time machine</a><a href="../federal-repositories/">Canadian archive coverage</a></nav><div class="shelf">{shelf('./')}</div></main>
<footer><div class="site"><a href="../">Search Software Heritage</a><a href="../federal-repositories/">Canadian government software</a>
<a href="/report/?tool=lostcode" referrerpolicy="no-referrer">Report an issue</a></div></footer></body></html>''')
    for slug in PAIRS:
        target = dist/'time-machine'/slug
        target.mkdir(parents=True,exist_ok=True)
        (target/'index.html').write_text(render(slug))
        (target/'files.json').write_bytes((OUT/(slug+'.json')).read_bytes())
