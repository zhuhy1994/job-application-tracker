"""Is this the same company? Is this the same job?

Both questions come up constantly: a new posting may be a job the owner already applied to, a research note may
describe a role that later shows up as an application receipt, and one company appears under several names
("Acme Pte Ltd", "Acme Singapore", "AcmeCloud"). Exact string comparison gets all of these wrong, so this module
compares by *meaning*, with rules simple enough to explain in one sentence each.

Companies -> :func:`company_key_of`
    Lowercase slug, legal and location suffixes stripped one at a time ("acme-group-pte-ltd" -> "acme"), then the
    owner's aliases applied (a brand to its parent). The loop runs until nothing changes, so suffixes and aliases
    can follow each other in any order.

Titles -> :func:`title_words` and :func:`near_identical`
    A title becomes a *set of meaningful words*: abbreviations expanded (AE -> account executive), filler,
    location, level and contract words dropped (a Senior Analyst and an Analyst are the same job at another
    level), plurals and word families folded (consulting/consultant -> consult). Two titles are the same job when
    their word sets overlap by at least 60% (Jaccard similarity), or when one title of two or more words sits
    entirely inside the other with at most three extra words ("Ops Analyst" inside "Regional Ops Analyst, APAC").

Brackets -> :func:`title_match`
    Bracketed detail ("(SMB)", "(12-month contract)") is ignored, because receipts often drop it. One exception:
    when *both* titles carry brackets that name different teams, the brackets are what tells the jobs apart, so
    the answer is "maybe" (ask the owner), never "same".

Certain enough to act alone -> :func:`same_opening`
    "Same job by meaning" is generous on purpose: it warns about a possible duplicate, and a false alarm costs one
    look. Linking a posting to an application is different: it records that the owner applied, with nobody looking.
    So that step uses the strict test: no word in either title may tell the two apart.

:func:`lead_check` puts both together into the duplicate and cooldown verdict used before every application.
"""

import datetime as dt
import re

from .rules import norm

ALIASES = {}  # brand or old name -> canonical company key; filled from the profile
RELATED = {}  # company key -> related company keys (e.g. a parent and its subsidiary), shown as context only


def known_employers():
    """Company keys the owner named as employers of their own: every alias target, and both sides of ``related``."""
    return set(ALIASES.values()) | set(RELATED) | {k for ks in RELATED.values() for k in ks}


# Legal and location suffixes stripped from company names, one per pass.
_BASE_SUFFIXES = [
    "pte-ltd",
    "pte",
    "ltd",
    "limited",
    "inc",
    "llc",
    "plc",
    "corp",
    "corporation",
    "holdings",
    "asia-pacific",
    "apac",
    "group",
    "shop",
    "se",
    "gmbh",
    "co",
]
CO_SUFFIX = re.compile("")  # set by set_company_suffixes() below


def set_company_suffixes(extra=()):
    """Rebuild the suffix pattern with the profile's extra suffixes (slug form, e.g. ``"hong-kong"``)."""
    global CO_SUFFIX
    words = sorted({slug(w) for w in list(_BASE_SUFFIXES) + list(extra) if slug(w)}, key=len, reverse=True)
    CO_SUFFIX = re.compile("-(?:" + "|".join(map(re.escape, words)) + ")$")


def slug(s):
    """'Acme & Co. (SG)' -> 'acme-co-sg'."""
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")


def company_key_of(name):
    """A company name as the tracker's ``company_key``: brackets dropped, '&' read as 'and', suffixes stripped and
    aliases applied until the key stops changing. A key that is a known alias target or a related employer stops
    the stripping, so a canonical key that happens to end in a suffix word is never cut."""
    known = known_employers()
    k = slug(re.sub(r"\([^)]*\)", " ", str(name)).replace("&", " and "))
    prev = None
    while prev != k:
        prev = k
        k = ALIASES.get(k, k)
        if k in known:
            break
        k = CO_SUFFIX.sub("", k)
    return k


set_company_suffixes()

# ---------------------------------------------------------------- titles
ABBR = {
    "s&o": "strategy operations",
    "ops": "operations",
    "mgr": "manager",
    "mgmt": "management",
    "assoc": "associate",
    "sr": "senior",
    "snr": "senior",
    "jr": "junior",
    "exec": "executive",
    "dev": "development",
    "ae": "account executive",
    "am": "account manager",
    "bd": "business development",
    "bdr": "business development representative",
    "sdr": "sales development representative",
    "csm": "customer success manager",
    "ba": "business analyst",
    "gtm": "go to market",
    "acq": "acquisition",
    "intl": "international",
    "eng": "engineer",
    "rep": "representative",
    "llm": "large language model",
    "genai": "generative ai",
    "t&s": "trust safety",
}

