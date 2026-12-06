"use strict";

const labText = (en, fr) => state.prefs.language === "fr" ? fr : en;
const labPercent = (value) => value == null ? "—" :
  new Intl.NumberFormat(state.prefs.language, {style:"percent", maximumFractionDigits:1}).format(value);
const control = (tag, attributes={}) => Object.assign(document.createElement(tag), attributes);
const labButton = (en, fr, action) => {
  const button = node("button", "button", labText(en, fr));
  button.type = "button";
  button.addEventListener("click", action);
  return button;
};
const labField = (en, fr, widget) => {
  const label = node("label"); label.append(node("span","",labText(en,fr)),widget); return label;
};
const selectFrom = (entries) => {
  const select = control("select");
  for (const [value, label] of entries) select.append(new Option(label, value));
  return select;
};
const labMean = (values) => values.length ? values.reduce((a,b) => a+b,0)/values.length : null;
const nums = (rows, key) => rows.map((r) => r[key]).filter(Number.isFinite);

async function labRequest(path, data) {
  const response = await fetch(path, data ? {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)} : {});
  const result = await response.json();
  if (!response.ok) throw new Error(result.error);
  return result;
}

function labDownload(filename, file) {
  const url = URL.createObjectURL(file);
  const link = node("a");
  link.href=url; link.download=filename; link.click();
  setTimeout(() => URL.revokeObjectURL(url),1000);
}

function labChart(title, caption, series, options={}) {
  const {min=0,max=1,xStart="1",xEnd=null,fraction=true,categories}=options;
  const figure = node("figure","lab-chart");
  const svgNS = "http://www.w3.org/2000/svg";
  function draw(tag, attrs, label) {
    const item = document.createElementNS(svgNS, tag);
    for (const [key,value] of Object.entries(attrs)) item.setAttribute(key,String(value));
    if (label != null) item.textContent = label;
    svg.append(item);
    return item;
  }
  const svg = document.createElementNS(svgNS, "svg");
  svg.setAttribute("viewBox","0 0 640 255");
  svg.setAttribute("role","img");
  svg.style.stroke="none";
  svg.setAttribute("aria-label",title);
  draw("title",{},title); draw("desc",{},caption);
  draw("rect",{width:640,height:255,fill:"#fff"});
  const length = Math.max(1,...series.map((s) => s.points.length));
  for (const y of [0,0.25,0.5,0.75,1]) {
    draw("line",{x1:52,x2:620,y1:205-y*170,y2:205-y*170,stroke:"#dddddd"});
    draw("text",{x:8,y:210-y*170,fill:"#19312c","font-size":12},fraction ? labPercent(min+y*(max-min)) : (min+y*(max-min)).toPrecision(3));
  }
  const palette = ["#08735d","#993c15","#384cad","#93358e","#147497","#4d4d4d"];
  series.forEach(({name,points,positions:xs},index) => {
    const color=palette[index%palette.length];
    if (categories) {
      const step=568/categories.length, width=step*0.8/series.length;
      points.forEach((value,i)=>{
        if (!Number.isFinite(value)) return;
        const height=(value-min)*170/(max-min);
        const x=52+i*step+step*0.1+width*index;
        const bar=draw("rect",{x,y:205-height,width:Math.max(1,width-2),height,fill:color});
        const label=document.createElementNS(svgNS,"title");
        label.textContent=`${name} · ${categories[i]}: ${fraction?labPercent(value):value}`;
        bar.append(label);
      });
    } else {
      const positions=points.map((value,i) => [52 + 568*(xs?.[i] ?? i/Math.max(1,length-1)),205-(value-min)*170/(max-min)]);
      if (positions.length) {
        draw("polyline",{points:positions.map((xy)=>xy.join(",")).join(" "),fill:"none",stroke:color,"stroke-width":3});
        const [cx,cy] = positions.at(-1);
        draw("circle",{cx,cy,r:3.5,fill:color});
      }
    }
    draw("text",{x:52+index*94,y:241,fill:color,"font-size":12},name);
  });
  if (categories) categories.forEach((label,i)=>draw("text",{
    x:52+(i+0.5)*568/categories.length,y:222,fill:"#19312c","font-size":11,"text-anchor":"middle",
  },label));
  else {
    draw("text",{x:50,y:16,fill:"#19312c","font-size":12},xStart);
    draw("text",{x:620,y:16,fill:"#19312c","font-size":12,"text-anchor":"end"},xEnd ?? String(length));
  }
  const serialize=()=>new XMLSerializer().serializeToString(svg);
  function svgBlob() {
    return new Blob([serialize()],{type:"image/svg+xml;charset=utf-8"});
  }
  figure.append(node("figcaption","",title),svg,node("p","",caption),
    labButton("Export SVG","Exporter SVG",() => labDownload("alea-observations.svg",svgBlob())),
    labButton("Export PNG","Exporter PNG",() => {
      const image=new Image();
      image.onload=() => {
        const canvas=control("canvas",{width:1280,height:510});
        canvas.getContext("2d").drawImage(image,0,0,1280,510);
        canvas.toBlob((blob) => {if (blob) labDownload("alea-observations.png",blob);});
      };
      image.src="data:image/svg+xml;charset=utf-8,"+encodeURIComponent(serialize());
    }));
  return figure;
}

