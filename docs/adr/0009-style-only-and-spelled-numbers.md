# ADR 0009: A closed-list style check, and numbers written out in words

Status: accepted (5 Dec 2026)

## Why

An app that learns how its owner likes things written (shorter, a table, plain words) must keep
that note free of any fact. A detector cannot promise that: it finds what it knows. Review of the
first such filter found names nobody listed ("write like john smith", "tag the ceo, mr tan"), a
domain, an amount in words ("five thousand ringgit"), digits read aloud ("account ending four
two one one") and a company as the first word.

## Decision

- `scrublet_pii.style.style_only(text)` is a closed-list check: after NFKC the text must be plain
  ASCII, 3 to 200 characters, with only letters and light punctuation, and every word must be in a
  fixed list of common English words for form and tone. Anything else, unsure included, is
  refused. The list has no number word, month, weekday, currency word or word that is mostly a name.
  Add a word only when it can never be a fact.
- `patterns` gains `pattern.spelled_number` (group `financial`): a number-word run ending in a
  currency word, or four or more digit words in a row. Like `pattern.id_shape`, it hides where
  private content goes and is not a hard block.
- Synthetic cases live in `corpus` as `SPELLED`, `SPELLED_QUIET`, `STYLE_KEEP` and `STYLE_REFUSE`,
  apart from `CASES`, so an app adopts them with its own gate when it is ready.

## Not done

The list is English only. A style line in another language is refused until its words are added.
