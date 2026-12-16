// The pages of the app. The part after # in the address decides which one is shown.

import { get, loadRatings, post, saveRatings } from "./api.js";
import { backdrop, escapeHtml, poster, posterColours } from "./poster.js";
import { showResults } from "./results.js";
import { showTasteMap } from "./taste_map.js";

const page = document.querySelector("#page");
const header = document.querySelector("#header");
const details = document.querySelector("#details");
const searchBox = document.querySelector("#search input");
const toast = document.querySelector("#toast");

let ratings = loadRatings(); // { movie number: stars }
let visit = 0; // goes up on every page change, so slow replies for an old page are ignored

// ---------- Small building blocks ----------

const count = (n, word) => `${n.toLocaleString("en")} ${word}${n === 1 ? "" : "s"}`;

function card(movie, rank) {
  const stars = movie.rating
    ? `You gave it ${count(movie.rating, "star")}`
    : movie.predicted
      ? `${movie.predicted.toFixed(1)} stars for you`
      : `${movie.average.toFixed(1)} stars on average`;
  return `<li class="${rank ? "ranked" : ""}">
    ${rank ? `<span class="rank" aria-hidden="true">${rank}</span>` : ""}
    <button class="card" data-movie="${movie.id}">
      ${poster(movie)}
      <span class="card-title">${escapeHtml(movie.title)}</span>
      <span class="card-note">${movie.year || "Year unknown"}, ${stars}</span>
    </button>
  </li>`;
}

function row(data, index) {
  if (!data.movies.length) return "";
  return `<section class="row" aria-labelledby="row-${index}">
    <div class="row-head">
      <h2 id="row-${index}">${escapeHtml(data.title)}</h2>
      <p>${escapeHtml(data.note)}</p>
      <div class="arrows">
        <button data-scroll="-1" aria-label="Scroll ${escapeHtml(data.title)} left">‹</button>
        <button data-scroll="1" aria-label="Scroll ${escapeHtml(data.title)} right">›</button>
      </div>
    </div>
    <ul class="strip">${data.movies.map((m, i) => card(m, index === 0 ? i + 1 : 0)).join("")}</ul>
  </section>`;
}

function starButtons(movieId) {
  const given = ratings[movieId] || 0;
  const words = ["Hated it", "Disliked it", "It was okay", "Liked it", "Loved it"];
  const buttons = words.map(
    (word, i) => `<button data-rate="${i + 1}" data-for="${movieId}" aria-label="${i + 1} stars: ${word}"
      aria-pressed="${given === i + 1}" class="${i < given ? "on" : ""}" title="${word}">★</button>`,
  );
  const remove = given ? `<button class="plain" data-rate="0" data-for="${movieId}">Remove rating</button>` : "";
  return `<div class="stars" role="group" aria-label="Your rating">${buttons.join("")}${remove}</div>`;
}

function say(message) {
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(say.timer);
  say.timer = setTimeout(() => toast.classList.remove("show"), 2600);
}

// ---------- Pages ----------

async function profilesPage() {
  const profiles = await get("/api/profiles");
  return () => {
    page.innerHTML = `<div class="gate">
      <h1>Who's choosing tonight?</h1>
      <p>Pick a taste to see its recommendations, or start from your own.</p>
      <ul>
        ${profiles
          .map((p, i) => {
            const c = posterColours([265, 5, 85, 150][i]);
            return `<li><button data-profile="${i}">
              <svg viewBox="0 0 100 100" aria-hidden="true"><rect width="100" height="100" fill="${c.mid}"/>
                <circle cx="50" cy="${[42, 46, 44, 50][i]}" r="24" fill="${c.bright}"/>
                <path d="M10 100 a40 34 0 0 1 80 0Z" fill="${c.pale}"/></svg>
              <strong>${p.name}</strong><span>${p.about}</span></button></li>`;
          })
          .join("")}
        <li><button data-profile="own">
          <svg viewBox="0 0 100 100" aria-hidden="true"><rect width="100" height="100" fill="#2a2a2a"/>
            <path d="M50 28v44M28 50h44" stroke="#fff" stroke-width="7" stroke-linecap="round"/></svg>
          <strong>Your own taste</strong><span>Rate a few films</span></button></li>
      </ul>
    </div>`;
    page.querySelector("ul").onclick = (event) => {
      const choice = event.target.closest("[data-profile]")?.dataset.profile;
      if (!choice) return;
      ratings = choice === "own" ? {} : { ...profiles[choice].ratings };
      saveRatings(ratings);
      location.hash = choice === "own" ? "#ratings" : "#home";
    };
  };
}

