"""Reprise Trustpilot vers l'API Supabase, sans accès au port PostgreSQL."""
import json
import logging
import os
import time
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup
from dotenv import load_dotenv

from scripts.collecte_quotidienne_supabase import (
    FIELDS, ROOT, partition, read_targets, reviews_since, six_month_searches,
    six_month_start, six_month_url, fetch_html, parse_six_month_page,
)

load_dotenv(ROOT / '.env')
BASE = os.environ['SUPABASE_URL'].rstrip('/') + '/rest/v1/'
KEY = os.environ['SUPABASE_SECRET_KEY']
LOG = logging.getLogger('collecte_api')


def api(table, params=None, method='GET', data=None, prefer=None):
    url = BASE + table + ('?' + urlencode(params) if params else '')
    headers = {'apikey': KEY, 'Accept': 'application/json'}
    body = None
    if data is not None:
        body = json.dumps(data, default=str).encode('utf-8')
        headers['Content-Type'] = 'application/json'
    if prefer:
        headers['Prefer'] = prefer
    req = Request(url, data=body, headers=headers, method=method)
    with urlopen(req, timeout=45) as response:
        raw = response.read()
        return json.loads(raw) if raw else []


def main():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    today = datetime.now(timezone.utc).date()
    searches = six_month_searches(read_targets(ROOT / 'scraping/cibles_6mois.csv'), True, (1, 2, 3, 4, 5))
    assignments = partition(searches, 0, 1)
    companies = {x['domaine']: x for x in api('entreprises', {'select': 'id,domaine,derniere_collecte', 'limit': 1000})}
    total = failures = 0
    for domain, group in assignments:
        added = pages = 0
        try:
            company = companies[domain]
            latest = api('avis', {'select': 'date_publication', 'entreprise_id': f"eq.{company['id']}", 'date_publication': 'not.is.null', 'order': 'date_publication.desc', 'limit': 1})
            dates = [datetime.fromisoformat(x.replace('Z', '+00:00')).date() for x in (company['derniere_collecte'], latest[0]['date_publication'] if latest else None) if x]
            cutoff = max(six_month_start(today), min(dates) - timedelta(days=1)) if dates else six_month_start(today)
            # Keep the original 9 November snapshot boundary across interruptions:
            # a partly imported page must never move the restart date forward.
            cutoff = max(six_month_start(today), min(cutoff, date(2026, 11, 8)))
            LOG.info('%s : reprise depuis %s', domain, cutoff)
            for target, star in group:
                base = six_month_url(target['url_trustpilot'], star=star)
                for page in range(1, 101):
                    if datetime.now(timezone.utc).date() != today:
                        raise RuntimeError('Jour UTC change ; relancer')
                    url = six_month_url(target['url_trustpilot'], page, star)
                    html = fetch_html(url, base, page, None, None, require_reviews=False)
                    reviews, total_pages, total_count, per_page = parse_six_month_page(BeautifulSoup(html, 'html.parser'), url, page)
                    selected, reached = reviews_since(reviews, cutoff, today)
                    if selected:
                        rows = [{'entreprise_id': company['id'], **{field: item[field] for field in FIELDS}} for item in selected]
                        inserted = api('avis', {'on_conflict': 'entreprise_id,id_externe'}, 'POST', rows, 'resolution=ignore-duplicates,return=representation')
                        added += len(inserted)
                        total += len(inserted)
                    pages += 1
                    LOG.info('%s note %s page %s : %s ajouts cumules', domain, star or 'toutes', page, added)
                    if reached:
                        break
                    if page >= total_pages:
                        if total_count > total_pages * per_page:
                            raise RuntimeError('Pagination limitee avant la borne de reprise')
                        break
                    if page == 100:
                        raise RuntimeError('Limite de 100 pages atteinte')
                    time.sleep(3)
            api('entreprises', {'id': f"eq.{company['id']}"}, 'PATCH', {'derniere_collecte': datetime.now(timezone.utc).isoformat()}, 'return=minimal')
            LOG.info('%s termine : %s pages, %s nouveaux avis', domain, pages, added)
        except Exception:
            failures += 1
            LOG.exception('%s incomplet ; date de collecte inchangee', domain)
    LOG.info('Termine : %s entreprises, %s nouveaux avis, %s echecs', len(assignments), total, failures)
    return 1 if failures else 0


if __name__ == '__main__':
    raise SystemExit(main())
