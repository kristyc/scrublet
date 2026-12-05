"""style_only and the spelled-number detector (ADR 0009), on synthetic wording only."""

import pytest

from scrublet_pii import corpus, patterns, style


@pytest.mark.parametrize("text", corpus.STYLE_KEEP)
def test_a_line_about_form_passes(text):
    assert style.style_only(text)


@pytest.mark.parametrize("text", corpus.STYLE_REFUSE)
def test_a_line_with_a_fact_is_refused(text):
    assert not style.style_only(text)


def test_anything_that_is_not_plain_short_text_is_refused():
    assert not style.style_only(None)
    assert not style.style_only("x" * 300)
    assert not style.style_only("keep it short\nand clear")  # one line only


def test_the_word_list_holds_no_number_month_day_or_currency_word():
    banned = {
        "one", "two", "three", "ten", "hundred", "thousand", "million", "ringgit", "dollars",
        "january", "monday", "bill", "mark", "rose", "grant",
    }
    assert not banned & style.WORDS


@pytest.mark.parametrize("text", corpus.SPELLED)
def test_a_number_written_out_is_found(text):
    assert "pattern.spelled_number" in patterns.kinds(text)


@pytest.mark.parametrize("text", [*corpus.SPELLED_QUIET, *corpus.SEARCHES])
def test_everyday_wording_has_no_spelled_number(text):
    assert "pattern.spelled_number" not in patterns.kinds(text)