async function homePage() {
  const { rows } = await post("/api/home", ratings);
  const best = rows[0].movies[0];
  const { reasons } = await post(`/api/movies/${best.id}`, ratings);
  return () => {
    page.innerHTML = `<section class="billboard">
        ${backdrop(best)}
        <div class="billboard-text">
          <p>Your best match</p>
          <h1>${escapeHtml(best.title)}</h1>
          <p>${best.year}. We think you'd give it <strong>${best.predicted.toFixed(1)} stars</strong>${
            reasons.length ? `, mostly because you liked ${escapeHtml(reasons[0].title)}` : ""
          }.</p>
          <button class="primary" data-movie="${best.id}">See why</button>
          <a class="secondary" href="#ratings">Improve my picks</a>
        </div>
      </section>
      <div class="rows">${rows.map(row).join("")}</div>`;
  };
}

async function ratingsPage() {
  const [mine, starters] = await Promise.all([post("/api/cards", ratings), get("/api/starters")]);
  const toRate = starters.filter((m) => !(m.id in ratings));
  return () => {
    page.innerHTML = `<div class="plain-page">
      <h1>${mine.length ? "My ratings" : "Rate a few films you know"}</h1>
      <p class="lead">${
        mine.length
          ? `You have rated ${count(mine.length, "title")}. Five or more gives the best picks.`
          : "Choose a film and give it stars. Include one you disliked: it helps too."
      }</p>
      ${mine.length ? `<a class="primary" href="#home">See my recommendations</a>` : ""}
      ${mine.length ? `<ul class="grid">${mine.map((m) => card(m)).join("")}</ul>` : ""}
      <h2>Popular titles to rate</h2>
      <p class="lead">Can't see a favourite? Use the search box at the top.</p>
      <ul class="grid">${toRate.map((m) => card(m)).join("")}</ul>
    </div>`;
  };
}

async function searchPage(text) {
  const found = text ? await get(`/api/search?q=${encodeURIComponent(text)}`) : [];
  return () => {
    page.innerHTML = `<div class="plain-page">
      <h1>${found.length ? `Results for “${escapeHtml(text)}”` : `Nothing found for “${escapeHtml(text)}”`}</h1>
      ${found.length ? "" : `<p class="lead">The catalogue ends in 2005. Try an older title or a shorter word.</p>`}
      <ul class="grid">${found.map((m) => card({ ...m, rating: ratings[m.id] })).join("")}</ul>
    </div>`;
  };
}

const PAGES = {
  profiles: profilesPage,
  home: homePage,
  ratings: ratingsPage,
  search: searchPage,
  map: () => showTasteMap(page, ratings, openDetails),
  results: () => showResults(page),
};

