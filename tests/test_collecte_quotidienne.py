from datetime import date, datetime, timezone

import pytest

from scripts.collecte_quotidienne_supabase import cutoff_for, partition, reviews_since


def test_partition_keeps_each_company_in_one_job():
    searches = [
        ({"domaine": "a.example__s1"}, 1),
        ({"domaine": "a.example__s2"}, 2),
        ({"domaine": "b.example"}, None),
        ({"domaine": "c.example"}, None),
    ]
    first = partition(searches, 0, 2)
    second = partition(searches, 1, 2)
    assert {domain for domain, _ in first}.isdisjoint(
        {domain for domain, _ in second}
    )
    assert sum(len(group) for _, group in first + second) == len(searches)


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
