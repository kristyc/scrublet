"""Hard detectors: secrets and keys, cards, ID numbers, passports, bank accounts, phones,
emails and addresses. Each hit carries a value-free name ("pattern.card"), never the value.

The Malaysian pack ("my") is first; each pack is an ordered tuple of Detector, and an app maps
a detector's group to its own categories and its name to its own tier (hide, liftable or hard).
Moved from an AI assistant app's gate unchanged (ADR 0002), so its tests still hold.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from datetime import date
from typing import NamedTuple


def luhn(digits: str) -> bool:
    """The card checksum; order, parcel and booking numbers almost never pass it."""
    total = 0
    for index, char in enumerate(reversed(digits)):
        value = int(char) * (2 if index % 2 else 1)
        total += value - 9 if value > 9 else value
    return total % 10 == 0


class Hit:
    """A span found by code rather than one regex, read like a match (span, start, [0])."""

    def __init__(self, text: str, start: int, stop: int) -> None:
        self.text, self._span = text, (start, stop)

    def __getitem__(self, group: int) -> str:
        return self.text[slice(*self._span)]

    def start(self) -> int:
        return self._span[0]

    def span(self) -> tuple[int, int]:
        return self._span


class Cards:
    """A card number only if it starts with a card network's prefix and passes Luhn, so a
    13-19 digit order or tracking number is no hard block. Same search/finditer as a regex.

    Digits are read in printed groups, with up to 3 separators between groups: spaces (also
    non-breaking), a dash or a line break, so double spaces, column gaps and a number split
    over lines are one card. A card starts and ends at a group's edge,
    and a 16-digit card glued to other digits ("REF 4111...11110001") is read at either end
    of its run only, so a long reference is rarely a card by chance."""

    run = re.compile(r"(?<!\d)\d+(?:[\s-]{1,3}\d+)*(?!\d)")
    group = re.compile(r"\d+")
    # Visa 4; Mastercard 51-55 and 22-27; Amex 34/37; Diners and JCB 30/35/36/38/39;
    # Discover 6011/644-649/65; UnionPay 62.
    networks = re.compile(r"4|5[1-5]|2[2-7]|3[045689]|37|6011|64[4-9]|65|62")

    def card(self, digits: str) -> bool:
        return 13 <= len(digits) <= 19 and bool(self.networks.match(digits)) and luhn(digits)

    def finditer(self, text: str) -> Iterator[Hit]:
        for run in self.run.finditer(text):
            groups = [match.span() for match in self.group.finditer(text, *run.span())]
            yield from self._in(text, groups)

    def _in(self, text: str, groups: list[tuple[int, int]]) -> Iterator[Hit]:
        first = 0
        while first < len(groups):
            digits, found = "", None
            for last in range(first, len(groups)):  # the longest card from this group
                digits += text[slice(*groups[last])]
                if len(digits) > 19:
                    break
                # A card prints in groups of at most 6 (4-4-4-4, 4-6-5), or as one run: an
                # order number's 7-digit groups ("123-4567890-1234567") are no card.
                if last > first and any(b - a > 6 for a, b in groups[first : last + 1]):
                    break
                if self.card(digits):
                    found = last
            start, stop = groups[first]
            if found is not None:
                yield Hit(text, start, groups[found][1])
                first = found
            elif stop - start > 16 and any(
                self.card(text[at : at + 16]) for at in (start, stop - 16)
            ):
                yield Hit(text, start, stop)
            first += 1

    def search(self, text: str) -> Hit | None:
        return next(self.finditer(text), None)


class Valued:
    """A regex whose label is context only: a hit is the named group that matched (the
    number), so "IC 900101-14-5678" hides the number and keeps the word IC."""

    def __init__(self, pattern: re.Pattern[str]) -> None:
        self.pattern = pattern

    def finditer(self, text: str) -> Iterator[Hit]:
        for match in self.pattern.finditer(text):
            name = match.lastgroup or 0
            yield Hit(text, match.start(name), match.end(name))

    def search(self, text: str) -> Hit | None:
        return next(self.finditer(text), None)


class Phones:
    """Phone shapes, except a run made only of valid dates or clock times ("02-01-26
    03-01-26", "10.30 - 11.45"): a statement's dates and times are facts, not numbers to hide."""

    pattern = re.compile(r"(?<!\w)\+?\d[\d ().-]{7,32}\d(?!\w)")
    part = re.compile(r"(?:\d{4}-\d{2}-\d{2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}|\d{1,2}[.:]\d{2})")
    run = re.compile(part.pattern + r"(?:[\s-]+" + part.pattern + r")*")

    @staticmethod
    def calendar(value: str) -> bool:
        bits = re.split(r"[-/.:]", value)
        numbers = list(map(int, bits))
        if len(bits) == 2:
            return numbers[0] < 24 and numbers[1] < 60
        first, month, last = numbers
        year, day = (first, last) if len(bits[0]) == 4 else (last, first)
        if len(bits[-1]) == 2 and len(bits[0]) != 4:
            year += 2000
        try:
            date(year, month, day)
        except ValueError:
            return False
        return True

    def finditer(self, text: str) -> Iterator[Hit]:
        for match in self.pattern.finditer(text):
            value = match[0].strip()
            if self.run.fullmatch(value) and all(
                self.calendar(part[0]) for part in self.part.finditer(value)
            ):
                continue
            yield Hit(text, *match.span())

    def search(self, text: str) -> Hit | None:
        return next(self.finditer(text), None)


# Postcode ranges whose town makes a bare "47500 subang jaya" an address with no address word.
MY_POSTCODE_PLACES = (
    (40000, 40999, "Shah Alam"),
    (41000, 41999, "Klang"),
    (43000, 43099, "Kajang"),
    (46000, 46999, "Petaling Jaya"),
    (47000, 47099, "Sungai Buloh"),
    (47300, 47399, "Petaling Jaya"),
    (47500, 47599, "Subang Jaya"),
    (50000, 50999, "Kuala Lumpur"),
    (62000, 62999, "Putrajaya"),
    (63000, 63399, "Cyberjaya"),
)


class Postcodes:
    """A 5-digit postcode and its town: after an address word (any case, up to 4 town
    words), as a listed postcode range with its town, or with a capitalised town
    ("50450 Kuala Lumpur")."""

    pattern = re.compile(r"\b(?P<code>\d{5})[ \t]+(?P<place>[A-Za-z]+(?:[ \t]+[A-Za-z]+){0,3})\b")
    titled = re.compile(r"\d{5} [A-Z][a-z]+(?: [A-Z][a-z]+)?")
    context = re.compile(
        r"(?i)\b(?:address|alamat|post[ -]?code|poskod|jalan|jln|lorong|lrg|"
        r"persiaran|lebuh|taman|tmn)\b[^\r\n]{0,120}(?:\r?\n[^\r\n]{0,60})?$"
    )

    def __init__(self, places: tuple[tuple[int, int, str], ...]) -> None:
        self.places = places

    def finditer(self, text: str) -> Iterator[Hit]:
        for match in self.pattern.finditer(text):
            if self.context.search(text[max(0, match.start() - 190) : match.start()]):
                yield Hit(text, *match.span())
                continue
            place = next(
                (
                    place
                    for first, last, place in self.places
                    if first <= int(match["code"]) <= last
                    and re.match(re.escape(place) + r"\b", match["place"], re.IGNORECASE)
                ),
                None,
            )
            if place is not None:
                yield Hit(text, match.start(), match.start("place") + len(place))
            elif titled := self.titled.match(text, match.start()):
                yield Hit(text, *titled.span())

    def search(self, text: str) -> Hit | None:
        return next(self.finditer(text), None)


class Detector(NamedTuple):
    name: str  # value-free, e.g. "pattern.card"
    group: str  # "identity", "financial" or "credential"
    finder: re.Pattern[str] | Cards | Valued | Phones | Postcodes


CARD = Cards()
# Bank names that mark nearby digits as an account number. A space means an optional space.
MY_BANKS = (
    "maybank",
    "cimb",
    "public bank",
    "rhb",
    "hong leong",
    "ambank",
    "bsn",
    "bank islam",
    "bank rakyat",
    "affin",
    "alliance bank",
    "ocbc",
    "hsbc",
    "uob",
    "standard chartered",
    "agrobank",
    "muamalat",
    "mbsb",
)
BANKS = "|".join(re.escape(name).replace(r"\ ", " ?") for name in MY_BANKS)
YYMMDD = r"\d\d(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])"
_NOT_ACCOUNT = r"order|booking|tracking|member|membership|invoice|policy|ref\b|reference|receipt"
# Between an account word and its number: up to 40 characters on the label's line, then at
# most one line break and 40 more, never across an order/booking/member word.
_GAP = (
    r"(?:(?!" + _NOT_ACCOUNT + r")[^\n\d]){0,40}?"
    r"(?:\n(?:(?!" + _NOT_ACCOUNT + r")[^\n\d]){0,40}?)?"
)
_DIGIT_WORDS = r"(?:zero|oh|one|two|three|four|five|six|seven|eight|nine)"
_NUMBER_WORDS = (
    r"(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen"
    r"|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty"
    r"|ninety|hundred|thousand|million|billion|trillion|lakh|crore|dozen)"
)
_CURRENCY_WORDS = (
    r"(?:ringgit|dollars?|sen|cents?|euros?|pounds?|bucks|usd|myr|rm|sgd|baht|rupees?|yen)"
)
_SPELLED = (
    r"(?i)\b" + _NUMBER_WORDS + r"(?:[\s-]+(?:" + _NUMBER_WORDS + r"|and|a))*[\s-]+"
    + _CURRENCY_WORDS + r"\b|\b" + _DIGIT_WORDS + r"(?:[\s,-]+" + _DIGIT_WORDS + r"){3,}\b"
)


MY: tuple[Detector, ...] = (
    # Emails as printed or typed, including a space either side of "@" (ADR 204 benchmark).
    Detector(
        "pattern.email",
        "identity",
        re.compile(r"(?<![\w.+-])[\w.+-]+ ?@ ?[\w-]+(?:\.[\w-]+)*\.[a-zA-Z]{2,}"),
    ),
    Detector("pattern.phone", "identity", Phones()),
    # A street line (number + Malaysian road word) and a postcode + town (ADR 204). The
    # number may carry a unit ("No 12-3A", "B-5-2"), and the road word may start the next line.
    Detector(
        "pattern.street",
        "identity",
        re.compile(
            r"(?i)(?<!\w)(?:no\.? ?)?(?:[a-z]-)?\d{1,4}[a-z]?(?:[-/]\d{1,4}[a-z]?){0,3}"
            r",?(?:[ \t]+|[ \t]*\r?\n[ \t]*)"
            r"(?:jalan|jln|lorong|lrg|persiaran|lebuh|taman|tmn)\b[^\r\n,]*"
        ),
    ),
    Detector("pattern.postcode", "identity", Postcodes(MY_POSTCODE_PLACES)),
    # Birth dates need a birth word before them; ordinary document dates are kept.
    Detector(
        "pattern.birth_date",
        "identity",
        Valued(
            re.compile(
                r"(?i)(?:\b(?:dob|d\.o\.b|date[\s_]*of[\s_]*birth|birth(?:[\s_]*date|day)?|"
                r"born(?:[\s_]+on)?|(?:tarikh[\s_]+)?lahir)\b"
                r"|出生(?:日期|年月日)?)"
                r"[^\r\n]{0,30}?(?:\r?\n[^\r\n]{0,12})?"
                r"(?P<birth>(?<!\d)\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|"
                r"(?<!\d)\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4})(?!\d)"
            )
        ),
    ),
    # IC: its first 6 digits are a birth date (YYMMDD), and it is an IC only
    # when printed in its 6-2-4 groups (up to 3 spaces, dots, dashes or a line break between
    # them: "900101 - 14 - 5678", "900101-\n14-5678") or after an IC word. A bare 12-digit
    # run starting with a date ("Lazada order 261122123456") is an order: the phone pattern.
    Detector(
        "pattern.ic",
        "identity",
        Valued(
            re.compile(
                r"(?<!\d)(?P<grouped>" + YYMMDD + r"[\s.-]{1,3}\d{2}[\s.-]{1,3}\d{4})(?!\d)"
                r"|(?i:\b(?:ic|nric|mykad|k/p|kp|kad pengenalan)\b)[^\d]{0,20}?"
                r"(?<!\d)(?P<labelled>" + YYMMDD + r"[\s.-]{0,3}\d{2}[\s.-]{0,3}\d{4})(?!\d)"
            )
        ),
    ),
    # Passports: 1-2 letters + 6-9 digits after the word passport/pasport (a line break
    # allowed between). A letter + 8 digits alone ("receipt K12345678") is a receipt or parcel
    # code as often as a passport: pattern.id_shape below, hidden but never a hard block.
    Detector(
        "pattern.passport",
        "identity",
        re.compile(
            r"(?i)\bpas{1,2}port\b[^\d]{0,30}?(?<![a-z])[a-z]{1,2}[\s-]?\d(?:[\s-]?\d){5,8}(?!\d)"
        ),
    ),
    Detector("pattern.card", "financial", CARD),
    # Bank accounts, HARD only in account context: an account word or a bank's name before
    # the digits, the number on the same line or the line below its label. An
    # order, booking, tracking, member or reference word between them makes it no account
    # ("account order 123-...", "Star Alliance member 123..."). A bare digit run
    # (phones, parcels, orders) is the phone pattern: liftable and hidden on private paths,
    # never checked on a search. A bank's name counts only for 10-16
    # digits with no phone word between, never a 1300/1800 hotline (MY_BANKS).
    Detector(
        "pattern.account",
        "financial",
        re.compile(
            r"(?i)\b(?:account|acct|acc|a/c|akaun)\b" + _GAP + r"\d(?:[\s-]?\d){5,17}(?!\d)"
            r"|\b(?:" + BANKS + r")\b"
            r"(?:(?!hotline|call|tel|phone|contact|careline|whatsapp|fax|" + _NOT_ACCOUNT + r")"
            r"[^\n\d]){0,25}(?!1[38]00)\d(?:[\s-]?\d){9,15}(?!\d)"
        ),
    ),
    Detector(
        "pattern.amount",
        "financial",
        re.compile(r"(?i)(?:\b(?:RM|MYR|USD|EUR|GBP)\s*|[$€£])\d[\d,]*(?:\.\d+)?"),
    ),
    # Quoted values (password="x", JSON "password":"x", escaped quotes) are
    # covered whole, even unterminated; bare values stop at a delimiter (R3).
    Detector(
        "pattern.credential",
        "credential",
        re.compile(
            r"(?i)\b(?:password|passwd|passcode|pwd|api[ _-]?key|secret|token|otp|totp)[\"']?"
            r"\s*(?:[:=]|\bis\b)\s*(?:\"(?:[^\"\\\n]|\\.){1,512}\"?|'(?:[^'\\\n]|\\.){1,512}'?"
            r"|[^\s\"'\\,}]+)"
        ),
    ),
    # Keys and tokens by their own shape, so a hard item never depends on the name model
    #: provider prefixes, Bearer tokens, JWTs, PEM private keys, and a long
    # base64/hex run after a key, token, secret or password word.
    Detector(
        "pattern.key",
        "credential",
        re.compile(
            r"(?<![\w-])(?:sk-(?:ant-|proj-)?[\w-]{16,}|AIza[\w-]{30,}|(?:ghp|gho|ghu|ghs|ghr)_\w{30,}"
            r"|github_pat_\w{30,}|xox[abpr]-[\w-]{10,}|(?:AKIA|ASIA)[A-Z0-9]{16}"
            r"|eyJ[\w-]{8,}\.eyJ[\w-]{8,}\.[\w-]{8,})"
            r"|(?i:\bbearer\s+[\w.~+/-]{16,}=*)"
            r"|-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]{0,8192}?(?:-----END [A-Z ]*PRIVATE KEY-----|$)"
            r"|(?i:\b(?:key|token|secret|password|passwd)\b)[^\n\w]{0,20}"
            r"(?:\w+[^\n\w]{1,3}){0,3}?(?=[A-Za-z0-9+/_=-]{24,})(?=[^\s]*\d)[A-Za-z0-9+/_=-]{24,}"
        ),
    ),
    # A letter + 8 digits standing alone (a Malaysian passport's shape, and many receipt and
    # parcel codes): hidden where private content goes, never a hard block.
    Detector(
        "pattern.id_shape",
        "identity",
        re.compile(r"(?i)(?<![a-z0-9])[ahk][\s-]?\d(?:[\s-]?\d){7}(?!\d)"),
    ),
    # Numbers and amounts written out in words ("five thousand ringgit", "four two one one"):
    # a number word run that ends in a currency word, or four or more digit words in a row
    # (an account or card tail read aloud). Hidden where private content goes, never a hard block.
    Detector("pattern.spelled_number", "financial", re.compile(_SPELLED)),
)


PACKS = {"my": MY}


def pack(name: str = "my") -> tuple[Detector, ...]:
    return PACKS[name]


def find(text: str, packs: tuple[str, ...] = ("my",)) -> list[tuple[int, int, str]]:
    """Every (start, stop, name) a detector finds, in pack order. Never a value."""
    return [
        (*hit.span(), detector.name)
        for name in packs
        for detector in PACKS[name]
        for hit in detector.finder.finditer(text)
    ]


def kinds(text: str, packs: tuple[str, ...] = ("my",)) -> tuple[str, ...]:
    """Which detectors match `text`: names only."""
    return tuple(
        detector.name for name in packs for detector in PACKS[name] if detector.finder.search(text)
    )
