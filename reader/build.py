#!/usr/bin/env python3
"""Build the AI Safety reader PDF and standalone arXiv source."""
import argparse
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NOTES = ROOT / "lectures" / "notes"
TITLE = "AI Safety: How Would We Know?"
SUBTITLE = "Optimization, Evidence, and Assurance"
ABSTRACT = (
    "How do we know if an AI system is actually safe: not just in principle or a benchmark, but under deployment and optimization pressure? "
    "This book explores this question from the point of view of assurance: developing and assessing arguments for safety claims under explicit assumptions. "
    "This often involves composing empirical observations and analysis into valid claims. "
    "It begins with model behavior as the unit of analysis, then progressively expands that boundary to agent policies, interaction processes, and the institutional ecosystem. "
    "It examines what types of assurance are required as optimization pressure in increasingly capable systems exploits misspecification, incomplete evaluation, feedback processes, and institutional structure. "
    "It asks what evidence would support an assurance claim, what makes an evaluation valid, and whether governance structures allow people and forums to demand evidence, challenge decisions, and hold institutions accountable."
)
PDF_NAME = "an-introduction-to-ai-safety.pdf"
SITE_PDF = ROOT / "reader" / PDF_NAME
# Fix generated metadata to the course year, independent of build date or checkout.
BUILD_EPOCH = "1796083200"
BUILD_ENV = {**os.environ, "SOURCE_DATE_EPOCH": BUILD_EPOCH, "FORCE_SOURCE_DATE": "1"}
SITE = "https://stanford-cs120.github.io/fall2026/lectures/notes/"
PARTS = {
    1: "Framing Safety and Assurance",
    2: "Model Behavior",
    3: "Agent Policy",
    4: "Interaction Process",
    5: "Institutional Ecosystem",
}
PART_DIAGRAMS = {1: "overview", **{n: f"m{n}" for n in range(2, 6)}}
# Embed the images in the course notes, retaining source credits.
# Add future images deliberately; see RELEASE.md for the public release check.
EMBED = {
    "boat-race-1.png",
    "food-ordering-control.svg",
    "gender_shade_table.png",
    "moderation-control.svg",
    "note10-revocation-scope.svg",
    "note8-delayed-feedback.svg",
    "note8-development-boundary.svg",
    "note8-mdp.svg",
    "note8-proxy-state.svg",
    "note9-goal-misgeneralization.svg",
    "openai_incident.svg",
    "reflex-based-model.svg",
    "reliability_example_plot.png",
    "stpa_example.png",
    "tomato-watering-1.png",
}


def run(*args, cwd=None, input=None):
    result = subprocess.run(args, cwd=cwd, input=input, text=True, stdout=subprocess.PIPE, env=BUILD_ENV)
    if result.returncode:
        print(result.stdout, end="")
        result.check_returncode()
    return result.stdout


def extract(page, pattern, note):
    matches = re.findall(pattern, page, re.S)
    if len(matches) != 1:
        raise ValueError(f"{note}: expected exactly one match for {pattern}")
    return matches[0]


# Widths are tuned to the source tables, not to the number of columns.
TABLE_WIDTHS = {
    "Module": (8.5, 15, 20.6, 18.5, 21.2, 16.2),
    "Element": (26, 74),
    "Proposed requirement": (34, 31, 35),
    "Construct": (21, 34, 45),
}


def wrap_columns(match):
    """Give Pandoc explicit proportions so label columns do not crowd prose."""
    table = match.group()
    row = re.search(r"<tr>.*?</tr>", table, re.S).group()
    first = re.search(r"<th(?:\s[^>]*)?>(.*?)</th>", row, re.S)
    header = html.unescape(re.sub(r"<[^>]*>", "", first.group(1))).strip() if first else ""
    count = len(re.findall(r"<t[dh]\b", row))
    if not count:
        raise ValueError("Course table has no cells")
    if header == "Module":
        # Keep the identifiers next to the left edge, not the following column.
        table = table.replace(' style="text-align: right;"', "")
    widths = TABLE_WIDTHS.get(header, (100 / count,) * count)
    if len(widths) != count:
        raise ValueError(f"Table width hints do not match {header!r}")
    columns = "".join(f'<col style="width: {width:.4f}%">' for width in widths)
    return table.replace("<table>", f"<table><colgroup>{columns}</colgroup>", 1)


