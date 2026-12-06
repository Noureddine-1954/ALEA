"use strict";

const el = (id) => document.getElementById(id);
const translations = {
  new: ["Nouvelle conversation","New conversation"], conversations:["Conversations","Conversations"],
  tests:["Tests automatisés","Automated tests"], experiments:["Expériences","Experiments"], reliability:["Fiabilité","Reliability"], library:["Cours et outils","Course and tools"],
  recent:["Historique","History"], settings:["Paramètres","Settings"], welcome:["Explorons les probabilités.","Explore probability."],
  intro:["Posez un problème, suivez le calcul, vérifiez le résultat.","Ask a question, follow the calculation, and check the result."],
  note:["Vérifiez les hypothèses qui guident le calcul.","Check the assumptions behind the calculation."],
  resources:["Ressources","Resources"], graphs:["Graphiques","Graphs"], model:["Modèle configuré","Configured model"],
  language:["Langue","Language"], appearance:["Apparence","Appearance"], system:["Système","System"], light:["Clair","Light"], dark:["Sombre","Dark"],
  policy:["Politique de vérification","Verification policy"], verified:["Vérifiée","Verified"], experimental:["Expérimentale","Experimental"],
  knowledge:["Notes de cours","Course notes"], tools:["Outils mathématiques","Math tools"], corrections:["Corrections bornées","Bounded corrections"],
  reasoning:["Observer la fiabilité","Observe reliability"], retrieval:["Recherche documentaire","Retrieval"], ranking:["Classement","Ranking"],
  notesLimit:["Nombre de notes","Note limit"], toolsLimit:["Outils candidats","Candidate tools"], budget:["Budget de contexte","Context budget"],
  settingsHint:["Les profils disponibles sont autorisés au lancement d’ALEA.","Available profiles are authorized when ALEA starts."],
  rename:["Renommer","Rename"], delete:["Supprimer","Delete"], save:["Enregistrer","Save"], cancel:["Annuler","Cancel"],
  deletePrompt:["Supprimer cette conversation de cet appareil ?","Delete this conversation from this device?"],
  editing:["Modification de la question","Editing the question"], question:["Votre question","Your question"],
  search:["Rechercher","Search history"], noHistory:["Aucune conversation","No conversations yet"],
  noMatches:["Aucun résultat","No matches"], librarySearch:["Filtrer par concept, outil ou formule","Filter by concept, tool or formula"],
  questionPlaceholder:["Écrivez une question de probabilités…","Ask a probability question…"], atelier:["Atelier de probabilités","Probability workshop"],
  sidebar:["Afficher ou masquer le menu","Toggle sidebar"], theme:["Changer le thème","Toggle theme"], send:["Envoyer","Send"], stop:["Arrêter","Stop"],
  mock:["Démo scénarisée","Scripted demo"], countDemo:["Dénombrer des combinaisons","Count combinations"],
  probDemo:["Calculer un gain au dé","Calculate dice winnings"], multiDemo:["Résoudre deux sous-questions","Solve two subquestions"], normalDemo:["Explorer la loi normale","Explore the normal distribution"],
  followup:["Et la variance du gain ?","And the variance of the gain?"],
  edit:["Modifier","Edit"], copy:["Copier","Copy"], copied:["Copié","Copied"], copyError:["Copie indisponible","Clipboard unavailable"],
  retry:["Régénérer","Regenerate"], download:["Exporter JSON","Download JSON"], connection:["Connexion au solveur…","Connecting to the solver…"],
  retrievalPhase:["Recherche des concepts","Retrieving concepts"], planning:["Construction du plan","Planning the solution"],
  receiving:["Réception du plan","Receiving the plan"],
  correction:["Correction du plan","Revising the plan"], validation:["Validation du plan","Validating the plan"],
  calculation:["Calcul déterministe","Running deterministic tools"], interrupted:["Requête interrompue.","Request stopped."],
  requestError:["La réponse n’a pas pu être chargée. Réessayez lorsque le solveur est disponible.","The answer could not be loaded. Try again when the solver is available."],
  unavailable:["Solveur local indisponible.","Local solver unavailable."], storageError:["Enregistrement local indisponible.","Local history could not be saved."],
  statusSolved:["Résolu","Solved"], statusClarify:["Précision requise","Clarification needed"], statusUnsupported:["Hors périmètre","Out of scope"],
  statusInvalid:["Échec de validation","Validation failed"], statusBackend:["Fournisseur indisponible","Provider unavailable"],
  statusLimit:["Limite de ressources","Resource limit"], statusError:["Erreur de calcul","Calculation error"],
  assumptions:["Hypothèses","Assumptions"], result:["Résultat","Result"], step:["Étape","Step"], interpretation:["Calcul vérifié · interprétation à contrôler","Calculation checked · interpretation unverified"],
  unchecked:["Réponse sans calcul déterministe vérifié","Answer without a checked deterministic calculation"],
  modelling:["Modèle mathématique","Mathematical model"], sources:["Sources récupérées","Retrieved sources"], candidates:["Outils sélectionnés","Selected tools"],
  solutionDetails:["Détails de la solution","Solution details"], tableRows:["Lignes affichées","Rows shown"],
  parameters:["Paramètres et résultats d’exécution","Tool parameters and execution results"], verification:["Vérification","Verification"],
  raw:["JSON de la solution","Solution JSON"], none:["Aucun élément","No entries"], exact:["Valeur exacte","Exact value"], approx:["Approximation","Approximation"],
  priorTurns:["Tours antérieurs transmis","Previous turns supplied"], density:["Densité","Density"], cdf:["Fonction de répartition","Cumulative distribution"],
  pmf:["Masses de probabilité","Probability masses"], graphUnavailable:["Graphiques indisponibles.","Graphs unavailable."],
  reviewed:["Évaluation revue","Reviewed evaluation"], measured:["Rappel documentaire mesuré sur le développement, sans inférence.","Measured development retrieval without inference."],
  noReview:["Aucune campagne revue n’est chargée. L’exactitude et la latence restent à mesurer.","No reviewed campaign is loaded. Accuracy and latency remain unmeasured."],
  arms:["A Modèle seul · B Notes · C Outils · D Notes et outils · E Corrections","A Model only · B Notes · C Tools · D Notes and tools · E Corrections"],
  method:["Méthode","Method"], sample:["Questions","Questions"], limits:["Budget / outils","Budget / tools"], concept:["Concepts","Concepts"], toolRecall:["Outils associés","Linked tools"],
  success:["Réussite","Overall success"], coverage:["Couverture","Coverage"], selective:["Exactitude sélective","Selective accuracy"],
  latency:["Inférence médiane (s)","Median inference (s)"], tokens:["Jetons entrée / sortie","Input / output tokens"], failures:["Échecs fournisseur","Provider failures"],
  illustration:["Décision illustrative","Illustrative decision"], illustrationHint:["Exemple théorique, avec des observations fictives.","Theoretical example with illustrative observations."],
  no_fit:["Aucun ajustement empirique disponible.","No empirical fit is available."],
  incompatible_fit:["L’ajustement disponible est incompatible avec cette configuration.","The available fit is incompatible with this configuration."],
  insufficient_families:["Effectif de familles insuffisant.","Too few families support an estimate."],
  statusPartial:["Solution partielle","Partial solution"], diagnostic:["Diagnostic du fournisseur","Provider diagnostic"],
  no_proposed_answer:["Aucune réponse proposée à évaluer.","There is no proposed answer to assess."],
  observe:["Recommandation observée. La réponse du solveur est conservée.","Recommendation recorded. The solver keeps its answer."],
  evidenceGroup:["Groupe d’indices","Evidence group"],
  checkedAfterRepair:["Calcul vérifié après correction","Calculation checked after repair"],
  checkedFirstPlan:["Calcul vérifié au premier plan","Calculation checked on first plan"],
  parameterVariance:["Variance du paramètre","Parameter variance"],
  counts:["Succès / échecs","Successes / failures"], prior:["A priori","Prior"], posterior:["A posteriori","Posterior"],
  mean:["Moyenne a posteriori","Posterior mean"], costs:["Pertes correcte / incorrecte / abstention","Correct / incorrect / abstention losses"],
  expected:["Pertes attendues réponse / abstention","Expected answer / abstention losses"], recommendation:["Recommandation","Recommendation"],
  answer:["Répondre","Answer"], abstain:["S’abstenir","Abstain"],
};
const defaults = {language:"fr", appearance:"system", knowledge:true, tools:true, graphs:false, corrections:true, reasoning:false,
  ranking:"bm25", policy:"verified", top_k:4, max_candidate_tools:6, context_token_budget:1600, profile:""};