function labHistogram(title, caption, modes, trials, values, units) {
  const samples=modes.map((mode)=>({name:mode,values:values(trials.filter((row)=>row.mode===mode))}));
  const total=samples.reduce((n,s)=>n+s.values.length,0);
  if (!total) return null;
  const upper=Math.max(1,...samples.flatMap((s)=>s.values));
  const bins=8;
  const series=samples.map(({name,values})=>{
    const points=Array(bins).fill(0);
    for (const value of values) points[Math.min(bins-1,Math.floor(value/upper*bins))]++;
    return {name,points,positions:points.map((_,i)=>(i+0.5)/bins)};
  });
  return labChart(title,`${caption} · ${labText("Counts in eight equal-width bins","Effectifs par classe, huit classes de même largeur")} · ${units} · ${samples.map((s)=>`${s.name}: n=${s.values.length}`).join(" · ")}`,
    series,{max:Math.max(1,...series.flatMap((s)=>s.points)),fraction:false,xStart:"0", xEnd:upper.toPrecision(3)});
}

let labMountKey = "", labTimer, labInFlight=false, labVisibleView;
let labResults, labStatus, labDetails, labError, labLastResultKey, labStop;
async function pollLaboratory() {
  if (labInFlight || !labResults || !["experiments","tests"].includes(state.view)) return;
  labInFlight=true;
  const requestedView = state.view;
  try {
    const snapshot=await labRequest("/api/lab");
    if (requestedView !== state.view) return;
    renderLaboratory(snapshot);
  } catch {
    labStatus.textContent=labText("Local laboratory unavailable.","Laboratoire local indisponible.");
  } finally {
    labInFlight=false;
  }
}
function renderLaboratory(snapshot) {
  const {state:status,seconds,name,events,summary,trials,exit_code:exit}=snapshot;
  labStop.disabled=status!=="running";
  if (status === "idle" || (state.view === "tests") !== (name === "verification")) {
    labStatus.textContent = labText("No run in this view.","Aucune exécution dans cette vue.");
    labDetails.replaceChildren(); labResults.replaceChildren(); return;
  }
  const localized = {
    running:labText("Running","En cours"), stopping:labText("Stopping","Arrêt demandé"),
    cancelled:labText("Stopped","Arrêté"), finished:labText("Completed","Terminé"), failed:labText("Failed","Échec"),
  };
  const latest = trials.at(-1);
  const progress = state.view === "tests"
    ? `${summary.collected ?? "—"} ${labText("collected","collectés")}`
    : `${summary.completed ?? 0}/${summary.trials ?? "—"} · ${summary.mode ?? "—"}`;
  const label = `${localized[status]} · ${progress} · ${seconds.toFixed(0)} s${exit == null ? "" : ` · ${labText("exit","sortie")} ${exit}`}`;
  if (labStatus.textContent !== label) labStatus.textContent=label;
  const lastEvent=events.at(-1);
  const key=JSON.stringify([status,name,summary,events.length,lastEvent,latest]);
  if (key === labLastResultKey) return;
  labLastResultKey=key;
  const failures=events.filter((event) => event.details && event.kind !== "progress");
  labDetails.replaceChildren(...failures.slice(-35).map((entry) =>
    detail(node("div"),entry.test ?? entry.kind,node("pre","",entry.details))));
  if (state.view === "tests") {
    const counts=summary.counts ?? {
      passed:summary.test_passed ?? 0,failed:summary.test_failed ?? 0,skipped:summary.test_skipped ?? 0,
    };
    labResults.replaceChildren(mathTable([labText("Outcome","Résultat"),labText("Count","Nombre")],
      Object.entries({...counts, subtests:(summary.subtest_passed??0)+(summary.subtest_failed??0)+(summary.subtest_skipped??0)})
        .map(([label,count])=>[label,count])));
    return;
  }
  if (!summary.campaign) return;
  const modes=summary.modes ?? [];
  const scoreable=(rows)=>rows.filter((r)=>!r.exclusion && typeof r.numerical_agreement==="boolean");
  const coverage=(rows)=>labMean(rows.map((r)=>Number(r.coverage)));
  const scoredRate=(rows)=>labMean(scoreable(rows).map((r)=>Number(r.numerical_agreement)));
  const lines=modes.map((mode) => {
    const rows=trials.filter((r)=>r.mode===mode), scored=scoreable(rows);
    const elapsed=nums(rows,"latency_seconds").sort((a,b)=>a-b);
    const tokens=(field) => {
      const values=nums(rows,field);
      return values.length ? `${values.reduce((a,b)=>a+b,0)} (n=${values.length})` : "—";
    };
    const count = (field) => nums(rows,field).reduce((sum,n)=>sum+n,0);
    const executed = rows.filter((r)=>typeof r.execution_success==="boolean");
    const calls = rows.length ? `${count("provider_calls_ok")} / ${count("provider_calls_failed")}` : "—";
    const toolCalls = executed.length ? `${count("tool_calls")} / ${count("failed_tool_calls")}` : "—";
    const checked = executed.length ? `${executed.filter((r)=>r.execution_success).length}/${executed.length}` : "—";
    return [mode,rows.length,rows.length-scored.length,labPercent(scoredRate(rows)),
      labPercent(coverage(rows)),rows.filter((r)=>r.operational_failure).length,calls,checked,toolCalls,
      rows.filter((r)=>r.coverage).length,
      rows.filter((r)=>["needs_clarification","unsupported"].includes(r.status)).length,
      scored.filter((r)=>r.numerical_agreement===true).length,
      scored.filter((r)=>r.coverage && r.numerical_agreement===false).length,
      rows.filter((r)=>r.corrected).length,
      elapsed.length ? `${elapsed[Math.ceil(elapsed.length*0.5)-1].toFixed(2)} / ${elapsed[Math.ceil(elapsed.length*0.95)-1].toFixed(2)}` : "—",
      tokens("prompt_tokens"),tokens("completion_tokens"),
      labPercent(labMean(nums(rows,"retrieval_recall"))),
      labPercent(labMean(nums(rows,"linked_tool_recall")))];
  });
  const series=modes.map((name) => {
    let successes=0;
    const points=scoreable(trials.filter((r)=>r.mode===name)).map((r,i)=>(successes+=Number(r.numerical_agreement))/(i+1));
    return {name,points};
  });
  const info = `Reference-v1 · ${summary.split} · ${summary.preset} · ${summary.model} · ${summary.campaign}`;
  const chapterLines=[...new Set(trials.map((r)=>r.chapter))].flatMap((chapter)=>
    modes.flatMap((mode)=>{
      const rows=trials.filter((r)=>r.chapter===chapter&&r.mode===mode);
      return rows.length ? [[chapter,mode,rows.length,labPercent(scoredRate(rows)),labPercent(coverage(rows))]] : [];
    }));
  labResults.replaceChildren(node("p","",info),
    node("p","",summary.question ?? ""),
    node("p","",summary.interruption ? `${labText("Provider interruption","Interruption du fournisseur")} · ${summary.interruption} · ${summary.provider_diagnostic?.message ?? ""}` : ""),
    node("p","",latest ? `${latest.id} · ${latest.mode} · ${latest.status} · ${labText("Reference","Référence")} ${latest.reference}` : ""),
    node("p","",labText(
      "Live observations. Numerical agreement excludes questions without an automatic score. Answered trials await independent review.",
      "Observations en direct. L’accord numérique exclut les questions sans score automatique. Les réponses attendent une revue indépendante.")),
    mathTable(["Mode","N",labText("Unscored","Non notés"),labText("Numeric agreement","Accord numérique"),
      labText("Coverage", "Couverture"),labText("Operational failures","Échecs opérationnels"),
      labText("Provider calls OK / failed","Appels fournisseur réussis / échoués"),
      labText("Checked executions","Calculs validés"),
      labText("Tool calls total / failed","Appels d’outils / échecs"),
      labText("Pending review","À revoir"),labText("Abstained","Abstentions"),
      labText("Numeric matches","Accords numériques"),labText("Numeric disagreements","Désaccords numériques"),
      labText("Corrected trials","Essais corrigés"),labText("Latency p50/p95 (s)","Latence p50/p95 (s)"),
      labText("Input tokens","Jetons entrée"),labText("Output tokens","Jetons sortie"),
      labText("Concept recall","Rappel concepts"),labText("Linked tool recall","Rappel outils associés")],lines),
    mathTable([labText("Chapter","Chapitre"),"Mode","N",labText("Numeric agreement","Accord numérique"),labText("Coverage","Couverture")],chapterLines));
  if (series.some(({points})=>points.length)) labResults.append(labChart(
    labText("Cumulative numerical agreement","Accord numérique cumulé"),
    `${info} · ${labText("Unreviewed, scorable observations by mode","Observations avec score automatique et sans revue, par mode")} · ${series.map(({name,points})=>`${name}: n=${points.length}`).join(" · ")}`,series));
  const coverageSeries=modes.map((name)=>{
    let answered=0;
    return {name,points:trials.filter((r)=>r.mode===name).map((r,i)=>(answered+=Number(r.coverage))/(i+1))};
  });
  if (trials.length) labResults.append(labChart(
    labText("Cumulative answer coverage","Couverture cumulée des réponses"),
    `${info} · ${labText("Solved among completed trials, pending review","Résolues parmi les essais terminés, en attente de revue")}`,
    coverageSeries));
  if (trials.length) {
    const categories=[labText("Match","Accord"),labText("Mismatch","Désaccord"),labText("Abstention","Abstention"),
      labText("To review","À revoir"),labText("Provider","Fournisseur")];
    const counts=modes.map((name)=>{
      const rows=trials.filter((r)=>r.mode===name), scored=scoreable(rows);
      return {name,points:[
        scored.filter((r)=>r.numerical_agreement).length,
        scored.filter((r)=>r.coverage&&!r.numerical_agreement).length,
        rows.filter((r)=>["needs_clarification","unsupported"].includes(r.status)).length,
        rows.filter((r)=>r.coverage).length,
        rows.filter((r)=>r.operational_failure).length,
      ]};
    });
    labResults.append(labChart(labText("Trial outcomes before review","Résultats des essais avant revue"),
      `${info} · n=${trials.length} · ${labText("Categories can overlap. Match and mismatch use automatic score targets.",
      "Les catégories peuvent se recouvrir. Accords et désaccords reposent sur le score automatique.")}`,
      counts,{categories,max:Math.max(1,...counts.flatMap((s)=>s.points)),fraction:false}));
  }
  const latency=labHistogram(labText("Inference latency distribution","Distribution de la latence d’inférence"),
    info,modes,trials,(rows)=>nums(rows,"latency_seconds"),"s");
  const tokens=labHistogram(labText("Reported token consumption per trial","Jetons déclarés par essai"),
    info,modes,trials,(rows)=>rows.filter((r)=>r.prompt_tokens!=null&&r.completion_tokens!=null)
      .map((r)=>r.prompt_tokens+r.completion_tokens),labText("Input + output tokens","Jetons d’entrée + sortie"));
  for (const graph of [latency,tokens]) if (graph) labResults.append(graph);

}

