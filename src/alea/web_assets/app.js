"use strict";

const el = (id) => document.getElementById(id);
const labels = {
  fr: {
    title: "Atelier de probabilités",
    subtitle: "Comprendre l’incertitude. Calculer avec rigueur.",
    question: "Énoncé", placeholder: "Saisissez un exercice de probabilités…",
    resources: "Ressources", knowledge: "Notes de cours", tools: "Outils mathématiques",
    graphs: "Graphiques", result: "Solution", save: "Exporter JSON", submit: "Résoudre",
    wait: "Calcul en cours…", ready: "Saisissez un énoncé pour commencer.",
    error: "La requête a échoué. Vérifiez l’exercice et la connexion locale.",
    done: "Réponse disponible.", demo: "Exemples", choose: "Choisir un exemple",
    mock: "Démo hors ligne · réponses scénarisées",
    noGraph: "Aucun graphique applicable.", graphError: "Graphiques indisponibles.",
  },
  en: {
    title: "Probability workshop", subtitle: "Understand uncertainty. Compute with rigor.",
    question: "Question", placeholder: "Enter a probability exercise…",
    resources: "Resources", knowledge: "Course notes", tools: "Mathematical tools",
    graphs: "Graphs", result: "Solution", save: "Export JSON", submit: "Solve",
    wait: "Solving…", ready: "Enter a question to begin.",
    error: "The request failed. Check the exercise and local connection.",
    done: "Response ready.", demo: "Examples", choose: "Choose an example",
    mock: "Offline demo · scripted responses",
    noGraph: "No applicable graph.", graphError: "Graphs unavailable.",
  },
};
let session;
let solution;
let state = "ready";
const strings = () => labels[el("language").value];

function localize() {
  const t = strings();
  document.documentElement.lang = el("language").value;
  ["title", "subtitle", "save", "submit"].forEach((id) => { el(id).textContent = t[id]; });
  ["question", "resources", "knowledge", "tools", "graphs", "result", "demo"].forEach(
    (id) => { el(`${id}-label`).textContent = t[id]; },
  );
  el("question").placeholder = t.placeholder;
  el("status").textContent = t[state];
  el("demo").options[0].textContent = t.choose;
  el("profile").textContent = session?.backend === "mock" ? t.mock : session?.backend ?? "";
}

el("language").addEventListener("change", localize);
el("demo").addEventListener("change", () => {
  const selected = session?.demos[el("demo").value];
  if (selected) el("question").value = selected;
});
el("save").addEventListener("click", () => {
  if (!solution) return;
  const url = URL.createObjectURL(new Blob([solution], {
    type: "application/json",
  }));
  const link = document.createElement("a");
  link.href = url;
  link.download = "alea-solution.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
el("exercise").addEventListener("submit", async (event) => {
  event.preventDefault();
  const graphRequested = el("graphs").checked;
  el("submit").disabled = true;
  el("save").disabled = true;
  el("result").hidden = true;
  el("visuals").replaceChildren();
  solution = null;
  state = "wait";
  localize();
  try {
    const response = await fetch("/api/solve", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question: el("question").value,
        language: el("language").value,
        knowledge: el("knowledge").checked,
        tools: el("tools").checked,
        graphs: graphRequested,
      }),
    });
    if (!response.ok) throw new Error("HTTP failed");
    const data = await response.json();
    solution = data.solution_json;
    el("result").textContent = data.display;
    el("result").hidden = false;
    el("save").disabled = !solution;
    for (const item of data.images ?? []) {
      const figure = document.createElement("figure");
      const image = document.createElement("img");
      image.src = "data:image/png;base64," + item.base64;
      image.alt = item.kind;
      const caption = document.createElement("figcaption");
      caption.textContent = `${item.kind} · ${item.provenance}`;
      figure.append(image, caption);
      el("visuals").append(figure);
    }
    if (graphRequested && !data.images?.length) {
      el("visuals").textContent = strings()[data.graph_unavailable ? "graphError" : "noGraph"];
    }
    state = "done";
  } catch {
    state = "error";
  } finally {
    el("submit").disabled = false;
    localize();
  }
});

async function initialize() {
  try {
    const response = await fetch("/api/session");
    if (!response.ok) throw new Error("Session unavailable");
    session = await response.json();
    el("language").value = session.language;
    el("question").maxLength = session.max_question_chars;
    for (const [id, question] of Object.entries(session.demos)) {
      const option = document.createElement("option");
      option.value = id;
      option.textContent = question;
      el("demo").append(option);
    }
    el("demo-row").hidden = !Object.keys(session.demos).length;
    el("submit").disabled = false;
  } catch {
    state = "error";
  }
  localize();
}
initialize();
