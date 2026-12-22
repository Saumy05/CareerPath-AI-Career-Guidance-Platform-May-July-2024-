"""Find skills in free text using the taxonomy (whole-term matching, aliases, ambiguity guard)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional

from ..data.skills import AMBIGUOUS, SKILLS

# A term must not be glued to other letters, digits, '+', '#' (c++ vs c) or a leading '.' (asp.net vs .net).
_LEFT = r"(?<![A-Za-z0-9+#.])"
_RIGHT = r"(?![A-Za-z0-9+#])"
_LINE_SPLIT = re.compile(r"[\n;|•·]+")


@dataclass
class SkillHit:
    name: str
    count: int


class SkillExtractor:
    def __init__(self, skills: Optional[Dict[str, dict]] = None, ambiguous: Optional[List[str]] = None):
        self.skills = skills or SKILLS
        self.ambiguous = set(ambiguous if ambiguous is not None else AMBIGUOUS)
        self._term_to_skill: Dict[str, str] = {}
        for name, info in self.skills.items():
            for term in [name, *info["aliases"]]:
                self._term_to_skill.setdefault(term.lower(), name)
        # Longest terms first so "react native" wins over "react" and "node.js" over "node".
        terms = sorted(self._term_to_skill, key=len, reverse=True)
        self._pattern = re.compile(_LEFT + "(" + "|".join(re.escape(t) for t in terms) + ")" + _RIGHT, re.IGNORECASE)

    def extract(self, text: str) -> List[SkillHit]:
        counts: Dict[str, int] = {}
        for segment in _LINE_SPLIT.split(text):
            matches = [(m.group(1).lower(), self._term_to_skill[m.group(1).lower()]) for m in self._pattern.finditer(segment)]
            if not matches:
                continue
            firm = {skill for term, skill in matches if term not in self.ambiguous}
            for term, skill in matches:
                if term in self.ambiguous and len(firm - {skill}) < 2:
                    continue  # "go", "r", ... only count next to at least two other skills
                counts[skill] = counts.get(skill, 0) + 1
        return [SkillHit(name, n) for name, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]

    def names(self, text: str) -> List[str]:
        return [h.name for h in self.extract(text)]


_default: Optional[SkillExtractor] = None


def get_extractor() -> SkillExtractor:
    global _default
    if _default is None:
        _default = SkillExtractor()
    return _default
