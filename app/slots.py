"""Turn the customer's words about time into one of the four slots.

The model only quotes what was said about time. This code decides which slot it
means, and it never guesses: "after lunch, maybe" gives options, not a booking.
"""

import re
from dataclasses import dataclass, field

HOURS = {1: (9, 11), 2: (11, 13), 3: (14, 16), 4: (16, 18)}
ALL = list(HOURS)

LABELS = {
    "en": {1: "9 to 11 AM", 2: "11 AM to 1 PM", 3: "2 to 4 PM", 4: "4 to 6 PM"},
    "hi": {1: "सुबह 9 से 11 बजे", 2: "सुबह 11 से दोपहर 1 बजे", 3: "दोपहर 2 से 4 बजे", 4: "शाम 4 से 6 बजे"},
    "hinglish": {1: "subah 9 se 11 baje", 2: "subah 11 se dopahar 1 baje", 3: "dopahar 2 se 4 baje", 4: "shaam 4 se 6 baje"},
}

NUMBER_WORDS = {
    "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "chhe": 6, "che": 6,
    "nau": 9, "das": 10, "gyarah": 11, "barah": 12,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पाँच": 5, "पांच": 5, "छह": 6, "छः": 6,
    "नौ": 9, "दस": 10, "ग्यारह": 11, "बारह": 12,
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
}
TO = r"(?:to|till|until|and|se|से|-|–)"
OCLOCK = r"(?:o'?clock|baje|bje|बजे)"
HOUR = r"(\d{1,2})(?::\d{2})?\s*(am|pm)?"

RANGE = re.compile(rf"\b{HOUR}\s*(?:{OCLOCK}\s*)?{TO}\s*{HOUR}")
BOUND = re.compile(
    rf"\b(after|before|by)\s+{HOUR}\b|\b{HOUR}\s*{OCLOCK}?\s*(ke baad|ke bad|se pehle|के बाद|से पहले)"
)
SINGLE = re.compile(rf"\b{HOUR}\s*{OCLOCK}|\b(\d{{1,2}})(?::\d{{2}})?\s*(am|pm)\b|\bat\s+{HOUR}\b|^\W*{HOUR}\W*$")

HEDGE = re.compile(r"\b(maybe|perhaps|probably|around|sometime|shayad|shaayad|lagbhag|might|not sure)\b|शायद|लगभग")
ANY_TIME = re.compile(r"\b(any ?time|whenever|kabhi bhi|kisi bhi (time|samay))\b|कभी भी|किसी भी (समय|टाइम)")
PART_OF_DAY = [
    (re.compile(r"\b(after ?noon|after lunch|post lunch|lunch ke baad|dopahar|dopeher)\b|दोपहर|लंच के बाद"), [3, 4]),
    (re.compile(r"\b(morning|before lunch|subah|savere)\b|सुबह|सवेरे"), [1, 2]),
    (re.compile(r"\b(evening|shaam|sham)\b|शाम"), [4]),
]
OTHER_DAY = re.compile(
    r"\b(today|aaj|day after( tomorrow)?|parso|parson|next (week|month|day)|agle (hafte|din|mahine)"
    r"|(mon|tues|wednes|thurs|fri|satur|sun)day|som(war|vaar)|mangal(war|vaar)|budh(war|vaar)|guru(war|vaar)"
    r"|shukra?(war|vaar)|shani(war|vaar)|ravi(war|vaar)|another day|other day|kisi aur din|kal nahi|not tomorrow)\b"
    r"|आज|परसों|अगले|सोमवार|मंगलवार|बुधवार|गुरुवार|शुक्रवार|शनिवार|रविवार|किसी और दिन|कल नहीं"
)


@dataclass
class TimeChoice:
    slot: int | None = None                           # set only when the time is exact
    options: list[int] = field(default_factory=list)  # what a vague time could mean
    other_day: bool = False

    @property
    def vague(self) -> bool:
        return self.slot is None and bool(self.options)


def label(slot: int, language: str = "en") -> str:
    return LABELS[language][slot]


def _clean(text: str) -> str:
    text = text.lower().translate(str.maketrans("०१२३४५६७८९", "0123456789"))
    text = re.sub(r"\b([ap])\.?\s?m\b\.?", r"\1m", text)
    # Number words count only next to a time word, because "do" is also English.
    for word, number in NUMBER_WORDS.items():
        text = re.sub(rf"(?<!\w){word}(?=\s*(?:{OCLOCK}|{TO}\s|am\b|pm\b))", str(number), text)
    return text


def _hour24(hour: str, half: str | None) -> int:
    value = int(hour)
    if half == "pm" and value < 12:
        return value + 12
    if half is None and 1 <= value <= 8:  # nobody visits at 3 AM
        return value + 12
    return value


def _slot_at(hour: int) -> int | None:
    return next((s for s, (start, end) in HOURS.items() if start <= hour < end), None)


def read_time(words: str | None) -> TimeChoice:
    if not words:
        return TimeChoice()
    text = _clean(words)
    if OTHER_DAY.search(text):
        return TimeChoice(other_day=True)

    slot, options = None, []
    if found := RANGE.search(text):
        end = _hour24(found[3], found[4])
        start = _hour24(found[1], found[2] or (found[4] if int(found[1]) < 9 else None))
        slot = next((s for s, hours in HOURS.items() if hours == (start, end)), None)
        if slot is None:
            options = [s for s, (a, b) in HOURS.items() if a < end and start < b] or ALL
    elif found := BOUND.search(text):
        word = found[1] or found[6]
        hour = _hour24(found[2] or found[4], found[3] or found[5])
        if word in ("after", "ke baad", "ke bad", "के बाद"):
            options = [s for s, (a, _) in HOURS.items() if a >= hour] or ALL
        else:
            options = [s for s, (_, b) in HOURS.items() if b <= hour] or ALL
    elif found := SINGLE.search(text):
        groups = [g for g in found.groups() if g]
        hour = _hour24(groups[0], groups[1] if len(groups) > 1 else None)
        slot = _slot_at(hour)
        options = [] if slot else ALL
    elif ANY_TIME.search(text):
        options = ALL
    else:
        options = next((slots for pattern, slots in PART_OF_DAY if pattern.search(text)), [])
        if not options and HEDGE.search(text):
            options = ALL

    if slot and HEDGE.search(text):  # "3 o'clock, maybe" is not a booking yet
        slot, options = None, [slot]
    return TimeChoice(slot, list(options))


def customers_own_words(quote: str | None, text: str) -> str | None:
    """Check the model's quote. If it changed the words or left out a "maybe", use the whole reply."""
    if quote is None:
        return None
    same = " ".join(quote.lower().split()) in " ".join(text.lower().split())
    return quote if same and not HEDGE.search(text.lower()) else text
