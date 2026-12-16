// Draws a poster for any title, using only code (no film images).
//   Typeface: the decade the film was released.
//   Colour:   its place on the taste map, so films with similar fans look alike.
//   Shape:    picked from the film's number, so it never changes.

const ERAS = [
  { before: 1950, font: "Limelight", width: 0.62 },
  { before: 1970, font: "Abril Fatface", width: 0.54 },
  { before: 1980, font: "Shrikhand", width: 0.6 },
  { before: 1990, font: "Bebas Neue", width: 0.41 },
  { before: 2000, font: "Anton", width: 0.47 },
  { before: 9999, font: "Inter", width: 0.62 },
];

const SHAPES = [
  // Setting sun
  (c) => `<circle cx="100" cy="112" r="62" fill="${c.bright}"/>
    ${[120, 134, 148, 162].map((y, i) => `<rect y="${y}" width="200" height="${3 + i * 2}" fill="${c.base}"/>`).join("")}`,
  // Ripples
  (c) => [92, 70, 48, 26].map((r, i) => `<circle cx="140" cy="80" r="${r}" fill="${i % 2 ? c.base : c.bright}"/>`).join(""),
  // Spotlight
  (c) => `<path d="M100 -10 L210 200 L-10 200Z" fill="${c.mid}"/><ellipse cx="100" cy="196" rx="82" ry="16" fill="${c.bright}"/>`,
  // Mountains
  (c) => `<circle cx="150" cy="52" r="22" fill="${c.pale}"/><path d="M-10 200 L70 70 L130 200Z" fill="${c.bright}"/>
    <path d="M60 200 L140 105 L220 200Z" fill="${c.mid}"/>`,
  // Arches
  (c) => [80, 58, 36, 14].map((r, i) => `<path d="M${100 - r} 200 V110 a${r} ${r} 0 0 1 ${2 * r} 0 V200Z" fill="${[c.mid, c.bright, c.base, c.pale][i]}"/>`).join(""),
  // Diagonal beams
  (c) => [0, 1, 2, 3].map((i) => `<path d="M${-60 + i * 70} 200 L${40 + i * 70} -10 h30 L${-30 + i * 70} 200Z" fill="${i % 2 ? c.bright : c.mid}"/>`).join(""),
  // Two faces
  (c) => `<circle cx="66" cy="100" r="54" fill="${c.bright}"/><circle cx="134" cy="100" r="54" fill="${c.mid}"/>
    <path d="M100 58 a54 54 0 0 1 0 84 a54 54 0 0 1 0 -84Z" fill="${c.pale}"/>`,
  // City blocks
  (c) => [60, 110, 40, 130, 85].map((h, i) => `<rect x="${i * 40}" y="${200 - h}" width="40" height="${h}" fill="${[c.mid, c.bright, c.pale, c.mid, c.bright][i]}"/>`).join(""),
];

export function posterColours(hue) {
  return {
    base: `oklch(0.28 0.09 ${hue})`,
    mid: `oklch(0.46 0.14 ${hue})`,
    bright: `oklch(0.66 0.17 ${(hue + 25) % 360})`,
    pale: `oklch(0.88 0.08 ${(hue + 60) % 360})`,
  };
}

export function escapeHtml(text) {
  return String(text).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
}

// Find the largest text size at which the title fits in four lines.
function fitTitle(title, letterWidth) {
  for (let size = 38; size >= 11; size -= 1) {
    const lettersPerLine = Math.floor(176 / (size * letterWidth));
    const lines = [];
    let fits = true;
    for (const word of title.split(" ")) {
      if (word.length > lettersPerLine) fits = false;
      const last = lines.at(-1);
      if (last !== undefined && `${last} ${word}`.length <= lettersPerLine) {
        lines[lines.length - 1] = `${last} ${word}`;
      } else {
        lines.push(word);
      }
    }
    if ((fits && lines.length <= 4 && lines.length * size * 1.08 <= 88) || size === 11) {
      return { size, lines: lines.slice(0, 7) };
    }
  }
}

export function poster(movie) {
  const colours = posterColours(movie.hue);
  const era = ERAS.find((e) => movie.year < e.before);
  const { size, lines } = fitTitle(movie.title, era.width);
  const top = 290 - (lines.length - 1) * size * 1.08;
  const text = lines
    .map((line, i) => `<text x="12" y="${top + i * size * 1.08}">${escapeHtml(line)}</text>`)
    .join("");

  return `<svg class="poster" viewBox="0 0 200 300" aria-hidden="true">
    <rect width="200" height="300" fill="${colours.base}"/>
    ${SHAPES[(movie.id * 7) % SHAPES.length](colours)}
    <rect y="200" width="200" height="100" fill="${colours.base}"/>
    <g fill="#fff" font-family="'${era.font}', sans-serif" font-size="${size}"
       font-weight="${era.font === "Inter" ? 800 : 400}"
       letter-spacing="${era.font === "Inter" ? -size * 0.03 : 0}">${text}</g>
  </svg>`;
}

// The wide backdrop behind the billboard, using the same shape and colours.
export function backdrop(movie) {
  const colours = posterColours(movie.hue);
  return `<svg class="backdrop" viewBox="0 0 200 200" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
    <rect width="200" height="200" fill="${colours.base}"/>${SHAPES[(movie.id * 7) % SHAPES.length](colours)}
  </svg>`;
}