async function showPage({ keepScroll = false } = {}) {
  const [name, text = ""] = location.hash.slice(1).split("/");
  const hasRatings = Object.keys(ratings).length > 0;
  let wanted = PAGES[name] ? name : hasRatings ? "home" : "profiles";
  if (wanted === "home" && !hasRatings) wanted = "ratings";

  const thisVisit = ++visit;
  page.setAttribute("aria-busy", "true");
  try {
    const draw = await PAGES[wanted](decodeURIComponent(text));
    if (thisVisit !== visit) return;
    draw();
  } catch (error) {
    if (thisVisit !== visit) return;
    page.innerHTML = `<div class="plain-page"><h1>This page didn't load</h1>
      <p class="lead">${escapeHtml(error.message)} Check that the server is running, then reload.</p></div>`;
  }
  page.removeAttribute("aria-busy");
  header.hidden = wanted === "profiles";
  for (const link of header.querySelectorAll("nav a")) {
    if (link.hash === `#${wanted}`) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  if (wanted !== "search") searchBox.value = "";
  if (!keepScroll) scrollTo(0, 0);
}

// ---------- Title details ----------

async function openDetails(movieId) {
  let data;
  try {
    data = await post(`/api/movies/${movieId}`, ratings);
  } catch (error) {
    say(error.message);
    return;
  }
  const { movie, reasons, star_counts: counts, similar } = data;
  const most = Math.max(...counts);
  const strongest = reasons[0]?.push;

  details.innerHTML = `
    <button class="close" data-close aria-label="Close">×</button>
    <div class="details-top">
      ${poster(movie)}
      <div>
        <h2>${escapeHtml(movie.title)}</h2>
        <p>${movie.year || "Year unknown"}</p>
        ${movie.predicted ? `<p class="prediction"><strong>${movie.predicted.toFixed(1)}</strong> stars predicted for you</p>` : ""}
        <h3>Your rating</h3>
        ${starButtons(movie.id)}
      </div>
    </div>
    ${
      reasons.length
        ? `<h3>Why this fits you</h3>
      <ul class="reasons">${reasons
        .map(
          (r) => `<li><span>You gave <b>${escapeHtml(r.title)}</b> ${count(r.stars, "star")}</span>
            <i style="width:${Math.round((100 * r.push) / strongest)}%"></i></li>`,
        )
        .join("")}</ul><p class="hint">A longer bar means a stronger link.</p>`
        : ""
    }
    <h3>How others rated it</h3>
    <ul class="histogram">${[5, 4, 3, 2, 1]
      .map(
        (s) => `<li><span>${s} ★</span><i style="width:${(100 * counts[s - 1]) / most}%"></i>
          <span>${counts[s - 1].toLocaleString("en")}</span></li>`,
      )
      .join("")}</ul>
    <p class="hint">Average ${movie.average.toFixed(2)} from ${count(movie.n_ratings, "person").replace("persons", "people")} in our sample.</p>
    <h3>Similar titles</h3>
    <ul class="grid small">${similar.map((m) => card(m)).join("")}</ul>`;
  if (!details.open) details.showModal();
  details.scrollTop = 0;
}

function rate(movieId, stars) {
  if (stars) ratings[movieId] = stars;
  else delete ratings[movieId];
  saveRatings(ratings);
  details.querySelector(".stars").outerHTML = starButtons(movieId);
  details.querySelector(`[data-rate="${stars || 1}"]`).focus();
  say(stars ? `Rated ${count(stars, "star")}. Your picks are updated.` : "Rating removed.");
  showPage({ keepScroll: true });
}

// ---------- Events ----------

document.addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (event.target === details || button?.matches("[data-close]")) details.close();
  else if (button?.dataset.movie) openDetails(button.dataset.movie);
  else if (button?.dataset.rate) rate(button.dataset.for, Number(button.dataset.rate));
  else if (button?.dataset.scroll) {
    const strip = button.closest(".row").querySelector(".strip");
    strip.scrollBy({ left: button.dataset.scroll * strip.clientWidth * 0.8 });
  }
});

function goToSearch() {
  const text = searchBox.value.trim();
  if (text) location.hash = `#search/${encodeURIComponent(text)}`;
}
searchBox.addEventListener("input", () => {
  clearTimeout(goToSearch.timer);
  goToSearch.timer = setTimeout(goToSearch, 300); // wait until typing pauses
});
document.querySelector("#search").addEventListener("submit", (event) => {
  event.preventDefault();
  goToSearch();
});

addEventListener("hashchange", () => {
  details.close();
  showPage();
});
showPage();
