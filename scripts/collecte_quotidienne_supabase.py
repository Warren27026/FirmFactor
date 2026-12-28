"""Collecte incrémentale Trustpilot vers Supabase, répartissable en plusieurs jobs.

La borne de reprise est `entreprises.derniere_collecte` (avec un jour de
recouvrement). Elle n'avance que lorsque toutes les recherches d'une entreprise
ont atteint cette borne. Chaque page est enregistrée immédiatement.
"""

from __future__ import annotations

import argparse
import logging
import os
import re
import time
from collections import defaultdict
from contextlib import nullcontext
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import psycopg
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from selenium.common.exceptions import TimeoutException

from scripts.download_html import create_driver
from scripts.scrape_trustpilot_massif import (
    ROOT, LoginRequired, fetch_html, parse_six_month_page, read_targets, six_month_searches,
    six_month_start, six_month_url,
)

LOG = logging.getLogger("collecte_quotidienne")
FIELDS = (
    "id_externe", "note", "titre", "texte", "date_publication",
    "date_experience", "verifie", "reponse_texte", "reponse_date",
    "auteur_nb_avis",
)


def company_domain(search_domain: str) -> str:
    return re.sub(r"__s[1-5]$", "", search_domain)


def partition(searches: list, shard: int, shards: int) -> list:
    """Distribue les entreprises avec une pondération par recherches prévues."""
    if shards < 1 or not 0 <= shard < shards:
        raise ValueError("Partition invalide")
    groups = defaultdict(list)
    for target, star in searches:
        groups[company_domain(target["domaine"])].append((target, star))
    buckets = [[] for _ in range(shards)]
    loads = [0] * shards
    for domain, group in sorted(groups.items(), key=lambda item: (-len(item[1]), item[0])):
        index = min(range(shards), key=lambda number: (loads[number], number))
        buckets[index].append((domain, group))
        loads[index] += len(group)
    return buckets[shard]


def select_assignments(searches: list, shard: int | None, shards: int,
                       domains: list[str] | None) -> list:
    """Un rattrapage doit inclure toutes les notes de chaque domaine demandé."""
    if domains is None:
        return partition(searches, shard, shards)
    groups = dict(partition(searches, 0, 1))
    missing = set(domains) - groups.keys()
    if missing:
        raise ValueError(f"Domaines inconnus : {', '.join(sorted(missing))}")
    return [(domain, groups[domain]) for domain in dict.fromkeys(domains)]


def cutoff_for(last_collection: datetime | None, today: date) -> date:
    earliest = six_month_start(today)
    if last_collection is None:
        return earliest
    return max(earliest, last_collection.date() - timedelta(days=1))


def reviews_since(reviews: list[dict], cutoff: date, today: date) -> tuple[list[dict], bool]:
    selected = []
    reached_cutoff = False
    for review in reviews:
        published = review["date_publication"]
        if published is None:
            raise ValueError("Avis sans date de publication")
        day = published.date()
        if day < cutoff:
            reached_cutoff = True
        elif day <= today:
            selected.append(review)
    return selected, reached_cutoff


def store_page(conn, company_id: int, reviews: list[dict]) -> int:
    """Insère une page avec contrôle anti-doublon dans une transaction courte."""
    if not reviews:
        return 0
    rows = [
        (company_id, *(item[field] for field in FIELDS), company_id, item["id_externe"])
        for item in reviews
    ]
    with conn.transaction():
        with conn.cursor() as cur:
            cur.executemany(
                """INSERT INTO public.avis
                   (entreprise_id, id_externe, note, titre, texte, date_publication,
                    date_experience, verifie, reponse_texte, reponse_date, auteur_nb_avis)
                   SELECT %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                   WHERE NOT EXISTS (
                       SELECT 1 FROM public.avis
                       WHERE entreprise_id = %s AND id_externe = %s
                   )
                   ON CONFLICT DO NOTHING""",
                rows,
            )
            return cur.rowcount


def fetch_page(url: str, base: str, page: int, chrome_binary: Path | None, driver) -> str:
    """Rejoue uniquement la lecture d'une page en cas de délai Selenium dépassé."""
    for attempt in range(1, 4):
        try:
            return fetch_html(url, base, page, chrome_binary, require_reviews=False, driver=driver)
        except TimeoutException:
            if attempt == 3:
                raise
            LOG.warning("Délai dépassé pour %s, nouvelle tentative (%s/3)", url, attempt + 1)
            time.sleep(5 * attempt)