function mountLaboratory() {
  if (!session || !["tests","experiments"].includes(state.view)) {
    if (labVisibleView) labMountKey="";
    labVisibleView=undefined;
    clearInterval(labTimer);
    return;
  }
  const key=`${state.view}-${state.prefs.language}`;
  if (key === labMountKey) return;
  labMountKey=key; labVisibleView=state.view; labLastResultKey="";
  const parent=el(state.view==="tests"?"verification-lab":"campaign-lab");
  const form=node("div","lab-form"), actions=node("div","lab-actions");
  labStatus=node("p","lab-status");
  labStatus.setAttribute("role","status");
  labResults=node("div","lab-results");
  labDetails=node("div","lab-details");
  labError=node("p","error-text"); labError.setAttribute("role","alert");
  const submit=async (path,data) => {
    labError.textContent="";
    try {return await labRequest(path,data);}
    catch (error) {labError.textContent=error.message;return null;}
  };
  if (state.view==="tests") {
    const group=selectFrom([
      ["all",labText("Complete suite","Suite complète")],["math",labText("Mathematics","Mathématiques")],
      ["retrieval",labText("Retrieval","Recherche")],["agent",labText("Agent and validation","Agent et validation")],
      ["reasoning",labText("Probabilistic reasoning","Raisonnement probabiliste")],
      ["interface",labText("Interface","Interface")],["lint",labText("Strict quality gates","Contrôles de qualité stricts")],
    ]);
    form.append(labField("Test group","Groupe de tests",group));
    actions.append(labButton("Run verification","Lancer la vérification",async ()=>{
      await submit("/api/lab",{action:"verification", group:group.value});
      pollLaboratory();
    }));
    parent.replaceChildren(node("p","",labText(
      "These commands check software behavior. Overall answer correctness requires independent scientific review.",
      "Ces commandes vérifient le logiciel. L’exactitude des réponses requiert une revue scientifique indépendante.")));
  } else {
    const providers=Object.entries(session.profiles).filter(([,p])=>p.campaign);
    const profile=selectFrom(providers.map(([key,value])=>[key,`${key} · ${value.model}`]));
    const preset=selectFrom([
      ["quick",labText("Quick demonstration · A/E","Démonstration · A/E")],
      ["development",labText("24-question A–E development","Développement A–E · 24 questions")],
      ["retrieval","BM25 / Balanced BM25"],["full",labText("Full development","Développement complet")],
      ["held-out",labText("Frozen held-out scope","Évaluation finale figée")],
      ["custom",labText("Custom development scope","Développement personnalisé")],
    ]);
    const seed=control("input",{type:"number",min:0,max:4294967295,placeholder:labText("Profile default","Valeur du profil")});
    const repetitions=control("input",{type:"number",min:1,max:5,value:1});
    const output=control("input",{type:"number",min:1,placeholder:labText("Profile limit","Limite du profil")});
    const requests=control("input",{type:"number",min:1,max:10000,value:2000});
    const count=control("input",{type:"number",min:1,max:122,value:12});
    const chapter=selectFrom([["",labText("All","Tous")],...["COMB","PROB","DISCRETE","CONTINUOUS"].map((c)=>[c,c])]);
    const difficulty=selectFrom([["",labText("All","Toutes")],...["introductory","intermediate","advanced"].map((c)=>[c,c])]);
    const category=selectFrom([["",labText("All","Toutes")],...["multi_step","theory","direct_computation","edge_case","model_identification","graphical"].map((c)=>[c,c])]);
    const mode=selectFrom(["A","B","C","D","E","D-balanced"].map((c)=>[c,c])); mode.multiple=true;
    [...mode.options].forEach((option)=>{option.selected=option.value!=="D-balanced";});
    const resume=control("input",{type:"text",maxLength:32,spellcheck:false});
    const providerField=labField("Provider","Fournisseur",profile);
    providerField.className="lab-provider";
    form.append(providerField,labField("Preset","Préréglage",preset),
      labField("Seed","Graine",seed),labField("Repetitions","Répétitions",repetitions),
      labField("Output tokens per call","Jetons de sortie par appel",output),
      labField("Request ceiling","Plafond de requêtes",requests),
      labField("Resume campaign ID","ID de campagne à reprendre",resume));
    const filters=node("div","lab-form");
    filters.hidden=true;
    filters.append(labField("Question limit","Limite de questions",count),labField("Chapter","Chapitre",chapter),
      labField("Difficulty","Difficulté",difficulty),labField("Category","Catégorie",category),
      labField("Configurations","Configurations",mode));
    form.append(filters); preset.addEventListener("change",()=>{filters.hidden=preset.value!=="custom";});
    const preview=node("div","lab-preview");
    parent.replaceChildren(node("p","",providers.length ?
      labText("Preview request limits before sending public reference questions to the selected model.",
        "Examinez les limites de requêtes avant tout envoi de questions publiques au modèle.") :
      labText("No real provider was enabled at launch. Run make configure and restart ALEA.",
        "Aucun fournisseur réel activé au lancement. Lancez make configure et redémarrez ALEA.")));
    const plan=labButton("Preview experiment","Préparer l’expérience",async ()=>{
      preview.replaceChildren();
      const data={action:"campaign",preset:preset.value,profile:profile.value,
        repetitions:Number(repetitions.value),requests:Number(requests.value),resume:resume.value.trim()};
      if (seed.value!=="") data.seed=Number(seed.value);
      if (output.value!=="") data.output_tokens=Number(output.value);
      if (preset.value==="custom") Object.assign(data,{chapter:chapter.value,difficulty:difficulty.value,
        category:category.value,count:Number(count.value),modes:[...mode.selectedOptions].map((o)=>o.value)});
      const planned=await submit("/api/lab/preview",data);
      if (!planned) return;
      const confirm=labButton(data.resume?"Authorize resume":"Authorize and run",
        data.resume?"Autoriser la reprise":"Autoriser et lancer",async ()=>{
          confirm.disabled=true;
          const started=await submit("/api/lab",{...data,authorized:true});
          if (!started) confirm.disabled=false;
          pollLaboratory();
        });
      preview.replaceChildren(node("p","",`${planned.model} · Reference-v1 ${planned.split} · ${planned.modes.join(", ")}`),
        node("p","",`${planned.questions} ${labText("questions","questions")} · ${planned.trials} ${labText("trials","essais")} · ≤ ${planned.request_ceiling} ${labText("requests","requêtes")} · ≤ ${planned.output_token_ceiling} ${labText("output tokens","jetons de sortie")}`),
        node("p","",labText("Check your account quota. Billable profiles are disabled.", "Vérifiez le quota du compte. Les profils payants sont désactivés.")),confirm);
    });
    plan.disabled=!providers.length;
    actions.append(plan,preview);
  }
  labStop=labButton("Stop current run","Arrêter l’exécution",async ()=>{
    await submit("/api/lab",{action:"cancel"}); pollLaboratory();
  });
  labStop.disabled=true;
  actions.append(labStop);
  parent.append(form,actions,labError,labStatus,labResults,labDetails);
  clearInterval(labTimer);
  labTimer=setInterval(pollLaboratory,1200);
  pollLaboratory();
}

