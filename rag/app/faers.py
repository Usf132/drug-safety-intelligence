"""FAERS lookup for one covered drug. Co-occurrence counts only, not causation.
Pure local code; tables come from data.load()."""
from . import data
from .routing import GENERIC, asked_terms


def faers(ing, q, top=6):
    d = data.load()
    s, n = d.single[ing], d.n_reports[ing]
    asked = asked_terms(ing, q)
    top_terms = [t for t in s.head(top + 2).index if t.lower() not in GENERIC][:top]
    terms = list(dict.fromkeys(asked + top_terms))
    return {"ingredient": ing, "reports": n, "combo_pair_reports": d.combo[ing],
            "asked": asked,
            "reactions": [(t, int(s[t]), round(100 * s[t] / n, 1)) for t in terms]}