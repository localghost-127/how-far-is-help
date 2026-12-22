import numpy as np
import pytest

from access import results


def test_median_and_share_from_a_histogram():
    h = np.zeros((1, 1442))
    h[0, 0], h[0, 10], h[0, 1441] = 1, 2, 1  # one person at 0 minutes, two in (9, 10], one who can't get there
    assert results.within(h, 10) == 0.75
    assert results.median(h) == pytest.approx(9.5)


def test_a_wrong_number_in_the_text_is_caught(tmp_path, monkeypatch):
    monkeypatch.setattr(results, 'ROOT', tmp_path)
    monkeypatch.setattr(results, 'TEXTS', ['t.md'])
    (tmp_path / 't.md').write_text('**97.3%**<!--a--> and 1,271,000<!--b--> and 1.3 M<!--b-->', encoding='utf-8')
    assert results.check_texts({'a': 0.97322, 'b': 1271440}) == (3, [])
    assert len(results.check_texts({'a': 0.974, 'b': 1500000})[1]) == 3


def test_every_quoted_number_matches_the_data():
    results.main()