const keys = ["language","appearance","knowledge","tools","graphs","corrections","reasoning","ranking","policy","top_k","max_candidate_tools","context_token_budget"];
const numeric = ["top_k","max_candidate_tools","context_token_budget"];
const state = {prefs:{...defaults}, chats:[], active:null, view:"chat"};
let database, session, pending, editing, targetId, retrievalRows, library;
const mq = matchMedia("(max-width: 800px)");
const colorScheme = matchMedia("(prefers-color-scheme: dark)");
const t = (key) => translations[key]?.[state.prefs.language === "en" ? 1 : 0] ?? key;
const active = () => state.chats.find(({id}) => id === state.active);

function node(tag, className, text) {
  const item = document.createElement(tag);
  if (className) item.className = className;
  if (text != null) item.textContent = text;
  return item;
}
function svg(name) {
  const symbol = document.createElementNS("http://www.w3.org/2000/svg","svg");
  symbol.setAttribute("aria-hidden","true");
  const use = document.createElementNS("http://www.w3.org/2000/svg","use");
  use.setAttribute("href",`#${name}`);
  symbol.append(use);
  return symbol;
}
function action(label, icon, onClick, iconOnly = false) {
  const button = node("button", iconOnly ? "icon-button" : "action");
  button.type = "button"; button.title = label; button.setAttribute("aria-label", label);
  button.append(svg(icon));
  if (!iconOnly) button.append(label);
  button.addEventListener("click", onClick);
  return button;
}
function announce(message) { el("announcement").textContent = message; }