def convert_svg(original, dest):
    if not dest.exists():
        run("inkscape", str(original), "--export-type=pdf",
            "--export-text-to-path", f"--export-filename={dest}")


def assemble(stage):
    roster = json.loads((ROOT / "lectures/materials.json").read_text())["notes"]
    ids = [note["id"] for note in roster]
    expected = {p.stem for p in NOTES.glob("m*_t*.html")}
    if len(ids) != len(set(ids)) or set(ids) != expected:
        raise ValueError("Note manifest and lecture HTML files disagree")
    figures = stage / "figures"
    figures.mkdir()
    chapters = []
    part_captions = {}
    prior = None
    for note_id in ids:
        match = re.fullmatch(r"m([1-5])_t([0-9]+)", note_id)
        if not match:
            raise ValueError(f"Unexpected note id: {note_id}")
        module, chapter = map(int, match.groups())
        page = (NOTES / f"{note_id}.html").read_text()
        title = extract(page, r"<h1>(.*?)</h1>", note_id)
        article = extract(page, r"<article>(.*?)</article>", note_id)
        # Drop only the lead-in matching the current module, not later course references.
        article = re.sub(rf"^\s*<p><strong>Module {module}: [^<]*</strong></p>",
                         "", article, count=1)
        if prior != module:
            chapters.append(f'<h1 id="module-{module}">{PARTS[module]}</h1>')
            stem = f"course-progression-{PART_DIAGRAMS[module]}"
            convert_svg(NOTES / "images" / f"{stem}.svg", figures / f"{stem}.pdf")
            prior = module
        # The progression already appears on the part opener in print.
        def move_progression(match):
            caption = re.search(r"<figcaption>(.*?)</figcaption>", match[0], re.S)
            if caption:
                part_captions[module] = caption[1]
            return ""

        article = re.sub(
            r'<figure>(?:(?!</figure>).)*<img\b[^>]*src="images/course-progression-(?:overview|m[2-5])\.svg"[^>]*>(?:(?!</figure>).)*</figure>',
            move_progression, article, flags=re.S)
        chapters.append(f'<h2 id="{note_id}">{chapter}. {title}</h2>')

        def image(match):
            tag = match.group()
            src = html.unescape(extract(tag, r'\bsrc="([^"]+)"', note_id))
            if not re.fullmatch(r"images/[A-Za-z0-9_.-]+\.(svg|png|jpg|jpeg)", src):
                raise ValueError(f"{note_id}: Unexpected figure path: {src}")
            original = NOTES / src
            if not original.is_file():
                raise FileNotFoundError(original)
            if original.name not in EMBED:
                label = re.search(r'\balt="([^"]*)"', tag)
                description = label.group(1) if label and label.group(1) else "Course figure"
                return f'<em>{description} (linked only; see the <a href="{SITE}{note_id}.html">online source</a>).</em>'
            dest = figures / original.name
            if original.suffix == ".svg":
                dest = dest.with_suffix(".pdf")
                if not dest.exists():
                    convert_svg(original, dest)
            elif not dest.exists():
                shutil.copyfile(original, dest)
            tag = re.sub(r'\s+(width|height)="[^"]+"', "", tag)
            return re.sub(r'\bsrc="[^"]+"', f'src="figures/{dest.name}"', tag)

        # Remove image-only wrappers; the reader exports graphics directly.
        article = re.sub(r'<a href="images/[^"]+">\s*(<img\b[^>]*>)\s*</a>', r'\1', article)
        # Move the attribution immediately below this image into its caption.
        article = re.sub(
            r'<p>\s*(<img\b[^>]*>)\s*</p>\s*<p><em>((?:Diagram adapted from |STPA process flow\.).*?)</em></p>',
            r'<figure>\1<figcaption>\2</figcaption></figure>', article, flags=re.S)
        article = article.replace(" Select the image for a full-size view.", "")
        article = re.sub(r"<img\b[^>]*>", image, article)
        article = re.sub(r'\bhref="(m[1-5]_t[0-9]+)\.html"', r'href="#\1"', article)
        article = re.sub(r"<table>.*?</table>", wrap_columns, article, flags=re.S)
        # Keep chapter references out of the contents and on a fresh print page.
        article = re.sub(
            r"<p><strong>References\.?</strong></p>",
            f'<h3 class="unnumbered unlisted" id="references-{note_id}">References</h3>',
            article,
        )
        chapters.append(article)
    return chapters, part_captions


