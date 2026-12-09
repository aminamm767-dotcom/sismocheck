/* ==========================================================================
   SismoCheck v0.3 — app.js (application Flask)
   JavaScript vanilla, zéro dépendance externe. Toutes les données viennent
   de l'API Flask (/api/etat, /api/import, /api/exemples, /api/parametres,
   /api/diagnostiquer, /api/jobs/<id>) ; la page Résultats est rendue côté
   serveur (Jinja) — ce script ne gère que les interactions.
   ========================================================================== */
"use strict";

/* ---------- Helpers ---------- */
const $ = (s, r) => (r || document).querySelector(s);
const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
const fmtDH = (n) => n.toLocaleString("fr-FR") + " DH";
const fmtNb = (n, dec = 1) => (n === null || n === undefined)
  ? "—" : n.toLocaleString("fr-FR", { minimumFractionDigits: dec, maximumFractionDigits: dec });
function toast(msg) {
  const t = $("#toast"); if (!t) return;
  t.textContent = msg; t.classList.add("show");
  clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("show"), 4000);
}
async function api(url, options) {
  const res = await fetch(url, options);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = data.erreur || {};
    throw new Error(err.message || ("Erreur HTTP " + res.status));
  }
  return data;
}
function postJSON(url, corps) {
  return api(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(corps || {}),
  });
}

/* ---------- Accueil : exemples ---------- */
function initAccueil() {
  $$(".exemple-cta").forEach(b => b.addEventListener("click", async () => {
    try {
      await postJSON("/api/exemples/" + b.dataset.exemple);
      location.href = "/parametres";
    } catch (e) { toast(e.message); }
  }));
  $$("[data-voir-resultat]").forEach(b => b.addEventListener("click", async () => {
    try {
      await postJSON("/api/exemples/" + b.dataset.exemple);
      await postJSON("/api/diagnostiquer", {});
      location.href = "/resultats";
    } catch (e) { toast(e.message); }
  }));
}

