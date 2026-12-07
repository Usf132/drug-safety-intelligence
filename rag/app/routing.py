"""Routing: drug detection, out-of-scope detection, asked-term recognition.
Pure local code (no Azure calls). Ported from the verified Colab version.
Label and FAERS tables come from data.load()."""
import re
from functools import lru_cache

from . import data

INGREDIENTS = data.INGREDIENTS

# Manual brand aliases (lowercase), added to those built from the label metadata
ALIAS_ADD = {
    "acetaminophen": ["tylenol", "paracetamol", "panadol"],
    "ibuprofen":     ["advil", "motrin", "nurofen"],
    "metformin":     ["glucophage", "glumetza", "fortamet"],
    "lisinopril":    ["zestril", "prinivil", "qbrelis"],
    "amoxicillin":   ["amoxil"],
}


@lru_cache(maxsize=1)
def get_aliases() -> dict:
    smap = data.load().smap
    aliases = {}
    for ing in INGREDIENTS:
        a = {ing}
        for col in ("brand_names", "generic_names"):
            for v in smap.loc[smap.canonical_ingredient == ing, col].dropna().unique():
                for t in re.split(r"[,;/]", v):
                    t = t.strip().lower()
                    if len(t) >= 4:
                        a.add(t)
        a |= set(ALIAS_ADD.get(ing, []))
        aliases[ing] = a
    return aliases


@lru_cache(maxsize=1)
def get_covered() -> set:
    return {t.upper() for a in get_aliases().values() for t in a}


def detect(q):
    ql = q.lower()
    return [i for i, a in get_aliases().items()
            if any(re.search(rf"\b{re.escape(t)}\b", ql) for t in a)]


def unknown_drugs(q):
    toks = set(re.findall(r"[A-Za-z]{5,}", q.upper()))
    return sorted((toks & data.load().known_drugs) - get_covered())


def route(q):
    d, u = detect(q), unknown_drugs(q)
    status = "refuse_unknown_drug" if (not d and u) else ("ok" if d else "no_drug")
    return {"status": status, "detected": d, "not_covered": u}


# ---------- Out-of-scope detection ----------
OOS = re.compile(
    r"\b(dose|doses|dosing|dosage|how much|interact\w*|contraindicat\w*|"
    r"boxed warning|black box|pregnan\w*|breastfeed\w*|alcohol|"
    r"(?:stop|stopping|quit|skip)\s+taking|with food|how long|missed dose|"
    r"overdose treatment)\b", re.I)
AE_INTENT = re.compile(r"side effect|adverse|reaction|cause|risk|reported|event", re.I)


def pure_oos(q):
    return bool(OOS.search(q)) and not AE_INTENT.search(q)


# ---------- US/UK spelling (FAERS uses UK, labels use US) ----------
_PAIRS = [("diarrhoea", "diarrhea"), ("haemorrhage", "hemorrhage"),
          ("anaemia", "anemia"), ("oedema", "edema"),
          ("glycaemia", "glycemia"), ("haematuria", "hematuria"),
          ("leukaemia", "leukemia"), ("ischaemia", "ischemia")]


def uk(s):
    for a, b in _PAIRS:
        s = s.replace(b, a)
    return s


def us(s):
    for a, b in _PAIRS:
        s = s.replace(a, b)
    return s


# ---------- Term vocabulary ----------
GENERIC = {"adverse reaction", "adverse event", "adverse drug reaction"}
BROAD = {"pain", "infection", "failure", "death", "drug", "toxicity"}

_ak = ["acute kidney injury", "renal failure", "acute renal failure", "renal impairment"]
# Final state of the Colab SYN dict (same keys, same insertion order)
SYN = {
    "muscle pain": ["myalgia", "musculoskeletal pain", "muscle pain"],
    "muscle ache": ["myalgia", "musculoskeletal pain", "muscle pain"],
    "kidney problems": _ak + ["interstitial nephritis", "nephritis"],
    "kidney damage": _ak + ["interstitial nephritis", "nephritis"],
    "liver damage": ["hepatotoxicity", "hepatic failure", "liver injury", "hepatitis",
                     "liver damage", "liver failure", "hepatic necrosis", "liver necrosis",
                     "hepatic injury", "liver toxicity", "hepatocellular"],
    "heart attack": ["myocardial infarction"],
    "allergic reaction": ["hypersensitivity", "anaphylaxis", "angioedema"],
    "acute kidney injury": _ak,
    "kidney injury": _ak,
    "renal failure": _ak,
    "weight gain": ["weight increased", "weight gain"],
    "hair loss": ["alopecia", "hair loss"],
    "stomach bleeding": ["gastrointestinal haemorrhage", "gastrointestinal hemorrhage",
                         "gastrointestinal bleeding", "peptic ulcer", "gastric ulcer"],
}


def asked_terms(ing, q):
    single = data.load().single
    ql = q.lower()
    qu = uk(ql)
    idx = {t.lower(): t for t in single[ing].index}
    c = [t for tl, t in idx.items()
         if tl not in GENERIC and tl not in BROAD
         and (re.search(rf"\b{re.escape(tl)}\b", ql) or re.search(rf"\b{re.escape(tl)}\b", qu))]
    for k, v in SYN.items():
        if re.search(rf"\b{re.escape(k)}\b", ql):
            c += [idx[p] for p in v if p in idx]
    c = list(dict.fromkeys(c))
    c = [t for t in c if not any(t != u and t.lower() in u.lower() for u in c)]
    return c[:4]


def term_groups(ing, q):
    ql, g = q.lower(), {}
    for t in asked_terms(ing, q):
        g[t] = list(dict.fromkeys([t.lower(), us(t.lower())]))
    for k, v in SYN.items():
        if re.search(rf"\b{re.escape(k)}\b", ql):
            for t in list(g):
                if g[t][0] in v:
                    g.pop(t)
            g[k] = sorted(set(v) | {k} | {us(x) for x in v})
    return g


def term_check(ing, groups):
    d = data.load()
    s = d.sec[(d.sec.ingredient == ing) & d.sec.single]
    ls = d.lab[d.lab.section_hash.isin(s.section_hash)]
    tot = int(ls.set_id.nunique())
    out = []
    for t, ph in groups.items():
        per = {}
        for p in ph:
            hit = s[s.low.str.contains(rf"\b{re.escape(p)}\b", regex=True)].section_hash
            per[p] = int(ls[ls.section_hash.isin(hit)].set_id.nunique())
        out.append((t, per, tot))
    return out