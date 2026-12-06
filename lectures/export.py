#!/usr/bin/env python3
"""Render exactly the decks in materials.json, using the course's browser renderer."""
import argparse
import json
import math
import mimetypes
import re
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pymupdf
from playwright.sync_api import sync_playwright

LECTURES = Path(__file__).resolve().parent
MATHJAX = "/sfig/external/MathJax/"
ORIGIN = "http://course.test"

# Keep MathJax's document-wide glyph definitions in place when grouping slides.
LAYOUT = """({six}) => {
  const source = prez.slides.slice(), n = six ? 6 : 1;
  // Keep empty note pages used for alignment, except at the very end.
  while (source.length && source.at(-1).emptySpeakerNote) source.pop().state.svg.remove();
  const slides = source.map(s => s.state.svg);
  const section = () => document.body.appendChild(document.createElement('section'));
  let page;
  for (let i = 0; i < slides.length; i++) {
    if (i % n === 0) page = section();
    page.appendChild(slides[i]);
  }
  document.querySelector('#overflow-report').remove();
  return slides.length;
}"""
PRINT = """
  @page {size: SIZE; margin: 0}
  * { -webkit-print-color-adjust: exact; print-color-adjust: exact }
  body { margin: 0 }
  #MathJax_Message { display: none !important }
  section { box-sizing: border-box; width: WIDTH; height: HEIGHT;
            break-after: page; display: grid; GRID }
  section:last-of-type { break-after: auto }
  section > svg { display: block; width: 100%; height: 100%; min-width: 0; min-height: 0 }
"""
READY = """async () => {
  await new Promise(done => MathJax.Hub.Queue(done));
  await document.fonts.ready;
  const urls = new Set([...document.querySelectorAll('image')].map(e => e.href.baseVal).filter(Boolean));
  for (const url of urls) { const img = new Image(); img.src = url; await img.decode(); }
  if (sfig.missingPaths.length) throw Error('Missing: ' + sfig.missingPaths.join(', '));
  if (document.querySelector('.MathJax_Error,.MathJax_SVG_Error')) throw Error('MathJax error');
}"""


def serve(route, root, mathjax):
    # Serve local inputs only: no web server, network fallback, directory listing or dotfiles.
    url = urlsplit(route.request.url)
    path = unquote(url.path)
    source, rel = (mathjax, path[len(MATHJAX):]) if path.startswith(MATHJAX) else (root, path.lstrip('/'))
    f = (source / rel).resolve()
    if url.netloc != 'course.test' or any(p.startswith('.') for p in Path(rel).parts) or not f.is_relative_to(source) or not f.is_file():
        return route.fulfill(status=404, body="Not a local course asset")
    route.fulfill(path=f, content_type=mimetypes.guess_type(f)[0] or 'application/octet-stream')


def render(browser, root, mathjax, deck, title, mode, output=None):
    page = browser.new_page(viewport={'width': 1440, 'height': 900}, service_workers='block')
    errors = []
    try:
        page.route('**/*', lambda route: serve(route, root, mathjax))
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('response', lambda r: errors.append(f'{r.status} {r.url}') if not r.ok else None)
        page.goto(f'{ORIGIN}/lectures/lecture.html?lecture={deck}#mode=print{mode}&measure=1')
        page.wait_for_function("document.title === 'MEASURE-DONE'", timeout=120000)
        page.evaluate(READY)
        if errors:
            raise RuntimeError('; '.join(errors))
        report = json.loads(page.locator('#overflow-report').inner_text())
        count = page.evaluate('prez.slides.length')
        if count <= 0 or report['slideCount'] != count:
            raise RuntimeError(f'{deck}: measured {report["slideCount"]} SVGs for {count} slides')
        if output:
            six = mode == '6pp'
            if six and page.evaluate("prez.slides.some(s => /-prose(?:-\\d+)?$/.test(s.id().get()))"):
                raise RuntimeError('Notes present in six-up handout')
            print_count = page.evaluate(LAYOUT, {'six': six})
            width, height = ('8.5in', '11in') if six else ('1040.49pt', '585.498pt')
            grid = ('align-content:center; grid-template:repeat(3,2.390625in)/repeat(2,4.25in);'
                    if six else 'grid-template: minmax(0,1fr)/minmax(0,1fr);')
            page.add_style_tag(content=PRINT.replace('SIZE', width+' '+height).replace('WIDTH', width)
                               .replace('HEIGHT', height).replace('GRID', grid))
            pdf = page.pdf(prefer_css_page_size=True, print_background=True)
            with pymupdf.open(stream=pdf, filetype='pdf') as doc:
                # Do not publish the browser's temporary MEASURE-DONE title or wall clock.
                doc.set_metadata({'title': f'{title} ({mode})', 'creator': 'CS120 lecture exporter',
                                  'creationDate': '', 'modDate': ''})
                doc.save(output, no_new_id=True)
                actual = len(doc)
            expected = math.ceil(print_count / 6) if six else print_count
            if actual != expected:
                raise RuntimeError(f'{deck}: expected {expected} PDF pages; got {actual}')
        return report
    except Exception as err:
        if errors:
            err.add_note('; '.join(errors))
        raise
    finally:
        page.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--mathjax', type=Path, required=True, help='local MathJax 2.4.0 checkout')
    ap.add_argument('--chromium', help='optional Chromium executable (default: Playwright Chromium)')
    ap.add_argument('--deck', action='append', help='limit to a manifest ID; repeatable')
    ap.add_argument('--check-only', action='store_true', help='check overflow, without writing PDFs')
    ap.add_argument('--report', type=Path, help='save the original browser overflow reports as JSON')
    args = ap.parse_args()
    mathjax = args.mathjax.resolve()
    if not (mathjax / 'MathJax.js').is_file():
        ap.error('--mathjax must contain MathJax.js')
    slides = json.loads((LECTURES/'materials.json').read_text())['slides']
    decks = {s['id']: s['title'] for s in slides}
    if len(decks) != len(slides) or any(not re.fullmatch(r'[A-Za-z0-9_-]+', d) for d in decks):
        ap.error('invalid or duplicate deck ID in manifest')
    if args.deck and (set(args.deck) - set(decks)):
        ap.error('unknown deck ID')
    reports = {}
    with sync_playwright() as p, tempfile.TemporaryDirectory(dir=None if args.check_only else LECTURES/'pdf') as tmp:
        browser = p.chromium.launch(executable_path=args.chromium, chromium_sandbox=True)
        for deck in decks:
            if args.deck and deck not in args.deck:
                continue
            modes = ['1pp'] if args.check_only else ['1pp', '6pp']
            for mode in modes:
                dest = None if args.check_only else Path(tmp)/f'{deck}-{mode}.pdf'
                report = render(browser, LECTURES.parent, mathjax, deck, decks[deck], mode, dest)
                if mode == '1pp':
                    reports[deck] = report
                print(f'{deck} {mode}: {report["slideCount"]} slides; {len(report["overflows"])} overflow flags', flush=True)
        browser.close()
        if args.report:
            args.report.write_text(json.dumps(reports, indent=2)+'\n')
        flags = {d: r['overflows'] for d, r in reports.items() if r['overflows']}
        if flags:
            raise SystemExit('Slide overflow: ' + json.dumps(flags))
        # Publish only after every requested deck and format passed the render checks.
        for pdf in Path(tmp).glob('*.pdf'):
            pdf.replace(LECTURES/'pdf'/pdf.name)



if __name__ == '__main__':
    main()
