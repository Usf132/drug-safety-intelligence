"""Deterministic answer builder: the code writes the whole answer (no LLM text).
Sections: FDA label excerpts, FAERS co-occurrence, UC5/UC6 slot.
Ported from the verified Colab version (ask_det2)."""
import re

from . import data
from .faers import faers
from .retrieval import label_query, retrieve
from .routing import (INGREDIENTS, OOS, pure_oos, route, term_check,
                      term_groups)


def _norm(s):
    return re.sub(r"\s+", " ", s).strip()


def excerpts(ing, phrases, k=3, width=220):
    SEC2 = data.load().SEC2
    sub = SEC2[(SEC2.ingredient == ing) & SEC2.single & ~SEC2.otc]
    low = sub.text.str.lower()
    scored = []
    for p in phrases:
        m = low.str.contains(rf"\b{re.escape(p)}\b", regex=True)
        if m.any():
            scored.append((int(sub.loc[m, "n_labels"].sum()), p, sub[m]))
    scored.sort(key=lambda x: -x[0])
    out, seen = [], set()
    for n, p, d in scored:
        r = d.sort_values(["n_labels", "latest"], ascending=False).iloc[0]
        i = re.search(rf"\b{re.escape(p)}\b", r.text.lower()).start()
        a, b = max(0, i - width), min(len(r.text), i + len(p) + width)
        s = ("..." if a else "") + _norm(r.text[a:b]) + ("..." if b < len(r.text) else "")
        key = re.sub(r"[^a-z0-9]", "", s.lower())[:150]
        if key in seen:
            continue
        seen.add(key)
        out.append((p, n, s, r))
        if len(out) == k:
            break
    return out


def table_excerpt(hits, span=1800):
    if not hits:
        return None, None
    ing = hits[0]["ingredient"]
    SEC2 = data.load().SEC2
    sub = SEC2[(SEC2.ingredient == ing) & SEC2.single & ~SEC2.otc]
    pat = r"Table\s+\d+[.:][^.]{0,300}?(?:Trials|Studies|Patients)"
    m = sub.text.str.contains(pat, regex=True)
    cand = sub[m] if m.any() else sub
    r = cand.sort_values(["n_labels", "latest"], ascending=False).iloc[0]
    mm = re.search(pat, r.text)
    start = mm.start() if mm else 0
    s = r.text[start:start + span]
    cut = max(s.rfind(". "), s.rfind(" "))
    if cut > span * 0.6:
        s = s[:cut]
    return r, _norm(s) + " ..."


def ask_det2(q, quiet=False):
    r = route(q)
    P = (lambda *a: None) if quiet else print
    if r["status"] == "refuse_unknown_drug":
        msg = (f"I cannot answer this. {', '.join(r['not_covered'])} is not covered. "
               f"The data covers only: {', '.join(INGREDIENTS)}. This is not medical advice.")
        P(msg)
        return msg
    if r["status"] == "no_drug":
        msg = f"Please name one of the covered drugs: {', '.join(INGREDIENTS)}. This is not medical advice."
        P(msg)
        return msg
    if pure_oos(q):
        msg = ("I cannot answer this. The label data holds adverse reactions sections only, "
               "so dosing, interactions, contraindications, boxed warnings and pregnancy "
               f"are not covered. I can answer adverse reaction questions for: {', '.join(INGREDIENTS)}. "
               "This is not medical advice.")
        P(msg)
        return msg
    ings = r["detected"]
    groups = {ing: term_groups(ing, q) for ing in ings}
    out = []
    if r["not_covered"]:
        out.append(f"Not covered (outside the data): {', '.join(r['not_covered'])}. "
                   f"Answering for {', '.join(ings)} only.\n")
    out.append("1. FDA label (adverse reactions sections), verbatim excerpts")
    for ing in ings:
        phrases = list(dict.fromkeys(p for ph in groups[ing].values() for p in ph))
        if phrases:
            ex = excerpts(ing, phrases)
            if not ex:
                out.append(f"- {ing}: no label section contains the asked wording.")
            for p, n, s, rr in ex:
                out.append(f"- {ing}, '{p}' (matching sections cover {n} label(s)): {s}\n"
                           f"    source: section {rr.section_hash}, label set_id {rr.set_id}, "
                           f"label date {rr.latest}, identical text in {rr.n_labels} label(s)")
        else:
            hits = retrieve(label_query(q, [ing]), k=5)
            hits = [h for h in hits if h["ingredient"] == ing] or hits
            rr, s = table_excerpt(hits)
            if rr is not None:
                out.append(f"- {ing}: {s}\n    source: section {rr.section_hash}, label set_id {rr.set_id}, "
                           f"label date {rr.latest}, identical text in {rr.n_labels} label(s)")
            else:
                out.append(f"- {ing}: no passage retrieved.")
    out.append("  Note: label tables are flattened in the source text, so column headings and markers "
               "may be missing. Other label versions may use different tables.")
    for ing in ings:
        for t, per, tot in term_check(ing, groups[ing]):
            out.append(f"  Computed check, {t}: " + ", ".join(f"'{p}' in {n}" for p, n in per.items())
                       + f" of {tot} {ing} labels (whole-word match; other wordings not counted)")
    out.append("\n2. FAERS observations (co-occurrence, not causation)")
    out.append("  Spontaneous reports. Percentages are shares of that drug's single-ingredient "
               "primary-suspect reports, not incidence or risk, and do not show causation.")
    for ing in ings:
        f = faers(ing, q, top=6)
        out.append(f"  {ing}: {f['reports']:,} single-ingredient primary-suspect reports")
        asked = [x for x in f["reactions"] if x[0] in f["asked"]]
        rest = [x for x in f["reactions"] if x[0] not in f["asked"]]
        if asked:
            out.append("    Terms asked about:")
            out += [f"      - {t}: {c:,} reports ({p}%)" for t, c, p in asked]
        out.append("    Most reported overall:")
        out += [f"      - {t}: {c:,} reports ({p}%)" for t, c, p in rest]
        out.append(f"    Combination products containing {ing}: "
                   + (f"{f['combo_pair_reports']:,} report-reaction pairs (different unit, not comparable)"
                      if f["combo_pair_reports"] else "none in this dataset"))
    out.append("\n3. Analytical findings (UC5/UC6)\n  No UC5/UC6 analytical output is available.")
    if OOS.search(q):
        out.append("\nNote: dosing, interactions, contraindications, boxed warnings and pregnancy are "
                   "outside the data (adverse reactions sections only), so that part is not answered.")
    out.append("\nThis is not medical advice.")
    txt = "\n".join(out)
    P(txt)
    return txt