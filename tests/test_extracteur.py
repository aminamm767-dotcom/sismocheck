"""Tests extracteur — géométrie pure (sans Robot) + mock Robot.
La partie COM réelle (Windows + Robot + licence) n'est PAS testée ici.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sismocheck.extracteur_robot import analyser_noeuds, _lire_resultats, _trouver_cas_sismique


def test_analyser_noeuds_etude():
    # Coordonnées lues dans etude.rtd (NDCOR) : plan 6x6 m, Z = 0 et 5 m.
    coords = [(0.0, 0.0, 0.0), (6.0, 0.0, 0.0), (0.0, 6.0, 5.0), (6.0, 6.0, 5.0),
              (3.0, 3.0, 5.0)]
    geo = analyser_noeuds(coords)
    assert geo["longueur_m"] == 6.0 and geo["largeur_m"] == 6.0
    assert geo["hauteur_totale_m"] == 5.0
    assert geo["nb_niveaux"] == 1
    assert geo["niveaux"][0]["hauteur_m"] == 5.0
    assert geo["surface_totale_m2"] == 36.0


def test_analyser_noeuds_r3():
    coords = [(x, y, z) for z in (0.0, 3.0, 6.0, 9.0, 12.0)
              for x in (0.0, 20.0) for y in (0.0, 12.0)]
    geo = analyser_noeuds(coords)
    assert geo["longueur_m"] == 20.0 and geo["largeur_m"] == 12.0
    assert geo["hauteur_totale_m"] == 12.0 and geo["nb_niveaux"] == 4
    assert [n["hauteur_m"] for n in geo["niveaux"]] == [3.0, 3.0, 3.0, 3.0]


def test_analyser_noeuds_vide():
    geo = analyser_noeuds([])
    assert geo["longueur_m"] is None and geo["niveaux"] == []


def test_trouver_cas_sismique():
    assert _trouver_cas_sismique(["PERM1", "Sismique X", "ELU"]) == "Sismique X"
    assert _trouver_cas_sismique(["PERM1", "ELU"]) is None


class _Noeud:
    def __init__(self, num, x=0.0, y=0.0, z=0.0):
        self.Number, self.X, self.Y, self.Z = num, x, y, z


class _Col:
    def __init__(self, items): self._items = items
    @property
    def Count(self): return len(self._items)
    def Get(self, i): return self._items[i - 1]


class _Reactions:
    def __init__(self, fx, fy): self.FX, self.FY = fx, fy


class _Dep:
    def __init__(self, ux, uy): self.UX, self.UY = ux, uy


class _NodesResults:
    def __init__(self, reactions, deps):
        self._r, self._d = reactions, deps
    class _Srv:
        def __init__(self, d): self._d = d
        def Value(self, num, cas): return self._d[num]
    @property
    def Reactions(self): return self._Srv(self._r)
    @property
    def Displacements(self): return self._Srv(self._d)


class _StructureMock:
    def __init__(self):
        self.Nodes = type("N", (), {"GetAll": lambda self: _Col([_Noeud(1), _Noeud(2)])})()
        self.Results = type("R", (), {"Nodes": _NodesResults(
            {1: _Reactions(100.0, 50.0), 2: _Reactions(200.0, 80.0)},
            {1: _Dep(0.01, 0.005), 2: _Dep(0.02, 0.01)})})()


def test_lire_resultats_mock():
    avert = []
    out = _lire_resultats(_StructureMock(), ["PERM1", "Sismique X"], avert)
    # Somme FX = 300, FY = 130 -> effort tranchant = max = 300 kN
    assert out["effort_tranchant_base_robot_kN"] == 300.0
    assert out["deplacement_global_max_m"] == 0.02
    assert out["resultats_lus"] is True
    # Période modale : non lue automatiquement, avertissement explicite
    assert any("période modale" in a for a in avert)


def test_lire_resultats_sans_cas_sismique():
    avert = []
    out = _lire_resultats(_StructureMock(), ["PERM1"], avert)
    assert out["effort_tranchant_base_robot_kN"] is None
    assert out["resultats_lus"] is False