# Filler and location words carry no meaning about the job. The profile can add more (e.g. a brand name that is
# part of many titles at one employer).
BASE_STOPW = frozenset({"and", "the", "of", "&", "i", "ii", "apac", "a", "an", "for", "to", "in", "with"})
STOPW = set(BASE_STOPW)

# Level words: the same job at another level is still a duplicate.
SENIORITY = {"senior", "junior", "lead", "associate", "principal", "staff"}

# For the strict test only (same_opening): words that tell two levels of one job apart.
LEVELS = SENIORITY | {"i", "ii", "iii", "iv"}

# Contract words describe the terms, not the job.
QUALIFIER = {
    "contract",
    "month",
    "months",
    "year",
    "years",
    "permanent",
    "temporary",
    "fixed",
    "term",
    "full",
    "time",
    "part",
}

# Word families folded to one stem, so "Consultant" and "Consulting" match.
STEMS = {
    "consulting": "consult",
    "consultant": "consult",
    "consultancy": "consult",
    "operational": "operation",
    "transform": "transformation",
    "enable": "enablement",
    "engineering": "engineer",
    "analytics": "analyst",
    "analysis": "analyst",
}


def title_words(t, levels=False):
    """The comparable word set of a job title (see the module docstring). ``levels`` keeps the level words too."""
    out = set()
    for w in norm(t).split():
        for x in ABBR.get(w, w).split():
            if levels and x in LEVELS:
                out.add(x)
                continue
            if x in STOPW or x in SENIORITY or x in QUALIFIER or x.isdigit():
                continue
            if len(x) > 4 and x.endswith("s") and not x.endswith("ss"):
                x = x[:-1]  # plural to singular; "business", "class" keep their s
            out.add(STEMS.get(x, x))
    return out


def near_identical(tw, rw):
    """Same job by meaning: Jaccard similarity >= 0.6, or ``tw`` (2+ words) sits inside ``rw`` with at most
    3 extra words. Not symmetric on purpose: callers that need symmetry try both orders."""
    sim = len(tw & rw) / max(1, len(tw | rw))
    return sim >= 0.6 or (len(tw) >= 2 and tw <= rw and len(rw - tw) <= 3)


def title_match(a, b):
    """``'same'`` (same job by meaning), ``'maybe'`` (overlapping words: ask the owner) or ``'no'``.

    Bracketed detail is left out of the comparison: receipts often drop it, and a shared team tag must not make two
    different jobs look alike ("Inbound Sales Rep (SMB)" vs "SDR (SMB)"). When both titles carry brackets naming
    different teams, an otherwise identical pair becomes ``'maybe'``: the brackets are the difference."""
    sa, sb = without_brackets(a), without_brackets(b)
    if sa and sb and (sa != str(a) or sb != str(b)):
        m = _title_match(sa, sb)
        ba, bb = brackets(a), brackets(b)
        if m == "same" and ba and bb and not (ba & bb):
            return "maybe"
        return m
    return _title_match(a, b)


def without_brackets(t):
    return re.sub(r"\([^)]*\)", " ", str(t)).strip(" ,-")


def same_opening(a, b):
    """Strict: True only when no word tells the two titles apart, so a program may act on it without asking.

    Spelling, word order, contract terms and place words may differ ("Programmes Coordinator" and "Programme Coordinator
    (1-Year Contract)"). Everything else counts: the last word ("Platform Analyst" is not "Platform Engineer"), the
    level ("Lead" is not "Specialist"), and a bracket that only one title has ("Product Specialist (Payments)" may be
    one of several "Product Specialist" openings at the same employer)."""
    wa, wb = (title_words(without_brackets(t), True) | brackets(t) for t in (a, b))
    return wa == wb if wa or wb else same_text(a, b)


def same_text(a, b):
    """The same title but for case and punctuation. A title with no Latin letters or digits (Thai, Chinese) has no
    normalised form, so two of those are compared as written: they used to look equal to each other."""
    na, nb = norm(a), norm(b)
    return na == nb if na or nb else str(a).strip().lower() == str(b).strip().lower()


