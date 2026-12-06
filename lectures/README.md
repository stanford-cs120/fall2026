# Export the lecture PDFs

The list of published decks is [materials.json](materials.json). The exporter
loads each deck through the same sfig page as the website and writes both
files under `lectures/pdf/`: one landscape page per slide or speaker note
(`-1pp`), and six numbered slides per US Letter page, without notes (`-6pp`).

From the repository root, set up Python 3.11+ and the site's MathJax version once:

```sh
python3 -m venv /tmp/cs120-slides
. /tmp/cs120-slides/bin/activate
pip install playwright==1.62.0 pymupdf==1.26.6
python -m playwright install chromium
git clone --depth 1 --branch 2.4.0 https://github.com/mathjax/MathJax /tmp/mathjax-2.4.0
```

Then build, or check the slides without changing PDFs:

```sh
python lectures/export.py --mathjax /tmp/mathjax-2.4.0 --report /tmp/overflow.json
python lectures/export.py --mathjax /tmp/mathjax-2.4.0 --deck m1_t1 --check-only
```

A system Chromium can be selected with `--chromium /path/to/chromium`.
The published rebuild used Chromium 156.0.8078.79 on Debian 13.
On Linux, install the browser's required shared libraries and Liberation Sans
(Arial-compatible). Rendering uses only local resources. It waits for sfig,
MathJax, fonts and images; missing resources, script errors and unexpected page
counts or overflow flags stop publication. The JSON is the site's existing `#overflow-report`
for each deck at `#mode=print1pp&measure=1`. Review the slide IDs it flags;
compare before/after under the same browser and fonts.
