# ADR 0010: The detectors catch up with the assistant app's gate

Status: accepted (6 Dec 2026)

## Why

ADR 0002 moved the assistant app's detectors here unchanged on 22 Nov. The app kept improving
its own copy afterwards, so its main gate and Scrublet drifted. A parity run of both over this
corpus and the app's synthetic redaction fixtures (about 1,270 texts) found 7 spans the app hid that
Scrublet missed. The app now asks Scrublet for every span and keeps no
detector of its own, so each of its later fixes moves here first.

## Decision

- **Birth dates** (`pattern.birth_date`, group `identity`, new): a date after a birth word
  (DOB, date of birth, born, birthday, tarikh lahir, lahir, the Chinese birth-date words), on the
  same line or the line below. Only the date is the hit; ordinary document dates are kept.
- **Phones keep dates and times.** A phone-shaped run made only of valid dates or clock times
  ("02-01-26 03-01-26", "10.30 - 11.45") is no phone. The corpus already expected those facts
  to survive (`DOCUMENTS`); the old regex hid them.
- **Postcodes** (`Postcodes`): a postcode after an address word in any case ("Alamat: ...\n50450
  KUALA LUMPUR", up to 4 town words), or a listed postcode range with its town in any case
  (`MY_POSTCODE_PLACES`). Five digits and a capitalised word alone are no longer a postcode
  ("50000 Transactions", "Order 50450 Shipped Today", "99999 Kuala Lumpur"): the app's review
  found them hiding everyday facts. This is the one place Scrublet hides less (`POSTCODE_QUIET`).
- **Streets**: the house number may carry a unit ("No 12-3A", "B-5-2"), the road word may
  start the next line, and the rest of the line is covered, not just 40 characters.

Every span the old detectors found is still found, except dates and times read as phones and
a bare capitalised postcode shape.

## Verification

- The parity run after the change: 0 spans the app hid that Scrublet misses.
- `corpus.SHAPES` holds a synthetic case for each new kind of hit, and `DOCUMENTS` is checked to
  have no phone over its dates and times.