function retrievalLaboratory(runs) {
  const parent=el("retrieval-analysis");
  const charts=runs.flatMap((run)=>{
    const modes=[["BM25",run.arms.bm25],["Balanced BM25",run.arms.balanced_bm25]];
    if (!modes.every(([,m])=>Number.isFinite(m.concept_recall)&&Number.isFinite(m.linked_tool_recall))) return [];
    return [labChart(labText("Concept and linked tool recall","Rappel des concepts et des outils associés"),
      `Reference-v1 · ${labText("Historical offline development retrieval, primary roots","Recherche historique hors ligne, exercices principaux de développement")} · n=${modes[0][1].questions} · ${run.context_limit} ${labText("context units","unités de contexte")} · ${run.tool_limit} ${labText("candidate tools","outils candidats")}`,
      modes.map(([name,m])=>({name,points:[m.concept_recall,m.linked_tool_recall]})),
      {categories:[labText("Concepts","Concepts"),labText("Tools","Outils")]})];
  });
  parent.replaceChildren(...charts);
}

function reviewedLaboratory(report) {
  const parent=el("review-analysis");
  if (!report) { parent.replaceChildren(); return; }
  const arms=Object.entries(report.modes);
  const stamp=`${report.dataset ?? "Reference-v1"} · ${report.split} · ${report.selection ?? "—"} · ${report.model}`;
  const reviewed=labText("Historical independently reviewed campaign. In-scope solvable trials include failures as zero.",
    "Campagne historique avec revue indépendante. Les échecs valent zéro pour les exercices résolubles.");
  const sections=[node("p","",`${stamp} · ${reviewed}`)];
  const values=arms.flatMap(([mode,row])=>{
    const b=row.bernoulli;
    if (!b) return [];
    const support=row.family_success;
    const conditional=row.correctness_given_correct_modeling;
    const interval=support?.descriptive_interval95?.map(labPercent).join(" – ") ?? "—";
    return [[mode,`p̂ = ${b.successes}/${b.trials} = ${b.mean}`,`p̂(1−p̂) = ${b.variance}`,
      `${support?.families ?? "—"} · ${interval}`,
      conditional ? `${labPercent(conditional.rate)} (n=${conditional.reviewed}, f=${conditional.families})` : "—",
      labPercent(row.tool_selection_correct?.rate),labPercent(row.parameters_correct?.rate)]];
  });
  if (values.length) sections.push(node("h3","",labText("Empirical Bernoulli model","Modèle de Bernoulli empirique")),mathTable(
    ["Mode","E(X)","Var(X)",labText("Families · descriptive 95% interval","Familles · intervalle descriptif à 95%"),
      labText("P(correct | correct model)","P(correct | modèle correct)"),
      labText("Reviewed tool choice","Choix d’outil revu"),labText("Reviewed parameters","Paramètres revus")],values));
  const sample=arms.map(([name,row])=>`${name}: n=${row.well_posed_trials}`).join(" · ");
  const reviewedSummary=arms.map(([name,row])=>({name,points:[row.overall_correctness,row.coverage,row.selective_accuracy]}));
  if (reviewedSummary.some((s)=>s.points.some(Number.isFinite))) sections.push(labChart(
    labText("Reviewed correctness and answer coverage","Exactitude revue et couverture"),
    `${stamp} · ${reviewed} · ${sample}`,reviewedSummary,
    {categories:[labText("Correctness","Exactitude"),labText("Coverage","Couverture"),labText("Selective","Sélective")]}));
  const reviewedTools=arms.map(([name,row])=>({name,points:[row.tool_selection_correct?.rate,row.parameters_correct?.rate]}));
  if (reviewedTools.some((s)=>s.points.some(Number.isFinite))) sections.push(labChart(
    labText("Reviewed tool and parameter correctness","Choix des outils et paramètres revus"),
    `${stamp} · ${labText("Rates exclude absent labels.","Les taux excluent les annotations absentes.")} · ${arms.map(([name,r])=>`${name}: n=${r.tool_selection_correct?.reviewed??0}/${r.parameters_correct?.reviewed??0}`).join(" · ")}`,
    reviewedTools,{categories:[labText("Tool","Outil"),labText("Parameters","Paramètres")]}));
  const repaired=arms.filter(([,row])=>row.corrected_trials>0);
  if (repaired.length) sections.push(labChart(labText("Coverage after correction","Couverture après correction"),
    `${stamp} · ${labText("Descriptive rate among retried trials. Compare D and E separately for matched effects.",
      "Taux descriptif parmi les essais corrigés. Comparer D et E séparément pour l’effet apparié.")} · ${repaired.map(([name,r])=>`${name}: n=${r.corrected_trials}`).join(" · ")}`,
    repaired.map(([name,r])=>({name,points:[r.solved_after_correction/r.corrected_trials]})),
    {categories:[labText("Solved after repair","Résolus après correction")]}));
  const series=arms.map(([name,row])=>({name,points:row.cumulative_correctness ?? []}));
  if (series.some((s)=>s.points.length)) sections.push(labChart(
    labText("Cumulative reviewed correctness","Exactitude revue cumulée"),
    `${stamp} · ${reviewed} · ${series.map(({name,points})=>`${name}: n=${points.length}`).join(" · ")}`,series));
  const reviewedCounts=arms.map(([name,row])=>[name,row.well_posed_trials,row.scored_correct_answers??"—",
    row.scored_incorrect_answers??"—",
    row.trial_statuses ? (row.trial_statuses.unsupported??0)+(row.trial_statuses.needs_clarification??0) : "—",
    row.backend_failures,row.corrected_trials??"—",row.solved_after_correction??"—"]);
  sections.push(mathTable(["Mode","N",labText("Correct","Correctes"),labText("Incorrect","Incorrectes"),
    labText("Abstained","Abstentions"),labText("Backend failures","Échecs fournisseur"),
    labText("Corrected trials","Essais corrigés"),labText("Solved after correction","Résolus après correction")],reviewedCounts));
  const byChapter=arms.flatMap(([mode,row])=>Object.entries(row.by_chapter ?? {}).map(([chapter,metrics])=>
    [mode,chapter,metrics.well_posed_trials,labPercent(metrics.overall_correctness),labPercent(metrics.coverage)]));
  if (byChapter.length) sections.push(mathTable(["Mode",labText("Chapter","Chapitre"),"N",
    labText("Reviewed correctness","Exactitude revue"),labText("Coverage","Couverture")],byChapter));
  const chapters=[...new Set(arms.flatMap(([,row])=>Object.keys(row.by_chapter??{})))];
  if (chapters.length) sections.push(labChart(labText("Reviewed correctness by chapter","Exactitude revue par chapitre"),
    `${stamp} · ${reviewed} · ${labText("Chapter and arm denominators are in the table.","Les effectifs par chapitre et mode figurent dans le tableau.")}`,
    arms.map(([name,row])=>({name,points:chapters.map((c)=>row.by_chapter?.[c]?.overall_correctness)})),
    {categories:chapters}));
  const contrasts=(report.paired ?? []).filter(({reference,treatment})=>
    ["A/B","A/C","B/D","C/D","D/E","D/D-balanced"].includes(`${reference}/${treatment}`));
  if (contrasts.length) {
    sections.push(node("h3","",labText("Paired differences by family","Écarts appariés par famille")),
      node("p","",labText("Differences describe matched runs. Prompt and budget differences limit causal interpretation.",
        "Les écarts décrivent les exécutions appariées. Les différences d’invite et de budget limitent l’interprétation causale.")),
      mathTable([labText("Treatment − control","Traitement − témoin"),labText("Pairs","Paires"),
        labText("Families","Familles"),labText("Excluded pairs","Paires exclues"),
        labText("Difference","Écart"),labText("Descriptive 95% interval","Intervalle descriptif à 95%")],
      contrasts.map((r)=>[`${r.treatment} − ${r.reference}`,r.paired_trials,r.families,r.excluded_pairs,
        labPercent(r.family_macro_delta),r.descriptive_interval95?.map(labPercent).join(" – ") ?? "—"])));
  }
  const boundedDeltas=contrasts.filter((r)=>Number.isFinite(r.family_macro_delta));
  if (boundedDeltas.length) sections.push(labChart(labText("Family-weighted paired differences","Écarts appariés pondérés par famille"),
    `${stamp} · ${reviewed} · ${labText("Positive values favor treatment; see paired counts and exclusions above.",
    "Les valeurs positives favorisent le traitement. Effectifs et exclusions dans le tableau.")}`,
    boundedDeltas.map((r,i)=>({name:`${r.treatment}−${r.reference}`,points:[r.family_macro_delta],
      positions:[(i+0.5)/boundedDeltas.length]})),
    {min:-1,max:1,xStart:"",xEnd:""}));
  const scored=arms.filter(([,row])=>row.coverage!=null&&row.selective_accuracy!=null);
  if (scored.length) sections.push(labChart(labText("Selective accuracy by coverage","Exactitude sélective selon la couverture"),
    `${stamp} · ${reviewed} · ${labText("Horizontal axis is coverage. Each point is an arm.","L’axe horizontal est la couverture. Chaque point représente un mode.")}`,
    scored.map(([name,r])=>({name,points:[r.selective_accuracy],positions:[r.coverage]})),
    {xStart:"0%",xEnd:"100%"}));
  parent.replaceChildren(...sections);
}