function store(mode, operate) {
  return new Promise((resolve, reject) => {
    const started = database.transaction("state", mode);
    const request = operate(started.objectStore("state"));
    started.oncomplete = () => resolve(request.result);
    started.onerror = () => reject(started.error);
    started.onabort = () => reject(started.error);
  });
}
async function openDatabase() {
  database = await new Promise((resolve, reject) => {
    const request = indexedDB.open("alea-conversation", 1);
    request.onupgradeneeded = () => request.result.createObjectStore("state");
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
  return store("readonly", (item) => item.get("workspace"));
}
function save() {
  if (!database) return;
  store("readwrite", (item) => item.put({prefs:state.prefs,chats:state.chats,active:state.active}, "workspace"))
    .catch(() => announce(t("storageError")));
}
function markTheme() {
  document.documentElement.dataset.theme = state.prefs.appearance === "system"
    ? (colorScheme.matches ? "dark" : "light") : state.prefs.appearance;
  document.querySelector('meta[name="theme-color"]').content =
    document.documentElement.dataset.theme === "dark" ? "#111815" : "#f9faf8";
}
function newChat() {
  const chat = {id:crypto.randomUUID(),title:"",turns:[],updated:Date.now()};
  state.chats = state.chats.filter((item) => item.turns.length);
  state.chats.unshift(chat);
  selectChat(chat.id);
}
function selectChat(id) {
  state.active = id; state.view = "chat"; editing = null; el("question").value = "";
  if (mq.matches) sidebar(false);
  render(true); save();
  if (!mq.matches) el("question").focus();
}
function sidebar(open) {
  document.querySelector(".app").classList.toggle("collapsed", !open);
  el("scrim").hidden = !open || !mq.matches;
  el("toggle-sidebar").setAttribute("aria-expanded", String(open));
  el("sidebar").inert = !open;
}
function setView(view) {
  state.view = view;
  if (mq.matches) sidebar(false);
  render();
  if (view !== "chat") el(`${view}-view`)?.querySelector("h1")?.focus({preventScroll:true});
  else if (mq.matches) el("toggle-sidebar").focus();
  if (view === "experiments" && !retrievalRows) {
    fetch("/retrieval.json").then((res) => res.json()).then((data) => {retrievalRows=data; showExperiments();})
      .catch(() => {el("retrieval-caption").textContent=t("unavailable");});
  }
  if (view === "library" && !library) {
    fetch("/api/library").then((res) => {if (!res.ok) throw new Error(); return res.json();})
      .then((data) => {library=data; showLibrary();}).catch(() => {el("library-list").textContent=t("unavailable");});
  }
}
function applyProfile(profile, resetOptions) {
  const item = session.profiles[profile];
  state.prefs.profile = profile;
  el("question").maxLength = item.max_question_chars;
  if (resetOptions) {
    for (const key of numeric) state.prefs[key] = item[key];
    state.prefs.corrections = item.corrections > 0;
    state.prefs.reasoning = item.reasoning;
    state.prefs.ranking = "bm25";
  }
}
function writePreferences() {
  for (const key of keys) {
    if (el(key).type === "checkbox") el(key).checked = state.prefs[key];
    else el(key).value = state.prefs[key];
  }
  el("model").value = state.prefs.profile;
}
function showHistory() {
  const query = el("search").value.trim().toLowerCase();
  const chats = state.chats.filter((chat) => chat.turns.length).sort((a,b) => b.updated-a.updated);
  const rows = [];
  for (const chat of chats) {
    if (query && ![chat.title,...chat.turns.map((turn) => turn.question)].some((value) => value.toLowerCase().includes(query))) continue;
    const row = node("div","history-row"+(chat.id===state.active?" selected":""));
    const button = node("button","history-title",chat.title);
    button.type = "button"; button.title=chat.title;
    button.addEventListener("click",() => selectChat(chat.id));
    row.append(button,
      action(t("rename"),"edit-icon",() => {targetId=chat.id; el("rename-title").value=chat.title; el("rename-dialog").showModal();},true),
      action(t("delete"),"close-icon",() => {targetId=chat.id; el("delete-dialog").showModal();},true));
    rows.push(row);
  }
  el("history").replaceChildren(...(rows.length ? rows : [node("p","history-empty",t(query ? "noMatches" : "noHistory"))]));
}
function textJSON(value) { return node("pre", "", JSON.stringify(value,null,2)); }
function detail(parent, title, ...body) {
  const details = node("details","trace");
  const content = node("div");
  content.append(...body);
  details.append(node("summary","",title),content);
  parent.append(details);
  return details;
}
function clipboard(content) {
  navigator.clipboard.writeText(content).then(() => announce(t("copied")), () => announce(t("copyError")));
}
function download(result) {
  const url = URL.createObjectURL(new Blob([result.exercise_json ?? result.solution_json], {type:"application/json"}));
  const link = node("a"); link.href=url; link.download=result.exercise_json ? "alea-exercise.json" : "alea-solution.json"; link.click();
  setTimeout(() => URL.revokeObjectURL(url),1000);
}
function plain(value) {
  if (typeof value === "string") return value;
  if (value?.numerator !== undefined && value?.denominator !== undefined) return `${value.numerator}/${value.denominator}`;
  return value == null ? "—" : typeof value === "object" ? JSON.stringify(value) : String(value);
}
function labelStatus(status) {
  const names = {solved:"statusSolved",needs_clarification:"statusClarify",unsupported:"statusUnsupported",
    backend_unavailable:"statusBackend",resource_limit:"statusLimit",internal_error:"statusError",validation_failed:"statusInvalid"};
  return t(names[status] ?? "statusError");
}
function traceDetails(body, answer) {
  const group = node("div","details-group");
  const solved = answer.solution;
  const model = solved.mathematical_model;
  const modelling = node("div");
  const properties = [model.target,model.evidence,model.formula?.text];
  if (properties.some(Boolean)) renderMathText(modelling,properties.filter(Boolean).join("\n\n"));
  else modelling.append(node("p","",t("none")));
  if (model.parameters?.length) modelling.append(textJSON(model.parameters));
  detail(group,t("modelling"),modelling);

  const citations = node("div");
  if (!solved.retrieved.length) citations.append(node("p","",t("none")));
  for (const source of solved.retrieved) {
    const heading = node("strong","",source.source_id);
    citations.append(heading,node("p","",[source.file,source.provenance,source.verification].filter(Boolean).join(" · ")));
  }
  const sources = detail(group,t("sources"),citations);
  const disclosure = detail(node("div"),t("solutionDetails"),group);
  disclosure.classList.add("solution-details");
  const chips = node("div","citation-list");
  for (const id of solved.citations) {
    const chip = node("button","",id); chip.type="button";
    chip.addEventListener("click",() => {disclosure.open=true; sources.open=true; sources.scrollIntoView({block:"nearest"}); sources.querySelector("summary").focus();});
    chips.append(chip);
  }
  if (chips.childElementCount) body.append(chips);
  detail(group,t("candidates"),node("p","",solved.resources.candidates.join(" · ") || t("none")));
  detail(group,t("parameters"),answer.trace?.length ? textJSON(answer.trace) : node("p","",t("none")));
  detail(group,t("verification"),node("p","",solved.verification === "calculation_checked" ? t("interpretation") : t("unchecked")),
    ...(solved.limitations ?? []).map((limitation) => node("p","",limitation)));
  detail(group,t("reliability"),observation(answer.reasoning));
  if (answer.diagnostic) detail(group,t("diagnostic"),textJSON(answer.diagnostic));
  detail(group,t("raw"),node("pre","",answer.exercise_json ?? answer.solution_json));
  body.append(disclosure);
}
function renderAnswer(body, answer) {
  if (answer.exercise_status === "partially_solved") {
    body.append(node("strong","",t("statusPartial")));
  } else if (answer.status !== "solved") {
    body.append(node("strong","error-text",labelStatus(answer.status)));
  }
  const narrative = answer.presentation ?? answer.message;
  renderMathText(body,narrative);
  if (answer.status !== "solved" && answer.diagnostic?.message && answer.diagnostic.message !== narrative) {
    body.append(node("p","error-text",answer.diagnostic.message));
  }
  if (answer.result_table) {
    const {columns,rows,total} = answer.result_table;
    const table = node("div","result-table");
    table.append(mathTable(columns,rows));
    if (rows.length < total) table.append(node("p","context-note",`${t("tableRows")} · ${rows.length}/${total}`));
    body.append(table);
  } else if (!answer.presentation && answer.result_text != null) {
    const value = node("strong","result-value");
    value.append(answer.result_precision === "approximate" ? "≈ " : "",exactValue(answer.result_text));
    const result = node("div","result-line");
    result.append(node("span","",t("result")),value);
    body.append(result);
  }
  for (const image of answer.images ?? []) {
    const name = t(({pdf:"density",cdf:"cdf",pmf:"pmf"})[image.kind] ?? image.kind);
    const figure = node("figure"), img = node("img");
    img.src = "data:image/png;base64," + image.base64; img.alt = name;
    figure.append(img,node("figcaption","",name)); body.append(figure);
  }
  if (answer.graph_unavailable) body.append(node("p","error-text",t("graphUnavailable")));
  if (answer.solution) traceDetails(body,answer);
}
function renderThread(scroll) {
  const chat = active(), turns = chat?.turns ?? [];
  el("chat-view").classList.toggle("empty", !turns.length);
  el("welcome").hidden = Boolean(turns.length);
  el("edit-indicator").hidden = editing == null;
  const list = [];
  for (const [index,turn] of turns.entries()) {
    const article = node("article","turn");
    const user = node("div","user-message");
    user.append(node("div","user-text",turn.question),action(t("edit"),"edit-icon",() => {
      if (pending) return;
      editing=index; el("question").value=turn.question; el("question").focus(); renderThread(false);
    }));
    const assistant = node("div","assistant-message"), avatar = node("div","assistant-avatar");
    const logo = svg("mark"); logo.classList.add("brand-icon"); avatar.append(logo);
    const body = node("div","assistant-body"); body.append(node("div","assistant-head","ALEA"));
    if (pending?.turn === turn) body.append(node("p","progress",t(pending.phase)));
    else if (turn.answer) renderAnswer(body,turn.answer);
    else body.append(node("p","error-text",turn.errorDetail || t(turn.error || "interrupted")));
    const actions = node("div","actions");
    if (turn.answer) actions.append(action(t("copy"),"copy-icon",() => clipboard(turn.answer.display)));
    if (turn.answer?.solution) actions.append(action(t("download"),"download-icon",() => download(turn.answer)));
    if (pending?.turn !== turn) actions.append(action(t("retry"),"retry-icon",() => {if (!pending) resubmit(turn.question,index);}));
    body.append(actions); assistant.append(avatar,body); article.append(user,assistant); list.push(article);
  }
  el("timeline").replaceChildren(...list);
  el("send").disabled = !session || !el("question").value.trim() || Boolean(pending);
  el("send").hidden=Boolean(pending);
  el("stop").hidden=!pending;
  el("suggestions").replaceChildren();
  if (!turns.length && session?.profiles[state.prefs.profile]?.backend === "mock") {
    for (const [demo,name] of [["win","probDemo"],["combinations","countDemo"],["normal","normalDemo"],["moments","multiDemo"]]) {
      if (!session.demos[demo]) continue;
      const choice = node("button","suggestion",t(name));
      choice.append(svg("east-icon"));
      choice.addEventListener("click",() => {
        el("question").value=session.demos[demo]; el("question").focus(); renderThread(false);
      });
      el("suggestions").append(choice);
    }
  } else if (!pending && turns.at(-1)?.question === session?.demos.win && turns.at(-1).answer?.status === "solved") {
    const follow = node("button","suggestion",t("followup")); follow.append(svg("east-icon"));
    follow.addEventListener("click",() => {el("question").value=t("followup"); renderThread(false); el("question").focus();});
    el("suggestions").append(follow);
  }
  if (scroll) requestAnimationFrame(() => {el("timeline").lastElementChild?.scrollIntoView({block:"start"});});
}
function definitions(rows) {
  const list = node("dl");
  for (const [key,value] of rows) list.append(node("dt","",t(key)),node("dd","",value));
  return list;
}
function beta(alpha, value) { return `Beta(${plain(alpha)}, ${plain(value)})`; }
function observation(record) {
  const group = node("div");
  if (!record?.estimate) {
    group.append(node("p","",t(record?.fallback ?? "no_fit")));
    return group;
  }
  const {estimate,decision} = record;
  group.append(definitions([
    ["evidenceGroup",record.evidence?.verification === "calculation_checked"
      ? (record.evidence.repaired ? t("checkedAfterRepair") : t("checkedFirstPlan"))
      : t("unchecked")],
    ["counts",`${estimate.successes} / ${estimate.observations-estimate.successes}`],
    ["prior",beta(estimate.prior.alpha,estimate.prior.beta)],["posterior",beta(estimate.posterior.alpha,estimate.posterior.beta)],
    ["mean",plain(estimate.posterior_mean)],["parameterVariance",plain(estimate.parameter_variance)],["expected",`${plain(decision.answer_loss)} / ${plain(decision.abstain_loss)}`],
    ["recommendation",t(decision.recommended)],
  ]),node("p","",t("observe")));
  return group;
}
function showReliability() {
  el("observed-evidence").replaceChildren(observation(active()?.turns.filter((turn) => turn.answer).at(-1)?.answer.reasoning));
  if (typeof mountReliabilityLaboratory === "function") {
    mountReliabilityLaboratory();
    return;
  }
  const demo = session?.illustration;
  if (demo) el("illustration").replaceChildren(definitions([
    ["counts",`${demo.successes} / ${demo.failures}`],["prior",beta(...demo.prior)],["posterior",beta(...demo.posterior)],
    ["mean",demo.mean],["costs",demo.losses.join(" / ")],["expected",`${demo.answer_loss} / ${demo.abstain_loss}`],
    ["recommendation",t(demo.recommendation)],
  ]));
}
function showExperiments() {
  const percent = new Intl.NumberFormat(state.prefs.language,{style:"percent",maximumFractionDigits:2});
  const rate = (value) => typeof value === "number" ? percent.format(value) : "—";
  if (retrievalRows) {
    if (typeof retrievalLaboratory === "function") retrievalLaboratory(retrievalRows);
    el("retrieval-caption").textContent=t("measured");
    el("retrieval-table").replaceChildren(mathTable(["method","sample","limits","concept","toolRecall"].map(t),retrievalRows.flatMap((run) =>
      [["BM25",run.arms.bm25],["Balanced BM25",run.arms.balanced_bm25]].map(([name,record]) =>
        [name,record.questions,`${run.context_limit} / ${run.tool_limit}`,rate(record.concept_recall),rate(record.linked_tool_recall)]))));
  }
  const reviewed=session?.reviewed;
  el("review-caption").textContent=`${t("arms")}\n${reviewed ? `${reviewed.model} · ${reviewed.split}` : t("noReview")}`;
  if (reviewed) el("review-table").replaceChildren(mathTable(["method","sample","success","coverage","selective","latency","tokens","failures"].map(t),Object.entries(reviewed.modes).map(([name,m]) =>
    [name,m.well_posed_trials,rate(m.overall_correctness),rate(m.coverage),rate(m.selective_accuracy),m.median_inference_seconds?.toFixed(2) ?? "—",`${m.prompt_tokens ?? "—"} / ${m.completion_tokens ?? "—"}`,m.backend_failures])));
}
function showLibrary() {
  if (!library) return;
  const query = el("library-search").value.trim().toLowerCase();
  const list = document.createDocumentFragment();
  for (const item of [...library.concepts,...library.tools]) {
    const content=[item.title,item.description,item.formula,item.excerpt].filter(Boolean).join("\n");
    if (!`${item.id} ${content}`.toLowerCase().includes(query)) continue;
    const paragraph=node("div"); renderMathText(paragraph,content);
    detail(list,item.title ? `${item.title} · ${item.id}` : item.id,paragraph);
  }
  el("library-list").replaceChildren(list.childElementCount ? list : node("p","",t("noMatches")));
}
function render(scroll=false) {
  document.documentElement.lang=state.prefs.language; markTheme();
  document.querySelectorAll("[data-i]").forEach((element) => {element.textContent=t(element.dataset.i);});
  const labels = {"toggle-sidebar":"sidebar","close-sidebar":"sidebar",scrim:"sidebar",theme:"theme",
    "open-settings":"settings",send:"send",stop:"stop",search:"search","library-search":"librarySearch"};
  for (const [id,label] of Object.entries(labels)) {
    el(id).setAttribute("aria-label",t(label));
    el(id).title=t(label);
  }
  el("search").placeholder=t("search");
  el("library-search").placeholder=t("librarySearch");
  el("question").placeholder=t("questionPlaceholder");
  el("view-title").textContent=state.view === "chat" ? (active()?.title || t("atelier")) : t(state.view);
  const model=session?.profiles[state.prefs.profile];
  el("profile-label").textContent=model?.backend==="mock" ? t("mock") : model?.model || state.prefs.profile;
  el("quick-graphs").setAttribute("aria-pressed",String(state.prefs.graphs));
  document.querySelectorAll("[data-view]").forEach((button) => {
    if (button.dataset.view === state.view) button.setAttribute("aria-current","page"); else button.removeAttribute("aria-current");
  });
  for (const view of ["chat","experiments","tests","reliability","library"]) el(`${view}-view`).hidden=view!==state.view;
  showHistory();
  if (state.view === "chat") renderThread(scroll);
  if (state.view === "experiments") {
    showExperiments();
    if (typeof reviewedLaboratory === "function") reviewedLaboratory(session?.reviewed);
  }
  if (typeof mountLaboratory === "function") mountLaboratory();
  if (state.view === "reliability") showReliability();
  if (state.view === "library") showLibrary();
}
function historyBefore(chat, index) {
  return chat.turns.slice(Math.max(0,index-6),index).map((turn) => ({
    question:turn.question.slice(0,1800),
    state:turn.answer?.tutor_state ?? "",
    summary:(turn.answer?.context_summary ?? turn.answer?.result_text ?? turn.answer?.message ?? "").slice(0,350),
  }));
}
async function ask(chat, turn, history) {
  const controller = new AbortController();
  const request = {controller,turn,phase:"connection"};
  pending=request; chat.updated=Date.now(); render(true); save();
  const prefs={...state.prefs};
  try {
    const response=await fetch("/api/conversation",{method:"POST",headers:{"Content-Type":"application/json"},signal:controller.signal,
      body:JSON.stringify({question:turn.question,language:prefs.language,knowledge:prefs.knowledge,tools:prefs.tools,graphs:prefs.graphs,
        profile:prefs.profile,history,options:{balanced:prefs.ranking==="balanced",policy:prefs.policy,corrections:prefs.corrections,
          reasoning:prefs.reasoning,...Object.fromEntries(numeric.map((key) => [key,prefs[key]]))}})});
    if (!response.ok) {
      const failure = await response.json().catch(() => null);
      turn.errorDetail = failure?.error ? `HTTP ${response.status} · ${failure.error}` : `HTTP ${response.status}`;
      throw new Error("Failed conversation request");
    }
    if (!response.body) throw new Error("Response missing");
    const reader=response.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer="";
    try {
      while (true) {
        const {done,value}=await reader.read();
        if (done) break;
        buffer+=value;
        const lines=buffer.split("\n"); buffer=lines.pop();
        for (const line of lines) {
          if (!line) continue;
          const event=JSON.parse(line);
          if (event.error) {
            turn.errorDetail = event.error;
            throw new Error("Conversation event error");
          }
          if (event.phase) {
            request.phase=event.phase==="retrieval"?"retrievalPhase":event.phase;
            if (chat.id===state.active && state.view==="chat") renderThread(true);
            announce(t(request.phase));
          }
          if (event.answer) turn.answer=event.answer;
        }
      }
    } finally {reader.releaseLock();}
    if (!turn.answer) throw new Error("Response incomplete");
  } catch (error) {
    turn.error=error.name==="AbortError" ? "interrupted" : "requestError";
  } finally {
    pending=null; save(); render(true);
    announce(turn.error ? t(turn.error) : labelStatus(turn.answer?.status));
  }
}
function resubmit(question, index) {
  let chat=active();
  if (!chat) {newChat();chat=active();}
  if (index != null && index < chat.turns.length-1) {
    chat={id:crypto.randomUUID(),title:chat.title,updated:Date.now(),turns:chat.turns.slice(0,index)};
    state.chats.unshift(chat); state.active=chat.id;
  } else if (index != null) chat.turns.splice(index);
  const previous=historyBefore(chat,chat.turns.length);
  const turn={question};
  if (!chat.title) chat.title=question.replace(/\s+/g," ").slice(0,64);
  chat.turns.push(turn);
  el("question").value=""; editing=null;
  ask(chat,turn,previous);
}

el("new-chat").addEventListener("click",newChat);
el("search").addEventListener("input",showHistory);
el("library-search").addEventListener("input",showLibrary);
document.querySelectorAll("[data-view]").forEach((button) => button.addEventListener("click",() => setView(button.dataset.view)));
document.querySelector(".identity").addEventListener("click",(event) => {event.preventDefault();setView("chat");});
el("toggle-sidebar").addEventListener("click",() => sidebar(true));
el("close-sidebar").addEventListener("click",() => {sidebar(false);el("toggle-sidebar").focus();});
el("scrim").addEventListener("click",() => sidebar(false));
mq.addEventListener("change",() => sidebar(!mq.matches));
colorScheme.addEventListener("change",markTheme);
el("theme").addEventListener("click",() => {
  state.prefs.appearance=document.documentElement.dataset.theme==="dark"?"light":"dark";
  writePreferences(); markTheme(); save();
});
for (const id of ["open-settings","open-settings-side","compose-settings"]) el(id).addEventListener("click",() => el("settings").showModal());
document.querySelectorAll("[data-close]").forEach((button) => button.addEventListener("click",() => el(button.dataset.close).close()));
for (const key of keys) el(key).addEventListener("change",() => {
  const field=el(key);
  if (numeric.includes(key) && (!field.value || !field.validity.valid)) {
    field.value=state.prefs[key]; return;
  }
  state.prefs[key]=field.type==="checkbox" ? field.checked : numeric.includes(key) ? Number(field.value) : field.value;
  save();render();
});
el("model").addEventListener("change",() => {applyProfile(el("model").value,true);writePreferences();save();render();});
el("quick-graphs").addEventListener("click",() => {state.prefs.graphs=!state.prefs.graphs;writePreferences();save();render();});
el("cancel-edit").addEventListener("click",() => {editing=null;el("question").value="";el("question").focus();renderThread(false);});
el("question").addEventListener("input",() => {el("send").disabled=!session || Boolean(pending) || !el("question").value.trim();});
el("composer").addEventListener("submit",(event) => {
  event.preventDefault(); const question=el("question").value.trim();
  if (session && question && !pending) resubmit(question,editing);
});
el("question").addEventListener("keydown",(event) => {
  if (event.key==="Enter" && !event.shiftKey && !event.isComposing) {event.preventDefault();el("composer").requestSubmit();}
});
el("stop").addEventListener("click",() => pending?.controller.abort());
el("rename-form").addEventListener("submit",(event) => {
  event.preventDefault();
  const chat=state.chats.find(({id}) => id===targetId), title=el("rename-title").value.trim();
  if (chat && title) {chat.title=title;save();render();}
  el("rename-dialog").close();
});
el("delete-confirm").addEventListener("click",() => {
  const chat=state.chats.find(({id}) => id===targetId);
  if (chat?.turns.includes(pending?.turn)) pending.controller.abort();
  state.chats=state.chats.filter(({id}) => id!==targetId);
  if (state.active===targetId) {
    if (state.chats[0]) selectChat(state.chats[0].id);else newChat();
  }
  el("delete-dialog").close();save();render();
});
document.addEventListener("keydown",(event) => {
  if ((event.ctrlKey || event.metaKey) && event.shiftKey && event.key.toLowerCase()==="o") {event.preventDefault();newChat();}
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase()==="k") {event.preventDefault();sidebar(true);el("search").focus();}
});

async function initialize() {
  sidebar(!mq.matches);
  let saved;
  try {
    saved=await openDatabase();
    if (saved) {state.prefs={...defaults,...saved.prefs};state.chats=saved.chats;state.active=saved.active;}
  } catch {announce(t("storageError"));}
  try {
    const response=await fetch("/api/session");
    if (!response.ok) throw new Error();
    session=await response.json();
    if (!saved) state.prefs.language=session.language;
    const selected=session.profiles[state.prefs.profile] ? state.prefs.profile : session.current_profile;
    applyProfile(selected,!saved || selected!==saved.prefs.profile);
    for (const [profile,item] of Object.entries(session.profiles)) {
      const option=node("option","",item.model ? `${profile} · ${item.model}` : profile);option.value=profile;el("model").append(option);
    }
  } catch {announce(t("unavailable"));el("compose-note").removeAttribute("data-i");el("compose-note").textContent=t("unavailable");}
  if (!active()) newChat();
  writePreferences();render(true);
}
initialize();
