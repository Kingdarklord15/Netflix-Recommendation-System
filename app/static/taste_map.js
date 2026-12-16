// The taste map: one dot per title. Titles with similar fans sit close together.

import { post } from "./api.js";

const RED = "#ff3b45";

export async function showTasteMap(page, ratings, openDetails) {
  const map = await post("/api/map", ratings);
  const rated = new Set(Object.keys(ratings).map(Number));
  const picks = new Set(map.picks);
  const mostRatings = Math.max(...map.n_ratings);

  return () => {
    page.innerHTML = `<div class="plain-page">
      <h1>Taste map</h1>
      <p class="lead">Every dot is a title. Nobody told the model about genres: it placed titles
        close together because the same people enjoy them.</p>
      <ul class="legend">
        <li><i style="background:#fff"></i>You rated it</li>
        <li><i style="background:${RED}"></i>Our top picks for you</li>
        <li><i style="background:oklch(0.66 0.15 250)"></i>Everything else</li>
      </ul>
      <div class="map"><canvas role="img" aria-label="Map of all titles. Your top picks are also listed on the home page."></canvas>
        <div class="map-label" hidden></div></div>
      <p class="hint">Point at a dot to see its title. Click to open it.</p>
    </div>`;

    const canvas = page.querySelector("canvas");
    const label = page.querySelector(".map-label");
    const brush = canvas.getContext("2d");
    let places = [];

    function draw() {
      const width = canvas.clientWidth;
      const height = canvas.clientHeight;
      if (!width) return;
      canvas.width = width * devicePixelRatio;
      canvas.height = height * devicePixelRatio;
      brush.scale(devicePixelRatio, devicePixelRatio);
      places = map.points.map(([x, y]) => [
        width / 2 + x * (width / 2 - 24),
        height / 2 - y * (height / 2 - 24),
      ]);

      places.forEach(([x, y], i) => {
        const [mapX, mapY] = map.points[i];
        const hue = (Math.atan2(mapY, mapX) * 180) / Math.PI;
        brush.fillStyle = `oklch(0.66 0.15 ${hue} / 0.6)`;
        dot(x, y, 1.2 + 4 * Math.sqrt(map.n_ratings[i] / mostRatings));
      });
      // Names that would overlap an earlier one are left out; pointing still shows them.
      const used = [];
      for (const [group, colour] of [[rated, "#fff"], [picks, RED]]) {
        for (const i of group) highlight(i, colour, used);
      }
    }

    function dot(x, y, radius) {
      brush.beginPath();
      brush.arc(x, y, radius, 0, 2 * Math.PI);
      brush.fill();
    }

    function highlight(i, colour, used) {
      const [x, y] = places[i];
      brush.fillStyle = colour;
      dot(x, y, 6);
      const name = map.titles[i].slice(0, 26);
      brush.font = "600 13px Inter, sans-serif";
      const textWidth = brush.measureText(name).width;
      const left = x + 10 + textWidth > canvas.clientWidth ? x - 10 - textWidth : x + 10;
      const overlaps = used.some((u) => Math.abs(u.y - y) < 17 && left < u.right && left + textWidth > u.left);
      if (overlaps) return;
      used.push({ y, left, right: left + textWidth });
      brush.strokeStyle = "#000";
      brush.lineWidth = 4;
      brush.strokeText(name, left, y + 4);
      brush.fillText(name, left, y + 4);
    }

    function nearest(event) {
      const box = canvas.getBoundingClientRect();
      const x = event.clientX - box.left;
      const y = event.clientY - box.top;
      let best = -1;
      let bestDistance = 14;
      places.forEach(([px, py], i) => {
        const distance = Math.hypot(px - x, py - y);
        if (distance < bestDistance) [best, bestDistance] = [i, distance];
      });
      return best;
    }

    canvas.onpointermove = (event) => {
      const i = nearest(event);
      label.hidden = i < 0;
      canvas.style.cursor = i < 0 ? "default" : "pointer";
      if (i < 0) return;
      label.textContent = `${map.titles[i]} (${map.years[i]})`;
      label.style.left = `${Math.min(places[i][0], canvas.clientWidth - label.offsetWidth)}px`;
      label.style.top = `${places[i][1] + 12}px`;
    };
    canvas.onpointerleave = () => (label.hidden = true);
    canvas.onclick = (event) => nearest(event) >= 0 && openDetails(nearest(event));

    new ResizeObserver(draw).observe(canvas);
    document.fonts.ready.then(draw);
  };
}
