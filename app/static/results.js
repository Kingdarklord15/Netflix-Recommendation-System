// "How it works": the idea in plain words, and charts drawn from results/results.json.

import { get } from "./api.js";

const FINAL = "Dynamic hybrid (v2)";

function bars(values, format, best) {
  const longest = Math.max(...Object.values(values));
  return `<ul class="bars">${Object.entries(values)
    .map(
      ([name, value]) => `<li class="${name === best ? "best" : ""}">
        <span>${name}</span><i style="width:${(100 * value) / longest}%"></i><b>${format(value)}</b></li>`,
    )
    .join("")}</ul>`;
}

function newVisitorTable({ ratings_given: sizes, map }) {
  const best = sizes.map((_, i) => Math.max(...Object.values(map).map((scores) => scores[i])));
  return `<div class="table"><table>
    <thead><tr><th scope="col">Ratings given</th>${sizes.map((n) => `<th scope="col">${n}</th>`).join("")}</tr></thead>
    <tbody>${Object.entries(map)
      .map(
        ([name, scores]) => `<tr><th scope="row">${name}</th>${scores
          .map((s, i) => `<td class="${s === best[i] ? "best" : ""}">${s.toFixed(3)}</td>`)
          .join("")}</tr>`,
      )
      .join("")}</tbody></table></div>`;
}

export async function showResults(page) {
  const { dataset, rmse, ranking, new_visitor: newVisitor } = await get("/api/results");
  const number = (n) => n.toLocaleString("en");
  const scores = Object.fromEntries(Object.entries(ranking).map(([name, r]) => [name, r.map]));
  const times = (scores[FINAL] / scores["Original hybrid (v1)"]).toFixed(1);
  const bestRmse = Object.keys(rmse).reduce((a, b) => (rmse[a] < rmse[b] ? a : b));

  return () => {
    page.innerHTML = `<article class="plain-page reading">
      <h1>How it works</h1>
      <p class="lead">Three simple models each give every title a score. We add the scores together,
        remove what you have already rated, and show you the highest.</p>

      <dl class="models">
        <div><dt>EASE</dt><dd>Learns how much liking one film says about liking another. It also
          gives the reasons you see on each title.</dd></div>
        <div><dt>SVD</dt><dd>Learns a short list of hidden tastes, and predicts how many stars you
          would give.</dd></div>
        <div><dt>Popularity</dt><dd>Counts how many people liked a film. It helps when we know
          little about you, and is switched off once you have rated 30.</dd></div>
      </dl>

      <h2>Does it find films people like?</h2>
      <p>We took ${number(dataset.test_users)} people the models had never seen, hid their latest
        ratings, and asked each model for 10 recommendations. The score (MAP@10) is higher when
        films they went on to like appear near the top.</p>
      ${bars(scores, (v) => v.toFixed(3), FINAL)}
      <p>The new hybrid scores <strong>${times} times</strong> the first version of this project.
        ${Math.round(100 * ranking[FINAL].hit_rate)}% of people got at least one film they liked.</p>

      <h2>Can it guess your stars?</h2>
      <p>This is the typical error in stars (RMSE), so a shorter bar is better.</p>
      ${bars(rmse, (v) => v.toFixed(3), bestRmse)}
      <p>Guessing stars well is not the same as recommending well. ItemCF is close to the best here,
        yet it scores below plain popularity in the first chart.</p>

      <h2>What if you have rated only a few films?</h2>
      <p>The same test, showing the models only each person's first few ratings. The best score in
        each column is in bold.</p>
      ${newVisitorTable(newVisitor)}

      <h2>The data</h2>
      <p>${number(dataset.ratings)} ratings of ${number(dataset.movies)} titles, from every tenth
        customer in the Netflix Prize dataset (1999 to 2005). This site stores only what the models
        learned. It contains no customer's ratings, and the profiles on the first screen are invented.</p>
    </article>`;
  };
}
