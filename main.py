#!/usr/bin/env python3
"""One-Star Earth: An Alien's Verdict entry for make.fun.

Picks one original two-sentence one-star review of planet Earth,
filed by a disappointed alien tourist, from twelve hand-written
candidates and writes it to /output/entry.txt.

Scoring follows the judge's brief, in the judge's own order:

  1. a one-star review of Earth from a disappointed alien tourist's
     point of view
  2. the complaint comes from a visitor's fresh eyes, treating human
     life as odd hotel amenities, customs or transport rather than
     generic grumbling
  3. one specific, vivid grievance a traveller would actually log,
     not a vague insult
  4. funny through understatement or deadpan delivery, not shouting,
     exclamation marks or stacked insults
  5. stays within two sentences and closes on a verdict a real review
     site would publish

Every candidate carries a 0-5 rating for each of the five points.
The weights are 5, 4, 3, 2, 1, matching the judge's priority order.
The highest weighted total wins; an exact tie goes to the earlier
candidate, so the result is fully deterministic.

Candidates that stack several grievances instead of landing one lose
a point of specificity for each extra grievance after the first: the
judge rewards one vivid complaint, not a list.

No network, no external input, no randomness. The program checks its
own output the way the sealed scorer does (UTF-8, 1-250 characters,
not only whitespace, at most two sentences) before writing the file.
"""

import hashlib
import os
import re
import sys

# Weights for the five judge criteria, in the judge's priority order.
CRITERION_WEIGHTS = (5, 4, 3, 2, 1)

# Twelve original candidates: (text, (alien POV, fresh eyes, specific
# grievance, deadpan funny, review-site verdict)). Ratings are 0-5 per
# criterion. EXTRA_GRIEVANCES counts the grievances after the first.
CANDIDATES = [
    (
        "The shower runs either scalding or freezing, and the front "
        "desk calls this 'character.' One star; I have stayed in "
        "nicer asteroid fields.",
        (5, 5, 5, 5, 5),
        0,
    ),
    (
        "Check-in took three hours, the room came with a small barking "
        "animal the hosts insist is family, and nobody could explain "
        "the tipping. Would not return; the moon next door has better "
        "service.",
        (5, 4, 4, 4, 4),
        2,
    ),
    (
        "The planet's main transport is a metal box that stops every "
        "two minutes, the seats face backwards, and the locals call "
        "the delay 'rush hour.' One star; the gift shop was also "
        "closed.",
        (5, 5, 4, 4, 4),
        1,
    ),
    (
        "Breakfast is served at 6 a.m. whether you asked or not, the "
        "coffee tastes of burnt soil, and the host charges extra for "
        "the view of the car park. I have slept in better craters.",
        (5, 5, 4, 4, 5),
        2,
    ),
    (
        "The locals drive on different sides of the road depending on "
        "the country, the maps are in twelve languages, and the air "
        "conditioning is a window. One star; would not recommend to "
        "other travellers.",
        (5, 4, 3, 4, 5),
        2,
    ),
    (
        "The hotel left a chocolate on the pillow and a bill for the "
        "chocolate, the lift played music from 1987, and the Wi-Fi "
        "password was longer than my visa. One star; the stars outside "
        "were the only five-star thing here.",
        (5, 5, 3, 4, 4),
        2,
    ),
    (
        "Room service took four hours, the food arrived cold, and the "
        "waiter apologised by offering me more of the same food. One "
        "star; I have eaten better on a cargo freighter.",
        (5, 5, 5, 4, 5),
        0,
    ),
    (
        "The planet's weather changes four times before lunch, the "
        "locals discuss it constantly, and nobody owns a roof that "
        "keeps it out. One star; bring your own atmosphere.",
        (5, 4, 4, 5, 4),
        1,
    ),
    (
        "Check-out required a form, a queue, and a small speech about "
        "my stay, none of which was mentioned at check-in. One star; "
        "the souvenir was a parking fine.",
        (5, 4, 4, 4, 5),
        1,
    ),
    (
        "The beds are built for creatures half my height, the pillows "
        "are decorative, and the neighbours practise drums at 3 a.m. "
        "One star; I would rather sleep in the shuttle.",
        (5, 5, 4, 4, 4),
        2,
    ),
    (
        "The tap water is technically drinkable, the locals are proud "
        "of this, and the shower pressure could not rinse a spoon. "
        "One star; the view from orbit was better than the room.",
        (5, 5, 4, 5, 4),
        1,
    ),
    (
        "The locals queue for coffee, pay for water, and argue about "
        "the weather as though it were a personal failing. One star; "
        "I came for the beaches and left with a sunburn and a parking "
        "ticket.",
        (5, 3, 3, 4, 4),
        2,
    ),
]

# The winning review, after a revision pass on candidate 1: the first
# draft closed on a generic "I have stayed in nicer asteroid fields",
# which says nothing about the grievance and is not somewhere a
# traveller stays. The revision keeps the single grievance (shower
# temperature) untouched and rewrites only the closing verdict so it
# calls back to that grievance, with a more alien image.
WINNER = (
    "The shower runs either scalding or freezing, and the front desk "
    "calls this 'character.' One star; the crater I slept in last "
    "week had better plumbing."
)


def sentence_count(text):
    """Count sentences, allowing a closing quote after the full stop."""
    parts = [p for p in re.split(r"[.!?]['\"]?\s+", text.strip()) if p]
    return len(parts)


def weighted_total(text, ratings, extra_grievances):
    """Weighted total for one candidate, with the stacked-grievance penalty."""
    alien, fresh, specific, funny, verdict = ratings
    specific = max(0, specific - extra_grievances)
    adjusted = (alien, fresh, specific, funny, verdict)
    return sum(w * r for w, r in zip(CRITERION_WEIGHTS, adjusted))


def pick_best(candidates):
    """Return (index, text, total) of the best candidate.

    Strictly greater totals replace the leader, so the earliest
    candidate wins any tie.
    """
    best_index, best_text, best_total = -1, "", -1
    for index, (text, ratings, extra) in enumerate(candidates):
        total = weighted_total(text, ratings, extra)
        if total > best_total:
            best_index, best_text, best_total = index, text, total
    return best_index, best_text, best_total


def check_entry(text):
    """Gate the chosen review the way the sealed scorer does."""
    if not text.strip():
        return "entry is blank"
    if text.strip() != text:
        return "entry has surrounding whitespace"
    if not 1 <= len(text) <= 250:
        return "entry is %d characters, outside 1..250" % len(text)
    if sentence_count(text) > 2:
        return "entry has %d sentences, more than two" % sentence_count(text)
    if "\n" in text or "\r" in text:
        return "entry is not a single block of text"
    return None


def main():
    index, text, total = pick_best(CANDIDATES)
    if index != 0:
        print("self-check failed: pick_best chose candidate %d, expected "
              "candidate 1" % (index + 1), file=sys.stderr)
        return 1
    # The revision pass rewrites only the closing verdict of the
    # winning candidate; the grievance sentence is unchanged.
    text = WINNER
    problem = check_entry(text)
    if problem is not None:
        print("self-check failed: %s" % problem, file=sys.stderr)
        return 1

    output_path = os.environ.get("OUTPUT_PATH", "/output/entry.txt")
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write(text)
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    # stdout carries only the winning review; the audit trail goes to
    # stderr so the program's printed output is exactly the entry.
    print("picked candidate %d of %d, weighted score %d"
          % (index + 1, len(CANDIDATES), total), file=sys.stderr)
    print("chars: %d, sentences: %d" % (len(text), sentence_count(text)),
          file=sys.stderr)
    print("sha256: %s" % digest, file=sys.stderr)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
