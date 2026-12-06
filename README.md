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

# Citation

If you use the materials or repository here is citation information:

**MLA**

Robertson, Zachary. CS120: Introduction to AI Safety. Stanford University, Autumn 2026, https://stanford-cs120.github.io/fall2026/

**BibTeX**

```
@misc{robertson2026cs120,
  author = {Robertson, Zachary},
  title = {CS120: Introduction to AI Safety},
  howpublished = {Stanford University},
  year = {2026},
  url = {https://stanford-cs120.github.io/fall2026/},
  note = {Autumn 2026 course materials}
}
```
