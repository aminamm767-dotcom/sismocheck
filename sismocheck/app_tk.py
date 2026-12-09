"""Interface locale SismoCheck — Phase 8. Tkinter, Windows/Linux.
Parcours : 1) Choisir un fichier .rtd (Windows : extraction Robot) OU
un fichier modèle .json (test sans Robot) -> 2) Compléter zone/classe/site
-> 3) Lancer le diagnostic -> 4) Voir les critères -> 5) Exporter le rapport.
Aucun envoi Internet. L'original .rtd n'est jamais ouvert directement :
voir extracteur_robot.py (copie + hash SHA-256).
"""
import json, sys, tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sismocheck.diagnostic import diagnostiquer
from sismocheck.cout import estimer
from sismocheck.rapport import generer_rapport

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SismoCheck — Pré-diagnostic sismique (RPS 2000/2011)")
        self.geometry("900x600")
        self.modele = {}
        ttk.Label(self, text="1. Fichier").pack(anchor="w", padx=10, pady=(10, 0))
        f = ttk.Frame(self); f.pack(fill="x", padx=10)
        self.chemin = tk.StringVar()
        ttk.Entry(f, textvariable=self.chemin, width=70).pack(side="left", fill="x", expand=True)
        ttk.Button(f, text="Choisir .json (modèle)", command=self.choisir_json).pack(side="left", padx=5)
        ttk.Button(f, text="Choisir .rtd (Windows)", command=self.choisir_rtd).pack(side="left")
        ttk.Label(self, text="2. Paramètres à saisir si absents du modèle (zones Za/Zv, classe, site) — aucune valeur par défaut").pack(anchor="w", padx=10, pady=(10, 0))
        g = ttk.Frame(self); g.pack(fill="x", padx=10)
        self.za = tk.StringVar(value=""); self.zv = tk.StringVar(value=""); self.classe = tk.StringVar(value=""); self.site = tk.StringVar(value="")
        for lab, var, vals in [("Za (0-4)", self.za, ["0","1","2","3","4"]),
                                ("Zv (0-4)", self.zv, ["0","1","2","3","4"]),
                                ("Classe", self.classe, ["I","II","III"]),
                                ("Site", self.site, ["S1","S2","S3","S4","S5"])]:
            ttk.Label(g, text=lab).pack(side="left", padx=5)
            ttk.Combobox(g, textvariable=var, values=vals, width=6, state="readonly").pack(side="left")
        ttk.Button(self, text="3. Lancer le diagnostic", command=self.lancer).pack(pady=10)
        self.resultat = tk.Text(self, height=22, wrap="word"); self.resultat.pack(fill="both", expand=True, padx=10, pady=5)
        ttk.Button(self, text="4. Exporter le diagnostic (JSON)", command=self.exporter).pack(pady=5)
        ttk.Button(self, text="5. Exporter le rapport (PDF + .tex)", command=self.exporter_pdf).pack(pady=5)

    def choisir_json(self):
        p = filedialog.askopenfilename(filetypes=[("Modèle JSON", "*.json")])
        if p:
            try:
                self.modele = json.loads(Path(p).read_text(encoding="utf-8"))
            except (OSError, ValueError) as e:
                messagebox.showerror("Modèle JSON", f"Fichier illisible : {e}")
                return
            self.chemin.set(p)

    def choisir_rtd(self):
        messagebox.showinfo("Robot (Windows)",
            "Sur Windows : l'extraction Robot ouvre une COPIE du .rtd, en invisible, sans sauvegarde.\n"
            "Utilisez : python -m sismocheck.extracteur_robot fichier.rtd -o modele.json\n"
            "puis chargez le .json ici. L'extraction directe depuis cette fenêtre n'est pas activée en V1.")
        p = filedialog.askopenfilename(filetypes=[("Robot", "*.rtd")])
        if p:
            self.chemin.set(p)
            self.modele = {}  # un .rtd n'est pas un modèle : extraire d'abord en .json

    def lancer(self):
        if not self.modele:
            messagebox.showwarning("Diagnostic", "Chargez d'abord un modèle .json (un .rtd doit être extrait avant).")
            return
        m = dict(self.modele)
        # Une valeur déjà présente dans le modèle prime ; les clés à None
        # (extracteur) sont complétées par la saisie. Aucune valeur par défaut.
        for cle, val in (("zone_acceleration", self.za.get()),
                         ("zone_vitesse", self.zv.get()),
                         ("classe_batiment", self.classe.get()),
                         ("site", self.site.get())):
            if m.get(cle) is None and val != "":
                m[cle] = int(val) if cle in ("zone_acceleration", "zone_vitesse") else val
        d = diagnostiquer(m); c = estimer(m, d)
        self._diag, self._cout, self._modele = d, c, m
        out = [f"Niveau : {d.niveau} — score de risque {d.score_risque}/100 (indicatif)",
               f"Critères : {d.resume()}",
               f"Coût indicatif : {c['total_bas_DH']:,} – {c['total_haut_DH']:,} DH — {c['note']}", ""]
        for crit in d.criteres:
            out.append(f"[{crit.statut}] {crit.code} {crit.nom} — {crit.detail} ({crit.confiance})")
        out += ["", "Recommandations :"] + [f"- {r}" for r in d.recommandations]
        self.resultat.delete("1.0", "end"); self.resultat.insert("1.0", "\n".join(out))

    def exporter_pdf(self):
        if not hasattr(self, "_diag"): messagebox.showwarning("Diagnostic", "Lancez d'abord le diagnostic."); return
        p = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
        if p:
            try:
                res = generer_rapport(self._modele, p)
            except Exception as e:
                messagebox.showerror("Rapport PDF", f"Échec de la génération : {e}")
                return
            messagebox.showinfo("Rapport", f"PDF : {res['pdf']}\nTeX rempli : {res['tex']}")

    def exporter(self):
        if not hasattr(self, "_diag"): messagebox.showwarning("Diagnostic", "Lancez d'abord le diagnostic."); return
        p = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if p:
            data = {"modele": self._modele, "resume": self._diag.resume(), "score": self._diag.score_risque,
                    "niveau": self._diag.niveau,
                    "criteres": [vars(c) for c in self._diag.criteres],
                    "cout": self._cout, "recommandations": self._diag.recommandations}
            Path(p).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            messagebox.showinfo("Export", f"Diagnostic exporté : {p}")

if __name__ == "__main__":
    App().mainloop()
