from datetime import date, datetime, timezone
from unittest.mock import MagicMock

import pytest

from scripts import collecte_quotidienne_supabase as daily
from scripts.collecte_quotidienne_supabase import (
    cutoff_for, partition, reviews_since, select_assignments,
)


def test_partition_keeps_each_company_in_one_job():
    searches = [
        ({"domaine": "a.example__s1"}, 1),
        ({"domaine": "a.example__s2"}, 2),
        ({"domaine": "b.example"}, None),
        ({"domaine": "c.example"}, None),
    ]
    first = partition(searches, 0, 2)
    second = partition(searches, 1, 2)
    assert select_assignments(searches, 0, 2, None) == first
    assert select_assignments(searches, 1, 2, None) == second
    assert {domain for domain, _ in first}.isdisjoint(
        {domain for domain, _ in second}
    )
    assert sum(len(group) for _, group in first + second) == len(searches)


def test_targeted_selection_keeps_all_ratings_in_requested_domain_order():
    a_one = ({"domaine": "a.example__s1"}, 1)
    a_five = ({"domaine": "a.example__s5"}, 5)
    b = ({"domaine": "b.example"}, None)
    searches = [a_one, b, ({"domaine": "c.example"}, None), a_five]

    selected = select_assignments(searches, None, 2, ["b.example", "a.example", "b.example"])

    assert selected == [("b.example", [b]), ("a.example", [a_one, a_five])]


def test_targeted_selection_rejects_an_unknown_domain():
    searches = [({"domaine": "a.example"}, None)]
    with pytest.raises(ValueError):
        select_assignments(searches, None, 2, ["a.example", "unknown.example"])


def test_login_redirect_keeps_checkpoint_and_browser_open(monkeypatch):
    monkeypatch.setattr("scripts.scrape_trustpilot_massif.time.sleep", lambda _: None)
    browser = MagicMock()
    browser.current_url = "https://fr.trustpilot.com/users/connect?redirect=review"
    conn = MagicMock()
    cursor = conn.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = (1, None)
    target = {"url_trustpilot": "https://fr.trustpilot.com/review/a.example"}
    with pytest.raises(RuntimeError, match="Connexion Trustpilot requise"):
        daily.collect_company(
            conn, "a.example", [(target, 1)], datetime.now(timezone.utc).date(),
            100, None, driver=browser,
        )
    browser.get.assert_called_once()
    browser.quit.assert_not_called()
    conn.transaction.assert_not_called()
    assert cursor.execute.call_count == 1


@pytest.mark.parametrize("blocked", [daily.LoginRequired("connexion"), "<html></html>"])
def test_blocked_search_still_collects_other_ratings_without_advancing(monkeypatch, blocked):
    fetch = MagicMock(side_effect=[blocked, "<html></html>"])
    monkeypatch.setattr(daily, "fetch_page", fetch)
    parse = MagicMock(side_effect=[([], 1, 21, 20), ([], 1, 0, 20)])
    if isinstance(blocked, daily.LoginRequired):
        parse.side_effect = [([], 1, 0, 20)]
    monkeypatch.setattr(daily, "parse_six_month_page", parse)
    conn = MagicMock()
    cursor = conn.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = (1, None)
    target = {"url_trustpilot": "https://fr.trustpilot.com/review/a.example"}
    with pytest.raises(RuntimeError, match="recherches incomplètes : note 1"):
        daily.collect_company(
            conn, "a.example", [(target, 1), (target, 2)],
            datetime.now(timezone.utc).date(), 100, None,
        )
    assert fetch.call_count == 2
    assert "stars=2" in fetch.call_args.args[0]
    conn.transaction.assert_not_called()


def test_timeout_retries_the_same_page_with_a_limit(monkeypatch):
    fetch = MagicMock(side_effect=[daily.TimeoutException(), "page chargée"])
    monkeypatch.setattr(daily, "fetch_html", fetch)
    monkeypatch.setattr(daily.time, "sleep", lambda _: None)
    assert daily.fetch_page("url", "base", 11, None, None) == "page chargée"
    assert fetch.call_args_list[0] == fetch.call_args_list[1]

    fetch.reset_mock()
    fetch.side_effect = daily.TimeoutException()
    with pytest.raises(daily.TimeoutException):
        daily.fetch_page("url", "base", 11, None, None)
    assert fetch.call_count == 3


def test_cutoff_recovers_outage_with_overlap_and_six_month_bound():
    assert cutoff_for(datetime(2026, 11, 9, tzinfo=timezone.utc), date(2026, 11, 18)) == date(2026, 11, 8)
    assert cutoff_for(None, date(2026, 11, 18)) == date(2026, 5, 18)


def test_reviews_since_rejects_missing_publication_date():
    with pytest.raises(ValueError, match="sans date"):
        reviews_since([{"date_publication": None}], date(2026, 11, 8), date(2026, 11, 18))


def test_reviews_since_marks_older_page_and_excludes_future():
    reviews = [
        {"date_publication": datetime(2026, 11, 19, tzinfo=timezone.utc)},
        {"date_publication": datetime(2026, 11, 8, tzinfo=timezone.utc)},
        {"date_publication": datetime(2026, 11, 7, tzinfo=timezone.utc)},
    ]
    selected, reached = reviews_since(reviews, date(2026, 11, 8), date(2026, 11, 18))
    assert selected == [reviews[1]]
    assert reached
