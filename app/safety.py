"""Fixed rules that run before any model call.

A model may add a warning of its own, but it can never clear one raised here.
They lean towards caution: "no burning smell" is also flagged, because a false
alarm costs a person one look and a miss could cost a fire.
"""

import re

URGENT = re.compile(
    r"\bburn(ing|t|s)?\b|\bsmok(e|ing|y)\b|\bspark(s|ing|ed)?\b|\b(on|caught|catch\w*) fire\b|\bflames?\b"
    r"|\b(electric|got a|gives?( me)?( a)?|getting( a)?) shocks?\b|\bgas (leak\w*|smell)|\bsmell of gas\b"
    r"|\bjal(ne|a|i)?\s+(ki|rah[aie]|ga[yi]\w*|hua|hui)\b|\bdhu?[au]+n?\b|\bchingari\w*|\baag\s+l\w+"
    r"|\bcurrent\s+(lag|aa|maar)\w*|\bgas\s+leak"
    r"|जल(ने|ा|ी)?\s*(की|रह|गय|गई|हु)|धुआ|धुँआ|धुंआ|चिंगारी|आग\s*(लग|निकल)|करंट|गैस\s*(लीक|की\s*(बदबू|गंध))",
    re.IGNORECASE,
)

OPT_OUT = re.compile(
    r"\b(do not|don'?t|never|stop)\s+(ever\s+)?(call(ing)?|phon(e|ing)|ring(ing)?\s+me|contact(ing)?|disturb(ing)?)\b"
    r"|\b(remove|delete|take)\b.{0,20}\b(my )?number\b|\bno more calls\b|\bunsubscribe\b"
    r"|\b(call|phone)\s+(mat|na)\s+(kar\w*|kij\w*)|\bdobara\s+(call|phone)\s+(mat|na|nahi)\b"
    r"|(कॉल|फ़ोन|फोन)\s*(मत|न|ना)\s*(कर|कीज)",
    re.IGNORECASE,
)

NOT_HOME = re.compile(
    r"\b(not|won'?t|cannot|can'?t|nobody|no one)\b.{0,15}\b(be |is |at )*(home|house|there|available)\b"
    r"|\bghar\s+(pe|par|mein|me)?\s*(koi\s+)?(nahi|nahin|nhi)\b|\b(nahi|nahin|nhi)\s+(rahung[ai]|milung[ai])\b"
    r"|घर\s*(पर|में|पे)?\s*(कोई\s*)?नहीं",
    re.IGNORECASE,
)


def flags(text: str) -> list[str]:
    """Return ["urgent"], ["opt_out"], both or neither."""
    found = []
    if URGENT.search(text):
        found.append("urgent")
    if OPT_OUT.search(text):
        found.append("opt_out")
    return found


def says_not_home(text: str) -> bool:
    return bool(NOT_HOME.search(text))
