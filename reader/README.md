# Build AI Safety: How Would We Know?

*Optimization, Evidence, and Assurance*

Zachary Robertson (2026). See the [arXiv record](https://arxiv.org/abs/2612.11547) and
[book page with citation and chapters](https://stanford-cs120.github.io/fall2026/reader/).

From the course repository root:

    python3 reader/build.py --site

Use Python 3.10+, Pandoc 3.1+, Inkscape 1.2+, and TeX Live with
latexmk, pdfLaTeX, Latin Modern, and standard packages. On Debian or Ubuntu,
install pandoc, inkscape, latexmk, texlive-latex-extra, and lmodern, and check
the Pandoc version. The build downloads no dependencies. The `--site` flag also refreshes
`reader/an-introduction-to-ai-safety.pdf`, the file linked from the site.
Omit `--site` to build for review without changing the site asset.
With the same toolchain, the build uses fixed timestamps. To verify the checked-in
PDF from a clean checkout, run `python3 reader/build.py` and then:

    cmp reader/dist/an-introduction-to-ai-safety.pdf reader/an-introduction-to-ai-safety.pdf

- `reader/dist/an-introduction-to-ai-safety.pdf`: the letter-size reader.
- `reader/dist/an-introduction-to-ai-safety-arxiv-source.zip`: standalone
  source and figures. Extract to an empty directory and check with:

      latexmk -norc -pdf -halt-on-error -interaction=nonstopmode reader.tex

Pass `--out /path/to/output` to write elsewhere. This export uses the order in
`lectures/materials.json` and the HTML in `lectures/notes/`. It omits web
navigation and repeated module lead-ins. Chapters with references start them
on a separate page; chapters without references get no empty section.
The original course illustrations are embedded with their source credits.
See [release checks](RELEASE.md) before sharing publicly.