/* ---------- Import : upload + polling d'extraction ---------- */
let suiviExtraction = null; // {timer, abandonne}
function afficherErreurImport(msg) {
  const box = $("#import-erreur");
  if (!box) return;
  box.textContent = msg; box.hidden = false;
}
function masquerErreurImport() {
  const box = $("#import-erreur");
  if (box) box.hidden = true;
}
function afficherResume(resume, avertissements, titre) {
  const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
  const r = resume || {};
  set("model-summary-title", titre || ("Modèle chargé : " + (r.fichier_source || "modèle")));
  set("sum-plan", (r.longueur_m != null && r.largeur_m != null)
    ? fmtNb(r.longueur_m) + " × " + fmtNb(r.largeur_m) + " m" : "—");
  set("sum-hauteur", (r.hauteur_totale_m != null ? fmtNb(r.hauteur_totale_m) + " m" : "—")
    + " · " + (r.nb_niveaux != null ? r.nb_niveaux : "—"));
  set("sum-surface", r.surface_totale_m2 != null ? fmtNb(r.surface_totale_m2, 0) + " m²" : "—");
  set("sum-noeuds", (r.nb_noeuds != null ? r.nb_noeuds : "—") + " / " + (r.nb_barres != null ? r.nb_barres : "—"));
  const cas = (r.cas_de_charges || []).join(", ");
  set("sum-cas", "Cas de charges : " + (cas || "—")
    + (r.cas_sismique ? " · Cas sismique : " + r.cas_sismique : "")
    + " · Fichier source : " + (r.fichier_source || "—"));
  const av = $("#sum-avertissements");
  const liste = avertissements || r.extraction_avertissements || [];
  if (av) {
    if (liste.length) {
      av.innerHTML = "<strong>Avertissements :</strong><br>— " + liste.join("<br>— ");
      av.hidden = false;
    } else { av.hidden = true; }
  }
  const summary = $("#model-summary");
  if (summary) summary.hidden = false;
  const prog = $("#progress-box");
  if (prog) prog.hidden = true;
}
function demarrerSuiviJob(jobId, nomFichier) {
  const prog = $("#progress-box"), bar = $("#progress-bar"),
        pct = $("#progress-pct"), msg = $("#progress-message"), log = $("#extract-log");
  if (prog) prog.hidden = false;
  if (log) log.textContent = "Fichier : " + nomFichier + "\n";
  let abandonne = false;
  const arreter = () => { abandonne = true; clearInterval(suiviExtraction.timer); };
  suiviExtraction = { timer: null, arreter };
  const tick = async () => {
    if (abandonne) return;
    try {
      const job = await api("/api/jobs/" + jobId);
      if (bar) bar.style.width = (job.progression || 0) + "%";
      if (pct) pct.textContent = (job.progression || 0) + " %";
      if (msg) msg.textContent = job.message || "";
      if (log) log.textContent += "· " + (job.message || "") + "\n";
      if (job.statut === "termine") {
        clearInterval(suiviExtraction.timer);
        afficherResume(job.modele_resume, job.modele_resume && job.modele_resume.extraction_avertissements,
          "Modèle extrait avec succès");
        toast("Extraction réussie : modèle chargé.");
      } else if (job.statut === "echec") {
        clearInterval(suiviExtraction.timer);
        if (prog) prog.hidden = true;
        afficherErreurImport(job.erreur ? job.erreur.message : "Extraction échouée.");
      }
    } catch (e) {
      clearInterval(suiviExtraction.timer);
      afficherErreurImport(e.message);
    }
  };
  suiviExtraction.timer = setInterval(tick, 2000);
  tick();
}
function initImport() {
  const dz = $("#dropzone"); if (!dz) return;
  const input = $("#file-input");
  const annuler = $("#btn-annuler-extraction");
  if (annuler) annuler.addEventListener("click", () => {
    if (suiviExtraction) suiviExtraction.arreter();
    const prog = $("#progress-box");
    if (prog) prog.hidden = true;
    toast("Suivi arrêté — l'extraction continue en arrière-plan et sera abandonnée automatiquement.");
  });
  async function envoyer(fichier) {
    masquerErreurImport();
    const donnees = new FormData();
    donnees.append("fichier", fichier);
    try {
      const res = await fetch("/api/import", { method: "POST", body: donnees });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error((data.erreur && data.erreur.message) || ("Erreur HTTP " + res.status));
      if (data.type === "rtd") {
        demarrerSuiviJob(data.job_id, fichier.name);
      } else {
        afficherResume(data.modele_resume, data.avertissements);
        toast("Modèle chargé.");
      }
    } catch (e) { afficherErreurImport(e.message); }
  }
  dz.addEventListener("click", () => input.click());
  dz.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); input.click(); } });
  ["dragover", "dragenter"].forEach(ev => dz.addEventListener(ev, e => { e.preventDefault(); dz.classList.add("dragover"); }));
  ["dragleave", "drop"].forEach(ev => dz.addEventListener(ev, e => { e.preventDefault(); dz.classList.remove("dragover"); }));
  dz.addEventListener("drop", e => { const f = e.dataTransfer.files[0]; if (f) envoyer(f); });
  input.addEventListener("change", () => { if (input.files[0]) envoyer(input.files[0]); });
  $$(".exemple-load").forEach(b => b.addEventListener("click", async () => {
    masquerErreurImport();
    try {
      const data = await postJSON("/api/exemples/" + b.dataset.exemple);
      afficherResume(data.modele_resume, data.avertissements, "Modèle chargé : " + b.textContent.trim());
      toast("Exemple chargé.");
    } catch (e) { afficherErreurImport(e.message); }
  }));
}

