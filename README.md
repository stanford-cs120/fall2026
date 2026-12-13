# cs120_website

Website for CS120 - Introduction to AI Safety (Autumn 2026).
Served via GitHub Pages: https://stanford-cs120.github.io/fall2026/

Rebuild [AI Safety: How Would We Know?](reader/an-introduction-to-ai-safety.pdf) with
`python3 reader/build.py --site`. See the [reader build instructions](reader/README.md)
for dependencies and the standalone TeX export.

Regenerate the homepage and note progression diagrams with
`node lectures/course-progression.js` (Node.js and Inkscape). Edit the labels
in `lectures/course-progression.js` to keep slides and static exports in sync.
Follow the [lecture export instructions](lectures/README.md) to rebuild both
PDF formats and run the overflow checks for all published decks.

## Citation

For the book or its chapters, cite [AI Safety: How Would We Know? Optimization, Evidence, and Assurance](https://arxiv.org/abs/2612.11547)
by Zachary Robertson (2026). The [book page](https://stanford-cs120.github.io/fall2026/reader/#citation) has BibTeX.
For the course itself (for example, its syllabus), link to the
[CS120 course site](https://stanford-cs120.github.io/fall2026/).