def collect_company(conn, domain: str, searches: list, today: date,
                    max_pages: int, chrome_binary: Path | None, *, driver=None) -> tuple[int, int]:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, derniere_collecte FROM public.entreprises WHERE domaine = %s",
            (domain,),
        )
        company = cur.fetchone()
    if company is None:
        raise ValueError(f"Entreprise absente de Supabase : {domain}")
    company_id, last_collection = company
    cutoff = cutoff_for(last_collection, today)
    inserted = pages = 0
    incomplete = []
    for target, star in searches:
        base = six_month_url(target["url_trustpilot"], star=star)
        for page in range(1, max_pages + 1):
            if datetime.now(timezone.utc).date() != today:
                raise RuntimeError("Jour UTC changé pendant la recherche ; relancer")
            url = six_month_url(target["url_trustpilot"], page, star)
            try:
                html = fetch_page(url, base, page, chrome_binary, driver)
            except LoginRequired as exc:
                incomplete.append(f"note {star or 'toutes'} : {exc}")
                break
            reviews, total_pages, total_count, per_page = parse_six_month_page(
                BeautifulSoup(html, "html.parser"), url, page,
            )
            selected, reached_cutoff = reviews_since(reviews, cutoff, today)
            added = store_page(conn, company_id, selected)
            inserted += added
            pages += 1
            LOG.info("%s note %s page %s : %s nouveaux avis", domain, star or "toutes", page, added)
            if reached_cutoff:
                break
            if page >= total_pages:
                if total_count > total_pages * per_page:
                    incomplete.append(
                        f"note {star or 'toutes'} : plafond de {total_pages} pages avant le {cutoff}"
                    )
                break
            if page == max_pages:
                raise RuntimeError(f"Limite de {max_pages} pages atteinte pour {domain}, note {star}")
            # fetch_html temporise déjà chaque navigation. Laisser aussi Chrome se fermer
            # entre deux lancements quand le profil local n'est pas réutilisé.
            if driver is None:
                time.sleep(3)
    # Une note bloquée ne doit ni priver les autres de collecte, ni valider la période.
    if incomplete:
        raise RuntimeError(f"{domain} : {inserted} avis ajoutés, recherches incomplètes : "
                           + " / ".join(incomplete))
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE public.entreprises SET derniere_collecte = now() WHERE id = %s",
                (company_id,),
            )
    return inserted, pages


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=ROOT / "scraping/cibles_6mois.csv")
    parser.add_argument("--shards", type=int, default=2)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--shard", type=int)
    selection.add_argument("--domaine", action="append", help="Domaine à reprendre, option répétable")
    parser.add_argument("--max-pages", type=int, default=100)
    parser.add_argument("--chrome-binary", type=Path)
    parser.add_argument("--profile-dir", type=Path, help="Profil Chrome local connecté à Trustpilot")
    args = parser.parse_args()
    if args.max_pages < 1:
        parser.error("--max-pages doit être positif")
    searches = six_month_searches(read_targets(args.csv), True, (1, 2, 3, 4, 5))
    try:
        assignments = select_assignments(searches, args.shard, args.shards, args.domaine)
    except ValueError as exc:
        parser.error(str(exc))
    load_dotenv(ROOT / ".env")
    database_url = os.getenv("DATABASE_URL")
    if not database_url or "XXXXXXXX" in database_url:
        parser.error("DATABASE_URL absent ou non renseigné")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    today = datetime.now(timezone.utc).date()
    failures = inserted = pages = 0
    with psycopg.connect(database_url, connect_timeout=20, autocommit=True) as conn:
        for domain, group in assignments:
            try:
                # Un profil local ne peut être ouvert que par un seul Chrome à la fois.
                browser = (create_driver(args.chrome_binary, args.profile_dir)
                           if args.profile_dir else nullcontext())
                with browser as driver:
                    count, page_count = collect_company(
                        conn, domain, group, today, args.max_pages, args.chrome_binary, driver=driver,
                    )
                inserted += count
                pages += page_count
            except Exception:
                conn.rollback()
                failures += 1
                LOG.exception("Collecte incomplète pour %s", domain)
    label = "Reprise ciblée" if args.domaine else f"Partition {args.shard + 1}/{args.shards}"
    LOG.info("%s : %s entreprises, %s pages et %s nouveaux avis hors échecs, %s échecs",
             label, len(assignments), pages, inserted, failures)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