/* ---------- Paramètres : cartes cliquables + lancement ---------- */
function initParams() {
  const btn = $("#btn-diagnostiquer");
  if (!btn) return;
  $$(".choice-card").forEach(card => card.addEventListener("click", () => {
    if (card.disabled) return;
    const group = card.dataset.group;
    $$(`.choice-card[data-group="${group}"]`).forEach(c => c.setAttribute("aria-pressed", "false"));
    card.setAttribute("aria-pressed", "true");
    updateParamSummary();
  }));
  ["t1", "systeme", "ductilite", "saillie-x", "saillie-y", "nb-poteaux", "surface-voiles"]
    .forEach(id => { const el = document.getElementById(id); if (el) el.addEventListener("input", updateParamSummary); });
  updateParamSummary();
  btn.addEventListener("click", async () => {
    const params = collecterParametres();
    const manquants = ["za", "zv", "classe", "site"].filter(g => params._manquants.includes(g));
    if (manquants.length) {
      toast("Attention : paramètres manquants — le diagnostic sera incomplet (critères « non vérifiables »).");
    }
    delete params._manquants;
    btn.disabled = true;
    btn.textContent = "Diagnostic en cours…";
    try {
      await postJSON("/api/diagnostiquer", { parametres: params });
      location.href = "/resultats";
    } catch (e) {
      toast(e.message);
      btn.disabled = false;
      btn.textContent = "Lancer le diagnostic →";
    }
  });
}
function choix(groupe) {
  const c = $(`.choice-card[data-group="${groupe}"][aria-pressed="true"]`);
  return c ? c.dataset.value : null;
}
function collecterParametres() {
  const params = { _manquants: [] };
  const za = choix("za"), zv = choix("zv"), cl = choix("classe"), site = choix("site");
  if (za !== null) params.zone_acceleration = parseInt(za, 10); else params._manquants.push("za");
  if (zv !== null) params.zone_vitesse = parseInt(zv, 10); else params._manquants.push("zv");
  if (cl !== null) params.classe_batiment = cl; else params._manquants.push("classe");
  if (site !== null) params.site = site; else params._manquants.push("site");
  const lireNombre = id => {
    const el = document.getElementById(id);
    if (!el || el.disabled || el.value === "" || el.value === null) return null;
    const v = parseFloat(String(el.value).replace(",", "."));
    return Number.isFinite(v) ? v : null;
  };
  const t1 = lireNombre("t1"); if (t1 !== null) params.periode_fondamentale_s = t1;
  const sys = $("#systeme"); if (sys && !sys.disabled && sys.value) params.systeme_contreventement = sys.value;
  const duc = $("#ductilite"); if (duc && !duc.disabled && duc.value) params.ductilite = duc.value;
  const sx = lireNombre("saillie-x"); if (sx !== null) params.saillie_x_m = sx;
  const sy = lireNombre("saillie-y"); if (sy !== null) params.saillie_y_m = sy;
  const nb = lireNombre("nb-poteaux"); if (nb !== null) params.nb_poteaux_a_chemiser = Math.round(nb);
  const sv = lireNombre("surface-voiles"); if (sv !== null) params.surface_voiles_a_ajouter_m2 = sv;
  return params;
}
function updateParamSummary() {
  const za = choix("za"), zv = choix("zv"), cl = choix("classe"), site = choix("site");
  const t1 = $("#t1") ? $("#t1").value : "";
  const el = $("#param-summary-text");
  if (el) el.innerHTML = `<strong>Paramètres choisis :</strong> Za ${za ?? "—"} · Zv ${zv ?? "—"} · Classe ${cl ?? "—"} · Site ${site ?? "—"}${t1 ? ` · T1 = ${t1} s` : ""}`;
}

/* ---------- Résultats : filtres du tableau (rendu serveur) ---------- */
function initResultats() {
  const body = $("#criteria-body");
  if (!body) return;
  $$(".chip[data-filtre]").forEach(ch => ch.addEventListener("click", () => {
    const filtre = ch.dataset.filtre;
    $$(".chip[data-filtre]").forEach(c => c.setAttribute("aria-pressed", String(c === ch)));
    let visibles = 0;
    $$("#criteria-body tr").forEach(tr => {
      const ok = filtre === "tous" || tr.dataset.statut === filtre;
      tr.style.display = ok ? "" : "none";
      if (ok) visibles += 1;
    });
    const vide = $("#criteria-empty");
    if (vide) vide.hidden = visibles > 0;
  }));
}

/* ---------- Rapport : nouveau diagnostic ---------- */
function initRapport() {
  $$("[data-nouveau]").forEach(b => b.addEventListener("click", async () => {
    try { await postJSON("/api/nouveau"); location.href = "/"; }
    catch (e) { toast(e.message); }
  }));
}

/* ---------- Modale + initialisation par page ---------- */
function initModal() {
  $$("[data-modal-open]").forEach(b => b.addEventListener("click", () => { $("#" + b.dataset.modalOpen).classList.add("open"); }));
  $$(".modal-backdrop").forEach(m => {
    m.addEventListener("click", e => { if (e.target === m) m.classList.remove("open"); });
    $$("[data-modal-close]", m).forEach(b => b.addEventListener("click", () => m.classList.remove("open")));
  });
  document.addEventListener("keydown", e => { if (e.key === "Escape") $$(".modal-backdrop.open").forEach(m => m.classList.remove("open")); });
}
document.addEventListener("DOMContentLoaded", () => {
  initModal(); initAccueil(); initImport(); initParams(); initResultats(); initRapport();
});
