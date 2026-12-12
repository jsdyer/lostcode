"""Check the generated federal collection, mobile filters and existing archive entry point."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    with TemporaryDirectory() as temp:
        shutil.copytree(ROOT/'dist', Path(temp)/'lostcode')
        with ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=temp)) as server:
            Thread(target=server.serve_forever, daemon=True).start()
            base = f'http://127.0.0.1:{server.server_port}/lostcode/'
            try:
                with sync_playwright() as p:
                    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'))
                    for js in (False, True):
                        context = browser.new_context(java_script_enabled=js, viewport={'width': 360, 'height': 760})
                        page = context.new_page()
                        errors = []
                        page.on('pageerror', lambda exc: errors.append(str(exc)))
                        page.goto(base)
                        page.get_by_role('link', name='Canadian archive coverage').click()
                        assert page.locator('h1').inner_text() == 'Canadian federal open-source repositories'
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                        collection = page.locator('.federal-record')
                        assert collection.count() > 0
                        assert page.locator('#filters').is_visible() == js
                        if js:
                            if page.locator('.coverage-row').count():
                                assert page.locator('.coverage-row').count()==5
                                page.locator('.coverage-row[data-dept=tc]').click()
                                assert page.locator('#filter-dept').input_value()=='tc'
                                assert 'dept=tc' in page.url
                                page.locator('#clear-filters').click()
                                years=page.locator('.visit-years button')
                                if years.count():
                                    year=years.first.get_attribute('data-year')
                                    years.first.click()
                                    assert page.locator('.federal-record:visible').count()>0
                                    assert page.locator('.federal-record:visible').evaluate_all('(els)=>els.every(el=>el.dataset.year==="'+year+'")')
                                    page.reload()
                                    assert page.locator('#filter-coverage').input_value()=='full'
                                    page.locator('#clear-filters').click()
                            page.locator('#filter-dept').select_option('statcan')
                            assert all(dept == 'statcan' for dept in page.locator('.federal-record:visible').evaluate_all('(els)=>els.map(e=>e.dataset.dept)'))
                            page.locator('#filter-name').fill('no match <nosuch>')
                            assert page.locator('.federal-record:visible').count() == 0
                            page.locator('#filter-name').fill('')
                            page.locator('#filter-dept').select_option('')
                            page.locator('#filter-state').select_option('Archived on GitHub')
                            assert all(x == 'Archived on GitHub' for x in page.locator('.federal-record:visible').evaluate_all('(els)=>els.map(e=>e.dataset.state)'))
                        else:
                            assert collection.first.get_by_role('link', name='Look up archive visits').get_attribute('href').startswith('../#origin=')
                            assert collection.first.get_by_role('link', name='Federal catalogue record').get_attribute('href').startswith('https://github.com/canada-ca/ore-ero/')
                        assert not errors, errors
                        page.goto(base+'time-machine/apollo/')
                        assert page.locator('.picks a').count() >= 3
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                        if js:
                            page.locator('#explorer').wait_for()
                            page.locator('.legend a.different').click()
                            assert '51 matching paths' in page.locator('#count').inner_text()
                            page.locator('#next').click()
                            assert '25–48' in page.locator('#count').inner_text()
                            page.reload()
                            page.locator('#explorer').wait_for()
                            assert '25–48' in page.locator('#count').inner_text()
                            page.locator('#name').fill('alarm_and_abort')
                            assert page.locator('.file-row').count() == 1
                            assert '/Luminary099/ALARM_AND_ABORT.agc' in page.locator('.file-row a').last.get_attribute('href')
                            page.locator('#name').fill('no match')
                            assert page.locator('#count').inner_text().startswith('No files')
                            page.locator('#clear').click()
                            assert '126 matching paths' in page.locator('#count').inner_text()
                            page.goto(base+'time-machine/dos/?q=donkey#files')
                            page.locator('#explorer').wait_for()
                            assert page.locator('.file-row a').count() == 1
                            assert '3,584 bytes' in page.locator('.file-row').inner_text()
                            page.goto(base+'time-machine/python/?show=same#files')
                            page.locator('#explorer').wait_for()
                            assert '96 matching paths' in page.locator('#count').inner_text()
                            origin = 'https://github.com/torvalds/linux'
                            def fake(route):
                                path = route.request.url
                                if '/visits/' in path:
                                    payload = [dict(visit=3,snapshot='a'*40),dict(visit=2,snapshot='a'*40),dict(visit=1)]
                                elif '/snapshot/' in path:
                                    payload = dict(branches={'refs/heads/main':dict(target_type='revision',target='b'*40)})
                                else:
                                    payload = dict(url=origin)
                                route.fulfill(json=payload,headers={'access-control-allow-origin':'*'})
                            page.route('https://archive.softwareheritage.org/**', fake)
                            page.goto(base)
                            page.locator('[data-query="'+origin+'"]').click()
                            page.locator('#results').wait_for()
                            assert '2 of these 3 visits link to 1 distinct snapshot' in page.locator('#visit-summary').inner_text()
                            assert 'Same snapshot as visit 3' in page.locator('#visits').inner_text()
                            page.get_by_role('button',name='Inspect snapshot').first.click()
                            page.locator('.branch-table').wait_for()
                        else:
                            assert page.locator('#fallback a').count()==2
                        assert not errors, errors
                        context.close()
                    browser.close()
            finally:
                server.shutdown()
    print('Mobile, filter, no-JavaScript and archive lookup link checks passed')


if __name__ == '__main__':
    main()
