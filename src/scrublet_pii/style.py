"""Is this line about HOW something is written, and about nothing else? (ADR 0009)

`style_only(text)` is a closed-list check, the opposite of a detector: a detector looks for what
is private and misses what it does not know (an unknown name, a lower-case company, a number
spelled out). Here every word must be in a fixed list of common English words for form and
tone, and everything else is refused. Unsure means no. A line that passes holds no name, no
number (digits or words), no amount, no address, no link and no stand-in token, because none of
those words are on the list.

The list holds no month, weekday, number word, currency word or word that is mostly a given name
or surname (bill, mark, rose, grant...). Add a word only when it can never be a fact.
"""

from __future__ import annotations

import re
import unicodedata

MAX_CHARS = 200
_WORD = re.compile(r"[a-z]+(?:'[a-z]+)?")
_ALLOWED = re.compile(r"[A-Za-z ,.;:!?'()&/-]*")  # no digits, brackets, quotes, symbols, links

WORDS = frozenset(
    """
    a about above across action actions active add added adding after again against all allow
    also always am an and any anything are around as ask at away
    back bad based be because been before begin behind being below best better between big bit
    both box boxes brief briefer briefly bring but by
    call can cannot care careful carefully case cases certain change changes chart charts
    check clean clear clearer clearly close closing code column columns come common compare
    compared comparison concise conclusion context contrast could cover create
    dash dashes decide decision decisions default define detail details detailed diagram
    diagrams did different do does doing done down draft drafts drop during
    each easy easier easily else email emails empty end ending endings enough even every
    everything example examples except explain explained extra
    fact facts fewer few field fields final finally find first fit flow flowchart follow
    following for form format formal formatting forms found friendly from full
    general get give given go going good great group groups
    had has have heading headings headline help helpful here high highlight highlights how
    however
    idea if important in include included including inline instead into is it its itself
    jargon just
    keep key kind know
    label labels language large last later layout lead leave left length less let lets level
    light like likes line lines link list lists little long longer look lot low
    main make makes making many matter may me mean means message messages method might mind
    minimal more most much must my
    near need needs never new next no none not note notes nothing now
    of off often ok okay old on once only open option options or order other our out outline
    over own
    page pages paragraph paragraphs part parts past people per plain plan please plus point
    points polite positive possible prefer preferred prefers present previous proper
    question questions quick quickly quote quotes
    rather read reader readers ready really reason reasons recap recommend recommendation
    recommendations remove repeat repeated report reports rest result results review right
    rule rules run
    safe same say says section sections see seem send sentence sentences separate series set
    several shape share short shorter shortest should show shows side similar simple simpler
    simply size small smaller so some something sort space spaces specific split start state
    states step steps still straight structure structured style styles subject such suggest
    suggested suggestion suggestions summary sure
    table tables take taking talk tell tend text than that the their them then there these
    they thing things think this those though through time title titles to together tone too
    top topic total try turn  type
    under unless until up use used useful uses using usual usually
    value very view
    want wants was way ways we well were what when where whether which while who whole why
    wide will with within without word words work works would write writes writing written
    wrong
    yes yet you your non trade offs place placed places put puts
    product products writer writers analyst researcher research editor planner designer engineer
    summariser summarizer reviewer specialist expert coach helper assistant tracker release
    releases sprint meeting meetings task tasks project projects process processes document
    documents documentation proposal proposals policy policies strategy marketing support
    customer customers user users onboarding application applications cadence update updates
    status weekly daily monthly retro agenda minutes notes presentation slides deck
    don't doesn't didn't isn't aren't wasn't can't won't shouldn't wouldn't couldn't it's
    that's there's i'll i'd i'm i've you'll you'd we'll let's they'll
    bold italic italics bullet bullets numbered  markdown tabular chronological
    tidy tidier tidily neat consistent consistently tone voice tense active passive upbeat
    constructive direct directly honest blunt softer soften gentle warm cold dry lively
    visual visuals visually image images picture pictures sketch sketches colour colours
    summarise summarised summarising summarize summarized summarizing elaborate elaborated
    outline outlined headline  intro introduction opening closer closings greeting
    greetings  signature emoji emojis abbreviation abbreviations acronym acronyms
    technical   wording phrase phrases phrasing
    capital capitals uppercase lowercase spacing margin margins indent indented indentation
    numbering ordering sorted sort grouped grouping ranked ranking priority priorities
    pros cons  tradeoff tradeoffs  takeaway takeaways overview
    background  depth deeper shallow scannable skimmable skim skimming
    answer answers answering  upfront    single multiple
       narrow wider widest
    """.split()
)


def style_only(text: object) -> bool:
    """True only when `text` is plain ASCII after normalising and every word is on the list."""
    if not isinstance(text, str):
        return False
    folded = unicodedata.normalize("NFKC", text)
    if not folded.isascii() or not 3 <= len(folded) <= MAX_CHARS or not _ALLOWED.fullmatch(folded):
        return False
    found = _WORD.findall(folded.lower().replace("-", " ").replace("/", " "))
    return bool(found) and all(word in WORDS for word in found)