def build(out):
    with tempfile.TemporaryDirectory(prefix="ai-safety-reader-") as tmp:
        stage = Path(tmp)
        chapters, part_captions = assemble(stage)
        body = "\n".join(chapters)
        # Preserve the site's LaTeX math delimiters (Pandoc's HTML default drops them).
        # H1/H2 become part/chapter via the book class and part-level output.
        tex = run("pandoc", "--from=html+tex_math_single_backslash", "--to=latex",
                  "--standalone", "--toc", "--toc-depth=1", "--top-level-division=part",
                  "-V", "documentclass=book", "-V", "classoption=oneside",
                  "-V", "geometry=letterpaper,margin=1in", "-V", "fontsize=11pt",
                  "-M", f"title={TITLE}", "-M", f"subtitle={SUBTITLE}",
                  "-M", f"title-meta={TITLE} {SUBTITLE}",
                  "-M", "author=Zachary Robertson",
                  "-M", "date=As taught in Stanford CS 120, Autumn 2026",
                  cwd=stage, input=body)
        # Set the artwork before the standard book-class part command ends its page.
        def part_artwork(match):
            module = int(match[1])
            caption = part_captions.get(module, "")
            if caption:
                caption = run("pandoc", "--from=html", "--to=latex", input=caption).strip()
            return (
                rf"\def\readerpartgraphic{{\includegraphics[width=\linewidth]{{figures/course-progression-{PART_DIAGRAMS[module]}.pdf}}}}" + "\n"
                + rf"\def\readerpartcaption{{{caption}}}" + "\n" + match[0]
            )

        tex, count = re.subn(r"(?m)^\\part\{[^\n]+\}\\label\{module-([1-5])\}$", part_artwork, tex)
        if count != len(PARTS):
            raise ValueError("Expected artwork on every part opener")
        tex, count = re.subn(
            r"(?m)^\\section\*\{References\}\\label\{references-m[1-5]_t[0-9]+\}$",
            lambda m: "\\clearpage\n" + m[0],
            tex,
        )
        if count != body.count('id="references-'):
            raise ValueError("Expected a page break before every References heading")
        # Long display equations retain their content and only shrink when necessary.
        tex = re.sub(r"(?ms)^\\\[\n(.*?)\n\\\]$",
                     lambda m: "\\[\n\\fitdisplay{" + m[1] + "}\n\\]", tex)
        # Pandoc leaves standalone graphics flush left. Center their paragraphs.
        tex = re.sub(r"(?m)^(\\includegraphics(?:\[[^\n]*\])?\{[^\n]+\})$",
                     lambda m: r"\readerimage{" + m[1] + "}", tex)
        preamble = r"""
\newsavebox{\displaybox}
\newcommand{\fitdisplay}[1]{%
  \sbox{\displaybox}{$\displaystyle #1$}%
  \ifdim\wd\displaybox>\linewidth
    \resizebox{\linewidth}{!}{\usebox{\displaybox}}%
  \else\usebox{\displaybox}\fi}
\usepackage[labelformat=empty,font=small,skip=5pt]{caption}
\makeatletter
\newcommand{\readerpartgraphic}{}
\let\readeroriginalendpart\@endpart
\renewcommand{\@endpart}{%
  \ifx\readerpartgraphic\@empty\else
    \vskip 2.5em
    {\centering\readerpartgraphic\par}%
    \ifx\readerpartcaption\@empty\else
      \medskip{\centering\small\readerpartcaption\par}%
    \fi
    \global\let\readerpartgraphic\@empty
  \fi
  \readeroriginalendpart}
\newcommand{\readertitle}[1]{%
  \hypersetup{pageanchor=false}%
  \begin{titlepage}
    \vspace*{\stretch{1}}
    {\centering{\LARGE\@title\par}%
      \vspace{1.25em}{\large\@author\par}%
      \vspace{0.6em}\@date\par}
    \vspace{2.75em}
    {\centering\bfseries Abstract\par}
    \medskip
    \begin{center}
      \begin{minipage}{0.86\linewidth}
        \noindent #1\par
      \end{minipage}
    \end{center}
    \vspace*{\stretch{2}}
  \end{titlepage}%
  \hypersetup{pageanchor=true}}
\newcommand{\readercontents}{%
  \clearpage\thispagestyle{plain}%
  \phantomsection\pdfbookmark[0]{\contentsname}{reader-contents}%
  {\parindent\z@\normalfont\Huge\bfseries\contentsname\par}%
  \vspace{0.7\baselineskip}%
  \begingroup\normalsize\setlength{\parskip}{0pt}\setlength{\parindent}{0pt}%
  \renewcommand*\l@part[2]{\par\addvspace{8pt}\noindent\textbf{##1}\hfill\textbf{##2}\par}%
  \renewcommand*\l@chapter{\@dottedtocline{0}{1.2em}{0pt}}%
  \@starttoc{toc}\endgroup}
\makeatother
\newsavebox{\readerquotebox}
\definecolor{readerquoterule}{gray}{0.59}
\renewenvironment{quote}{%
  \par\addvspace{8pt}\noindent\begingroup
  \begin{lrbox}{\readerquotebox}%
  \begin{minipage}{\dimexpr\linewidth-26pt\relax}\raggedright\ignorespaces
}{%
  \end{minipage}\end{lrbox}%
  \hspace*{5pt}\leavevmode\hbox{{\color{readerquoterule}\vrule width 1.5pt}%
    \hspace{11pt}\usebox{\readerquotebox}}%
  \endgroup\par\addvspace{8pt}}
\newcommand{\readerimage}[1]{\par\addvspace{5pt}{\centering #1\par}\addvspace{5pt}}
\renewcommand{\arraystretch}{1.08}
\setlength{\tabcolsep}{4.5pt}

"""
        tex = tex.replace(r"\tableofcontents", r"\readercontents", 1)
        tex = tex.replace(r"\begin{document}", preamble + r"\begin{document}", 1)
        # Match the command, not Pandoc's preamble comment about \maketitle.
        tex, count = re.subn(r"(?m)^\\maketitle[ \t]*$",
                             lambda _: rf"\readertitle{{{ABSTRACT}}}", tex)
        if count != 1:
            raise ValueError("Expected one Pandoc title command")
        (stage / "reader.tex").write_text(tex, encoding="utf-8")
        result = run("latexmk", "-norc", "-pdf", "-halt-on-error", "-interaction=nonstopmode",
                     "reader.tex", cwd=stage)
        print(result, end="")
        out.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(stage / "reader.pdf", out / PDF_NAME)
        with zipfile.ZipFile(out / "an-introduction-to-ai-safety-arxiv-source.zip", "w", zipfile.ZIP_DEFLATED) as archive:
            for path in [stage / "reader.tex", *sorted((stage / "figures").iterdir())]:
                record = zipfile.ZipInfo(path.relative_to(stage).as_posix(), (2026, 12, 1, 0, 0, 0))
                archive.writestr(record, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
        print(f"PDF and TeX source archive: {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "reader" / "dist")
    parser.add_argument("--site", action="store_true", help="Refresh the PDF linked from the website")
    args = parser.parse_args()
    out = args.out.resolve()
    build(out)
    if args.site and out / PDF_NAME != SITE_PDF:
        shutil.copyfile(out / PDF_NAME, SITE_PDF)
        print(f"Refreshed website PDF: {SITE_PDF.relative_to(ROOT)}")
