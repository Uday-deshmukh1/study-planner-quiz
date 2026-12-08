let token = "";
let state = {};
const $ = (selector) => document.querySelector(selector);
const el = (tag, value, className) => {
  const n = document.createElement(tag);
  if (value !== undefined) n.textContent = value;
  if (className) n.className = className;
  return n;
};
function notice(message, error = false) {
  $("#notice").textContent = message;
  $("#notice").className = error ? "error" : "";
}
function button(label, action, className = "secondary") {
  const b = el("button", label, className);
  b.type = "button";
  b.onclick = async () => {
    b.disabled = true;
    try {
      await action();
    } catch (e) {
      notice(e.message, true);
    } finally {
      b.disabled = false;
    }
  };
  return b;
}
function item(title, detail, tag = "") {
  const n = el("article", undefined, "item");
  n.append(el("h3", title));
  if (tag) n.append(el("span", tag, "tag"));
  n.append(el("p", detail));
  return n;
}
function empty(target, message) {
  target.replaceChildren(el("p", message, "empty"));
}
function stats(values) {
  const target = $("#stats");
  target.replaceChildren();
  for (const [label, value] of values) {
    const n = el("div", undefined, "stat");
    n.append(el("strong", String(value)), el("span", label));
    target.append(n);
  }
}
function download(name, value) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(value, null, 2)], { type: "application/json" }),
  );
  const a = el("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
async function api(payload) {
  const response = await fetch("/api/action", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-App-Token": token },
    body: JSON.stringify(payload),
  });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "Request failed");
  state = body.data;
  render();
  return body.result;
}
function form(selector, action) {
  $(selector).onsubmit = async (event) => {
    event.preventDefault();
    const f = event.currentTarget;
    const submit = f.querySelector("[type=submit]");
    submit.disabled = true;
    try {
      await action(Object.fromEntries(new FormData(f)));
      notice("Done.");
    } catch (e) {
      notice(e.message, true);
    } finally {
      submit.disabled = false;
    }
  };
}
async function start() {
  try {
    const response = await fetch("/api/state");
    if (!response.ok) throw new Error("Could not load local data.");
    const body = await response.json();
    token = body.token;
    state = body.data;
    render();
  } catch (e) {
    notice(e.message, true);
  }
}

let previousQuestion = null;
function render() {
  stats([
    [
      "Sessions done",
      state.sessions.filter((s) => s.done).length + "/" + state.sessions.length,
    ],
    ["Questions", state.questions.length],
    [
      "Correct attempts",
      state.attempts.filter((a) => a.correct).length +
        "/" +
        state.attempts.length,
    ],
  ]);
  const list = $("#list");
  list.replaceChildren();
  if (!state.sessions.length) empty(list, "Schedule your first study session.");
  for (const s of state.sessions) {
    const n = item(
      s.topic,
      s.scheduled + " · " + s.minutes + " minutes",
      s.done ? "Completed" : "Planned",
    );
    n.append(
      button(s.done ? "Reopen" : "Mark done", () =>
        api({ action: "toggle", id: s.id }),
      ),
    );
    list.append(n);
  }
  const filter = $("#subject-filter");
  const selected = filter.value;
  filter.replaceChildren(el("option", "All"));
  for (const subject of [...new Set(state.questions.map((q) => q.subject))])
    filter.append(el("option", subject));
  if ([...filter.options].some((o) => o.value === selected))
    filter.value = selected;
  const history = $("#history");
  history.replaceChildren();
  if (!state.attempts.length)
    empty(history, "Your practice results will appear here.");
  for (const a of state.attempts.slice(0, 10))
    history.append(
      item(
        a.prompt,
        a.subject + " · " + a.created_at,
        a.correct ? "Correct" : "Review again",
      ),
    );
}
form("#session-form", async (data) => {
  await api({ ...data, action: "session" });
  $("#session-form").reset();
});
form("#question-form", async (data) => {
  await api({ ...data, action: "question" });
  $("#question-form").reset();
});
$("#practice").onclick = () => {
  let pool = state.questions.filter(
    (q) =>
      $("#subject-filter").value === "All" ||
      q.subject === $("#subject-filter").value,
  );
  if (pool.length > 1) pool = pool.filter((q) => q.id !== previousQuestion);
  if (!pool.length) {
    empty($("#quiz"), "Add a question for this subject first.");
    return;
  }
  const q = pool[Math.floor(Math.random() * pool.length)];
  previousQuestion = q.id;
  $("#feedback").textContent = "";
  const n = item(q.prompt, "Choose one answer.", q.subject);
  for (const letter of ["A", "B", "C", "D"])
    n.append(
      button(letter + ". " + q[letter.toLowerCase()], async () => {
        for (const b of n.querySelectorAll("button")) b.disabled = true;
        try {
          const result = await api({
            action: "answer",
            id: q.id,
            choice: letter,
          });
          $("#feedback").textContent =
            (result.correct ? "Correct! " : "Keep practicing. ") +
            "Answer: " +
            result.answer +
            " — " +
            result.explanation;
          for (const b of n.querySelectorAll("button")) b.remove();
        } catch (e) {
          for (const b of n.querySelectorAll("button")) b.disabled = false;
          throw e;
        }
      }),
    );
  $("#quiz").replaceChildren(n);
};
start();
