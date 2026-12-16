// Talking to the server, and remembering the visitor's ratings in this browser.

const STORAGE_KEY = "nextreel-ratings";

export async function get(path) {
  return readReply(await fetch(path));
}

export async function post(path, ratings) {
  const reply = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ratings }),
  });
  return readReply(reply);
}

async function readReply(reply) {
  if (!reply.ok) throw new Error(`The server answered with error ${reply.status}.`);
  return reply.json();
}

export function loadRatings() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY)) || {};
  } catch {
    return {}; // storage is blocked or damaged: start fresh
  }
}

export function saveRatings(ratings) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(ratings));
  } catch {
    // Storage is blocked. The app still works until the tab is closed.
  }
}
