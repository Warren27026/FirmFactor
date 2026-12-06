"""Prépare 30 avis français pour une première annotation croisée.

Depuis la racine du projet : python -m scripts.preparer_pilote_annotation
Nécessite SUPABASE_URL et SUPABASE_SECRET_KEY dans .env.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/collectes_6mois_plan/2026-11-09/avis_6mois.csv"
ANNOTATEURS = ("warren", "franck", "joel")
SECTEURS = ("commerce_en_ligne", "voyages", "livraison_colis")
NOTES = (1, 2, 3, 4, 5)


def lire_source(path: Path, seed: int) -> dict[tuple[str, int], list[dict]]:
    groupes: dict[tuple[str, int], list[dict]] = defaultdict(list)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            try:
                note = int(row["note"])
            except (TypeError, ValueError):
                continue
            key = (row["secteur"], note)
            if key in {(s, n) for s in SECTEURS for n in NOTES} and row["id_externe"]:
                groupes[key].append(row)
    rng = random.Random(seed)
    for rows in groupes.values():
        rng.shuffle(rows)
    return groupes


def lire_api(base: str, key: str, table: str, params: dict[str, str]) -> list[dict]:
    request = Request(
        f"{base}/rest/v1/{table}?{urlencode(params)}",
        headers={"apikey": key, "Accept": "application/json"},
    )
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def lots(values: list[str], taille: int = 40):
    for index in range(0, len(values), taille):
        yield values[index : index + taille]


def joindre_avis(base: str, key: str, candidats: list[dict]) -> list[dict]:
    par_externe = {row["id_externe"]: row for row in candidats}
    ids = list(par_externe)
    correspondances = {}
    for lot in lots(ids):
        result = lire_api(base, key, "avis", {
            "select": "id,id_externe",
            "id_externe": f"in.({','.join(lot)})",
            "limit": "1000",
        })
        correspondances.update({str(row["id"]): row["id_externe"] for row in result})

    traites = {}
    for lot in lots(list(correspondances)):
        result = lire_api(base, key, "avis_traites", {
            "select": "avis_id,titre_propre,texte_propre,langue,nb_mots",
            "avis_id": f"in.({','.join(lot)})",
            "a_garder": "is.true",
            "langue": "eq.fr",
            "limit": "1000",
        })
        traites.update({str(row["avis_id"]): row for row in result})

    eligibles = []
    for avis_id, externe in correspondances.items():
        traite = traites.get(avis_id)
        if traite and traite["texte_propre"] and traite["nb_mots"] >= 3:
            row = par_externe[externe].copy()
            row["avis_id"] = int(avis_id)
            row["titre_propre"] = traite["titre_propre"] or ""
            row["texte_propre"] = traite["texte_propre"]
            eligibles.append(row)
    return eligibles


def choisir_pilote(eligibles: list[dict], seed: int) -> list[dict]:
    groupes = defaultdict(list)
    for row in eligibles:
        groupes[(row["secteur"], int(row["note"]))].append(row)
    rng = random.Random(seed)
    comptes_entreprise = Counter()
    comptes_mois = Counter()
    selection = []
    strates = [(s, n) for s in SECTEURS for n in NOTES]
    rng.shuffle(strates)
    for strate in strates:
        disponibles = groupes[strate]
        if len(disponibles) < 2:
            raise ValueError(f"Pas assez d'avis éligibles pour {strate}")
        for _ in range(2):
            candidats = [r for r in disponibles if r["avis_id"] not in {x["avis_id"] for x in selection}]
            choix = min(candidats, key=lambda r: (
                comptes_entreprise[r["entreprise"]],
                comptes_mois[r["date_publication"][:7]],
                rng.random(),
            ))
            selection.append(choix)
            comptes_entreprise[choix["entreprise"]] += 1
            comptes_mois[choix["date_publication"][:7]] += 1
    return sorted(selection, key=lambda r: (r["secteur"], int(r["note"]), r["entreprise"]))


def texte_excel(value: str) -> str:
    """Empêche un texte d'avis d'être interprété comme une formule CSV."""
    if value and value[0] in "=+-@\t\r":
        return "'" + value
    return value


def ecrire_fichiers(rows: list[dict], dossier: Path) -> None:
    dossier.mkdir(parents=True, exist_ok=True)
    colonnes = (
        "avis_id", "id_externe", "entreprise", "secteur", "note",
        "date_publication", "titre", "texte", "sentiment", "aspects", "commentaire",
    )
    for annotateur in ANNOTATEURS:
        path = dossier / f"pilote_{annotateur}.csv"
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=colonnes)
            writer.writeheader()
            for row in rows:
                writer.writerow({
                    "avis_id": row["avis_id"],
                    "id_externe": row["id_externe"],
                    "entreprise": row["entreprise"],
                    "secteur": row["secteur"],
                    "note": row["note"],
                    "date_publication": row["date_publication"],
                    "titre": texte_excel(row["titre_propre"]),
                    "texte": texte_excel(row["texte_propre"]),
                    "sentiment": "",
                    "aspects": "",
                    "commentaire": "",
                })


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--sortie", type=Path, default=ROOT / "data/annotation" / f"pilote_{date.today().isoformat()}")
    parser.add_argument("--seed", type=int, default=20261118)
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    base = os.getenv("SUPABASE_URL", "").rstrip("/")
    key = os.getenv("SUPABASE_SECRET_KEY", "")
    if "lagjlowoupzjkvtkulqp" not in (urlsplit(base).hostname or "") or not key:
        parser.error("SUPABASE_URL ou SUPABASE_SECRET_KEY du projet FirmFactor manquant")

    groupes = lire_source(args.source, args.seed)
    candidats = [row for strate in [(s, n) for s in SECTEURS for n in NOTES]
                 for row in groupes[strate][:20]]
    if len(candidats) < 30:
        parser.error("Le CSV source ne fournit pas assez de candidats")
    eligibles = joindre_avis(base, key, candidats)
    selection = choisir_pilote(eligibles, args.seed)
    ecrire_fichiers(selection, args.sortie)
    print(f"{len(selection)} avis, {len({r['entreprise'] for r in selection})} entreprises, "
          f"{len({r['date_publication'][:7] for r in selection})} mois")
    print(f"Fichiers dans : {args.sortie}")


if __name__ == "__main__":
    main()