def brackets(t):
    """Meaningful words inside a title's brackets; contract, duration, place and work-mode words are ignored."""
    ws = set()
    for g in re.findall(r"\(([^)]*)\)", str(t)):
        ws |= title_words(g)
    return ws - {
        "contract",
        "month",
        "months",
        "year",
        "years",
        "full",
        "time",
        "fulltime",
        "permanent",
        "temporary",
        "remote",
        "hybrid",
    }


def _title_match(a, b):
    if same_text(a, b):
        return "same"
    ta, tb = title_words(a), title_words(b)
    if not ta or not tb:
        return "maybe"
    if near_identical(ta, tb) or near_identical(tb, ta):
        return "same"
    return "maybe" if len(ta & tb) / len(ta | tb) >= 0.3 else "no"


# ---------------------------------------------------------------- the duplicate and cooldown check
def lead_check(rows, company, title, today):
    """Should the owner apply to ``title`` at ``company``? Works on rows of ``applications.csv`` (strings), so it
    runs anywhere the CSV is, without the data folder.

    Returns ``(verdict, reasons, matches)``:

    * ``skip``: the same or a near-identical title was already sent to this company (a duplicate application
      looks careless to a recruiter, and the first one may still be under review);
    * ``caution``: earlier applications there, but a different job; the reasons list what to weigh (four or more
      roles already sent, a rejection in the last 30 days, every matured application silent, unknown titles,
      roles still live);
    * ``new``: no earlier application at this company.

    ``matches`` are the earlier applications with their word overlap, most similar first. Related employers are
    listed as context but never change the verdict."""
    T = dt.date.fromisoformat(today)
    k = company_key_of(company)
    known = known_employers()

    # Names that start alike count as one company ("acme" and "acme-labs"), so an application sent under a longer or
    # shorter name is still found. The one exception is a pair the owner named as two employers, such as a parent and
    # its subsidiary. Both keys must be named: a typed name nobody has listed ("Acme Labs" next to a listed "acme")
    # may well be the same company, and staying silent there would hide an earlier application.
    def other_known(rk):
        return rk != k and rk in known and k in known

    same = [
        r
        for r in rows
        if r["company_key"] == k
        or slug(r["company"]) == k
        or (
            not other_known(r["company_key"])
            and (slug(r["company"]).startswith(k + "-") or k.startswith(r["company_key"] + "-"))
        )
    ]
    rel = [r for r in rows if r["company_key"] in RELATED.get(k, [])]
    reln = [
        f"related employer in the tracker: {r['company']} — {r['role']} ({r['applied'] or 'undated'}, {r['status_asof']})"
        for r in rel
    ]
    if not same:
        return "new", [f"no earlier application at {company} (matched as '{k}')"] + reln, []
    tw = title_words(title)
    out = []
    verdict = "caution"
    reasons = [f"{len(same)} earlier application(s) at this company"]
    for r in same:
        rw = title_words(r["role"])
        sim = len(tw & rw) / max(1, len(tw | rw))
        out.append((round(sim, 2), r))
        if r["role_known"] == "True" and (same_text(r["role"], title) or near_identical(tw, rw)):
            verdict = "skip"
            closed = ", posting closed" if r.get("posting_closed") == "true" else ""
            reasons.append(
                f"same or near-identical role applied {r['applied']} ({r['status_asof']}{closed}): {r['role']}"
            )
    n = len(same)
    last_rej = max([r["outcome_date"] for r in same if r["stage"] == "rejected" and r["outcome_date"]] or [""])
    if n >= 4:
        reasons.append(f"{n} roles already sent to this company (rule: fewer per company)")
    if last_rej and (T - dt.date.fromisoformat(last_rej)).days <= 30:
        clears = dt.date.fromisoformat(last_rej) + dt.timedelta(days=31)
        reasons.append(f"rejected there on {last_rej}; the 30-day flag clears {clears}")
    mat = [r for r in same if r["matured"] == "True"]
    if mat and not any(r["any_reply"] == "True" for r in mat):
        reasons.append(f"all {len(mat)} matured applications there are silent")
    unk = [r for r in same if r["role_known"] == "False"]
    if unk:
        dates = ", ".join(r["applied"] or "undated" for r in unk)
        reasons.append(
            f"{len(unk)} earlier application(s) there with an unknown title ({dates}): check the company's portal"
        )
    live = [r for r in same if r["status_asof"] in ("active", "alive_new", "alive_cooling")]
    if live:
        reasons.append(f"{len(live)} still live there: " + "; ".join(f"{r['role']} ({r['status_asof']})" for r in live))
    return verdict, reasons + reln, sorted(out, key=lambda x: -x[0])
