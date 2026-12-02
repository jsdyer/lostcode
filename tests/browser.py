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
                        page.get_by_role('link', name='Browse Canadian federal open-source repositories and archive histories').click()
                        assert page.locator('h1').inner_text() == 'Canadian federal open-source repositories'
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                        collection = page.locator('.federal-record')
                        assert collection.count() > 0
                        assert page.locator('#filters').is_visible() == js
                        if js:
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
                        context.close()
                    browser.close()
            finally:
                server.shutdown()
    print('Mobile, filter, no-JavaScript and archive lookup link checks passed')


if __name__ == '__main__':
    main()
