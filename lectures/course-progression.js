// One vocabulary and one panel drawing for the slides, notes, reader and homepage.
// Rebuild the static artwork from the repository root: node lectures/course-progression.js
const CourseProgression = (() => {
  const modules = [
    {number: 2, roman: 'II', unit: 'Model behavior', color: '#b21818', examples: ['shortcut learning', 'miscalibration', 'benchmark overfitting']},
    {number: 3, roman: 'III', unit: 'Agent policy', color: '#13692d', examples: ['specification gaming', 'goal misgeneralization', 'loss of control']},
    {number: 4, roman: 'IV', unit: 'Interaction process', color: '#1847aa', examples: ['preference misrepresentation', 'sycophancy', 'feedback-loop amplification']},
    {number: 5, roman: 'V', unit: 'Institutional ecosystem', color: '#792787', examples: ['endogenous evaluation', 'accountability gaps', 'strategic ignorance']},
  ];
  const caption = 'Expanding the object of assurance', left = 'Model', right = 'Institution';
  const title = m => 'Module ' + m.roman + ' — ' + m.unit;
  const describe = active => [caption + ': ' + left + ' to ' + right + '.',
    ...modules.map(m => title(m) + (active === m.number ? ' (highlighted)' : '') + ': ' + m.examples.join(', ') + '.'),
  ].join(' ');
  // All strings are fixed course copy, not user input. Use native SVG text:
  // it stays selectable in the slides and needs no browser for static export.
  function artwork(active, narrow = false, visible = modules.length) {
    if (active != null && active !== 1 && !modules.some(m => m.number === active))
      throw Error('Expected module 1–5, null, or no argument');
    const w = narrow ? 360 : 940, h = narrow ? 466 : 242;
    const text = (x, y, size, words, extra = '') =>
      '<text x="' + x + '" y="' + y + '" font-size="' + size + '" ' + extra + '>' + words + '</text>';
    const panel = (m, i) => {
      const x = narrow ? 0 : 235 * i, y = narrow ? 99 * i : 0;
      const head = 'fill="' + m.color + '" font-weight="bold"';
      const outline = active === m.number
        ? '<rect x="2" y="2" width="' + (narrow ? 356 : 231) + '" height="' + (narrow ? 95 : 187) + '" fill="none" stroke="#222" stroke-width="3"/>'
        : '';
      const content = narrow
        ? [text(8, 25, 15, 'Module ' + m.roman), text(96, 25, 18, m.unit, head),
           ...m.examples.map((s, j) => text(96, 47 + 20 * j, 16, s))]
        : [text(117.5, 28, 18, 'Module ' + m.roman),
           ...m.unit.split(' ').map((s, j) => text(117.5, 60 + 26 * j, 25, s, head)),
           ...m.examples.map((s, j) => text(117.5, 118 + 26 * j, 16.5, s))];
      return '<g transform="translate(' + x + ' ' + y + ')" text-anchor="' + (narrow ? 'start' : 'middle') + '">\n' +
        [outline, ...content].filter(Boolean).join('\n') + '\n</g>';
    };
    const y = narrow ? 409 : 206, start = 9, tip = w - 9;
    const footer = [
      '<path d="M' + start + ' ' + y + 'H' + (tip - 10) + '" stroke="#252525" stroke-width="2.5"/>',
      '<path d="M' + (tip - 12) + ' ' + (y - 5) + 'l12 5 -12 5z" fill="#252525"/>',
      text(start, y + 23, 16, left), text(tip, y + 23, 16, right, 'text-anchor="end"'),
      text(w / 2, y + (narrow ? 48 : 23), narrow ? 17 : 18, caption, 'text-anchor="middle" font-weight="bold"'),
    ];
    return {w, h, body: '<g role="img" aria-label="' + describe(active) + '" font-family="Liberation Sans, Arial, sans-serif" fill="#222">\n' +
      '<title>' + caption + (active > 1 ? ' — ' + title(modules[active - 2]) : ' — overview') + '</title>\n' +
      '<desc>' + describe(active) + '</desc>\n' + [...modules.slice(0, visible).map(panel), ...footer].join('\n') + '\n</g>'};
  }
  function svg(active, narrow) {
    const {w, h, body} = artwork(active, narrow);
    return '<svg xmlns="http://www.w3.org/2000/svg" width="' + w + '" height="' + h + '" viewBox="0 0 ' + w + ' ' + h + '" role="img" aria-label="' + describe(active) + '">\n' + body + '\n</svg>\n';
  }
  return {modules, caption, left, right, title, describe, artwork, svg};
})();

if (typeof module !== 'undefined') module.exports = CourseProgression;
if (typeof module !== 'undefined' && typeof require !== 'undefined' && require.main === module) {
  const fs = require('node:fs'), path = require('node:path');
  const notes = path.join(__dirname, 'notes/images'), home = path.join(__dirname, '../images');
  const overview = path.join(notes, 'course-progression-overview.svg');
  fs.writeFileSync(overview, CourseProgression.svg());
  for (const {number} of CourseProgression.modules) {
    fs.writeFileSync(path.join(notes, 'course-progression-m' + number + '.svg'), CourseProgression.svg(number));
  }
  fs.writeFileSync(path.join(home, 'course_modules-narrow.svg'), CourseProgression.svg(null, true));
  require('node:child_process').execFileSync('inkscape', [overview, '--export-width=1880',
    '--export-background=white', '--export-background-opacity=1', '--export-filename=' + path.join(home, 'course_modules.png')]);
}