let reliabilityLanguage;
function mountReliabilityLaboratory() {
  if (!session || reliabilityLanguage === state.prefs.language) return;
  reliabilityLanguage=state.prefs.language;
  const demo=session.illustration, inputs={};
  const fields=node("div","lab-form");
  for (const [key,en,fr,value,min] of [
    ["successes","Example successes","Succès illustratifs",demo.successes,0],
    ["failures","Example failures","Échecs illustratifs",demo.failures,0],
    ["alpha","Prior α","A priori α",demo.prior[0],1],
    ["beta","Prior β","A priori β",demo.prior[1],1],
    ["correct","Correct answer loss","Perte si réponse correcte",demo.losses[0],null],
    ["incorrect","Wrong answer loss","Perte si réponse incorrecte",demo.losses[1],null],
    ["abstain","Abstention loss","Perte d’abstention",demo.losses[2],null],
  ]) {
    inputs[key]=min===null ? control("input",{type:"text",value,maxLength:32}) :
      control("input",{type:"number",value,min,max:100,step:1});
    fields.append(labField(en,fr,inputs[key]));
  }
  const status=node("p","error-text");
  status.setAttribute("role","alert");
  const result=node("div");
  const example=labText("Illustrative scenario. The entered counts are not measured data.",
    "Exemple illustratif. Les effectifs saisis ne proviennent pas d’une mesure.");
  const show=(data)=>{
    const x=data.beta_points.map(([p])=>p);
    const density=data.beta_points.map(([,prior,posterior])=>[prior,posterior]);
    const options={max:Math.max(1,...density.flat()),fraction:false,xStart:"p=0",xEnd:"p=1"};
    const losses=data.loss_endpoints;
    result.replaceChildren(definitions([
      ["counts",`${data.successes} / ${data.failures}`],["prior",beta(...data.prior)],
      ["posterior",beta(...data.posterior)],["mean",data.mean],["parameterVariance",data.posterior_variance],
      ["expected",`${data.answer_loss} / ${data.abstain_loss}`],["recommendation",t(data.recommendation)],
    ]),node("p","",`L(answer) = (${data.mean}) × ${data.losses[0]} + (1 − ${data.mean}) × ${data.losses[1]} = ${data.answer_loss}`),
    labChart(labText("Prior and posterior densities","Densités a priori et a posteriori"),
      `${example} · n=${data.successes+data.failures} · p ∈ (0,1)`,[
      {name:labText("Prior","A priori"),points:density.map(([p])=>p),positions:x},
      {name:labText("Posterior","A posteriori"),points:density.map(([,p])=>p),positions:x},
    ],options),
    labChart(labText("Expected loss by success probability","Perte attendue selon la probabilité de succès"),
      example,[
      {name:t("answer"),points:losses[0]},{name:t("abstain"),points:losses[1]},
    ],{max:Math.max(1,...losses.flat()),fraction:false,xStart:"p=0",xEnd:"p=1"}));
  };
  const update=labButton("Update illustration","Recalculer l’exemple",async ()=>{
    const data=Object.fromEntries(Object.entries(inputs).map(([key,input])=>[key,input.type==="number"?Number(input.value):input.value]));
    status.textContent="";
    try {show(await labRequest("/api/illustration",data));}
    catch (error) {status.textContent=error.message;}
  });
  el("illustration").replaceChildren();
  el("illustration-controls").replaceChildren(fields,update,status,result);
  show(demo);
  const calibration=session.calibration;
  const target=el("calibration-analysis");
  if (calibration) {
    const title=labText("Development calibration","Calibration sur le développement");
    target.replaceChildren(node("h2","",title),
      node("p","",`n=${calibration.scored}/${calibration.reviews} · Brier: ${calibration.brier} · ${labText("base rate","taux de base")}: ${calibration.base_rate_brier}`),
      node("p","",`${labText("Replayed loss / always answer","Perte rejouée / toujours répondre")}: ${calibration.replay_mean_loss} / ${calibration.always_answer_mean_loss}`),
      labChart(title,labText("Historical reviewed family-grouped forecasts. Horizontal axis is mean forecast; vertical axis is observed correctness.",
        "Prévisions historiques revues par familles. L’axe horizontal représente la prévision moyenne, l’axe vertical la fréquence observée."),[
        {name:labText("Observed","Observé"),points:calibration.points.map(([,y])=>y),positions:calibration.points.map(([x])=>x)},
        {name:labText("Ideal","Idéal"),points:[0,1]},
      ],{xStart:"0%",xEnd:"100%"}),
      mathTable([labText("Mean forecast","Prévision moyenne"),labText("Observed rate","Fréquence observée"),"N"],
        calibration.points.map(([x,y,n])=>[labPercent(x),labPercent(y),n])));
  }
}
