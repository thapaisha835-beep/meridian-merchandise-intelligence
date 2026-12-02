"""Dictionary applied to review bodies, with local negation suppression."""

import re

LARGE, SMALL, TRUE, SHEER, QUALITY, ITCH, RETURN, PRAISE = TOPICS = (
    "Runs large",
    "Runs small",
    "True to size",
    "Sheer / see-through",
    "Quality problem",
    "Itchy / scratchy",
    "Return mentioned",
    "Compliments",
)
COMPLAINTS = [LARGE, SMALL, SHEER, QUALITY, ITCH, RETURN]
SIZE = "Sizing complaint"
COMBINED = "Return or quality"
RUN = r"(?:runs?|ran|fits?) (?:a (?:little|bit) |really |very |slightly )?"
PATTERNS = {
    LARGE: RUN + r"(?:big|large|loose)|too (?:big|large|loose)|siz(?:e|ed|ing) down",
    SMALL: RUN + r"(?:small|tight)|too (?:small|tight)|siz(?:e|ed|ing) up",
    TRUE: r"true[- ]to[- ]size|fits? as expected|tts",
    SHEER: r"sheer|see[- ]through|transparent",
    QUALITY: r"flimsy|fray(?:ed|ing)?|pill(?:ed|ing)|shr(?:ank|unk)|cheap(?:ly made)?|(?:poor|bad|low) quality|fell apart|unravel(?:ed|led|ling|ing)",
    ITCH: r"itchy|scratchy|itches",
    RETURN: r"return(?:ed|ing)?|sen[dt] (?:it |them |this )?back",
    PRAISE: r"compliments?",
}
REGEX = {
    key: re.compile(r"\b(?:" + value + r")\b", re.I) for key, value in PATTERNS.items()
}
NEG = re.compile(
    r"\b(?:not|never|no|isn['’]t|wasn['’]t|didn['’]t|won['’]t|don['’]t|doesn['’]t)(?:\s+(?:at|all|too|very|really|that|feel|look|seem|find|it|to|need|have|a|bit)){0,5}\s+$",
    re.I,
)


def matches(body: str, topic: str) -> bool:
    return any(
        not NEG.search(body[max(0, m.start() - 60) : m.start()])
        for m in REGEX[topic].finditer(body)
    )
