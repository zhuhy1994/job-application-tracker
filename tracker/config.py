"""Owner profile: everything that differs from one job seeker to the next.

The rules engine (waiting windows, duplicate checks, reports) is the same for every user. What is personal lives
in a small JSON file, ``meta/profile.json`` in the data folder, so the same code can run two job searches side by
side without either one's details leaking into the code:

``owner``
    Name shown in report titles.
``region``
    Optional name of a region preset (``"sg"`` for Singapore), or null. A preset adds a country's job boards, hiring
    schemes and title words, and its time zone when ``utc_offset_hours`` is not set (see :mod:`tracker.regions`).
    Without one the tracker is neutral: generic channels and boards, UTC.
``utc_offset_hours``
    The owner's time zone. "Today", chat dates and Gmail sweep dates are calendar dates in this zone. Left out, the
    region's zone is used, or UTC.
``window_start``
    First date of the tracking window; older applications draw a warning.
``gmail_label``
    The Gmail label that holds job emails (documentation and sweep messages only).
``assistant``
    The name of the AI assistant that runs the syncs and search rounds ("Claude", "Gemini", "Codex"). The tracker
    view uses it in the default source labels ("Gemini search") and in "refreshed by ...".
``data_repo``
    Optional ``owner/name`` of the git repository that holds the data. ``sync finish`` refuses to push anywhere else.
``aliases`` / ``related``
    Company-name aliases (``{"brand-x": "parent-co"}``) and related employers shown as context in duplicate checks.
``company_suffixes`` / ``title_stopwords``
    Extra words to strip from company names and job titles (for example a country name).
``tracks``
    The owner's own job families, in the order the tracker view shows them. Each entry is a label, or a label with a
    one-line description for the view's key: ``{"admin_ops": "Admin and operations", "it": {"label": "IT",
    "description": "Helpdesk and systems support"}}``. Left out, a generic set is used (see ``rules.BASE_TRACK``).
``channels``
    Extra application channels on top of the built-in ones and the region's (for example a national job board).
``priority_groups`` / ``target_groups``
    Rules that map a role to the owner's priority groups (see :func:`priority_group`), and which groups count as
    "target" in the Patterns table. A rule may carry a ``label`` ("Group 1 · Sales"), shown by the tracker view.
``title_flags``
    Words in a job title worth their own row in the Patterns table, each ``{"label", "pattern"}`` (a case-insensitive
    regular expression): ``[{"label": "AI in the title", "pattern": "\\b(ai|machine learning)\\b"}]``. None by default.
``source_labels``
    Names and one-line descriptions of the three postings sources in the tracker view: ``reco`` (jobs the job sites
    recommended), ``search`` (the assistant's own search) and ``wide`` (its wider search). Each is ``{"label",
    "description"}``; ``{assistant}`` in either is replaced by the assistant's name. Keys left out keep the defaults.
``focus_company``
    Optional ``{"key": ..., "label": ...}``: one employer that dominates the data gets its own Patterns rows.
``caveats``
    Extra lines for the Caveats section of the tracker document.
``search``
    Settings for search rounds (see :mod:`tracker.reco`): ``reco_label``, the Gmail label that holds job alerts and
    recommendations; ``location``, where the owner searches; ``max_years``, the largest stated minimum experience
    worth keeping (a posting asking for more is dropped); ``first_pull_days``, how far back the first pull reads.
    Keys left out keep their defaults.

The active profile is process-wide: the CLI loads it once per run with :func:`activate`. Tests call ``activate()``
with no argument to restore the defaults.
"""

import copy
import datetime as dt
import json
import os
import re

from . import regions

DEFAULTS = {
    "owner": "Owner",
    "region": None,
    "utc_offset_hours": None,  # None: the region's zone, or UTC
    "window_start": "2026-01-01",
    "gmail_label": "Job applications",
    "assistant": "Assistant",
    "data_repo": None,
    "aliases": {},
    "related": {},
    "company_suffixes": [],
    "title_stopwords": [],
    "tracks": None,
    "channels": [],
    "priority_groups": [],
    "target_groups": [],
    "title_flags": [],
    "source_labels": {},
    "focus_company": None,
    "caveats": [],
    "search": {"reco_label": "Job recommendations", "location": None, "max_years": 4, "first_pull_days": 14},
}

SOURCE_DEFAULTS = {
    "reco": {"label": "Recommended", "description": "jobs that job sites recommended to you"},
    "search": {"label": "{assistant} search", "description": "{assistant}'s own search of job sites"},
    "wide": {
        "label": "{assistant} wider search",
        "description": "{assistant}'s search of other fields your background fits",
    },
}

_current = copy.deepcopy(DEFAULTS)
_current["utc_offset_hours"] = regions.BASE["utc_offset_hours"]
REGION = regions.merged(None)  # the active region's merged settings (tracker.regions); set by activate()


def get(key):
    """One setting from the active profile."""
    return _current[key]


def current():
    """A copy of the whole active profile."""
    return copy.deepcopy(_current)


def load_profile(data_dir):
    """Read ``<data_dir>/meta/profile.json`` (if present) over the defaults. Unknown keys are an error, because a
    typo in a setting would otherwise be ignored without a word."""
    prof = copy.deepcopy(DEFAULTS)
    path = os.path.join(data_dir, "meta", "profile.json")
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            given = json.load(f)
        unknown = sorted(set(given) - set(DEFAULTS))
        if unknown:
            raise SystemExit(f"meta/profile.json: unknown setting(s) {unknown}; allowed: {sorted(DEFAULTS)}")
        prof.update(given)
        prof["search"] = dict(DEFAULTS["search"], **(given.get("search") or {}))
    return prof


def activate(profile=None):
    """Make ``profile`` (a dict as returned by :func:`load_profile`) the active one and push it into the modules
    that keep lookup tables. Called with no argument it restores the defaults."""
    from . import matching, postings, rules, staleness  # imported here: those modules import this one

    prof = copy.deepcopy(DEFAULTS)
    prof.update(profile or {})
    prof["search"] = dict(DEFAULTS["search"], **((profile or {}).get("search") or {}))
    reg = regions.merged(prof["region"])  # raises on an unknown region name
    if prof["utc_offset_hours"] is None:
        prof["utc_offset_hours"] = reg["utc_offset_hours"]
    _check(prof)
    _current.clear()
    _current.update(prof)

    # Tables are updated in place, because other modules hold references to them.
    rules.TRACK.clear()
    rules.TRACK.update(track_labels(prof["tracks"]) or rules.BASE_TRACK)
    rules.CHANNEL.clear()
    rules.CHANNEL.update(rules.BASE_CHANNEL | set(reg["channels"]) | set(prof["channels"]))
    postings.P_ENUM["track"] = set(rules.TRACK)
    postings.P_ENUM["scheme"] = {"none", "unknown"} | set(reg["schemes"])
    staleness.RULES["board_hosts"] = list(reg["board_hosts"])
    staleness.RULES["platform_life"] = dict(reg["platform_life"])
    staleness.SITE_NAMES.clear()
    staleness.SITE_NAMES.update(reg["site_names"])
    REGION.clear()
    REGION.update(reg)

    matching.ALIASES.clear()
    matching.ALIASES.update({matching.slug(k): matching.slug(v) for k, v in prof["aliases"].items()})
    matching.RELATED.clear()
    matching.RELATED.update({matching.slug(k): [matching.slug(x) for x in v] for k, v in prof["related"].items()})
    matching.STOPW.clear()
    matching.STOPW.update(matching.BASE_STOPW | {w.lower() for w in reg["title_stopwords"] + prof["title_stopwords"]})
    matching.set_company_suffixes(prof["company_suffixes"])


def _check(prof):
    """Type checks with plain messages: the profile is edited by hand."""
    if not isinstance(prof["utc_offset_hours"], (int, float)) or not -12 <= prof["utc_offset_hours"] <= 14:
        raise SystemExit("profile: utc_offset_hours must be a number between -12 and 14")
    try:
        dt.date.fromisoformat(prof["window_start"])
    except (TypeError, ValueError):
        raise SystemExit("profile: window_start must be a YYYY-MM-DD date")
    if not isinstance(prof["assistant"], str) or not prof["assistant"].strip():
        raise SystemExit("profile: assistant must be a name, for example \"Claude\" or \"Gemini\"")
    tr = prof["tracks"]
    if tr is not None:
        if not isinstance(tr, dict) or not tr:
            raise SystemExit("profile: tracks must be a non-empty object of {key: label} or {key: {label, description}}")
        for k, x in tr.items():
            if not re.fullmatch(r"[a-z0-9_]+", k):
                raise SystemExit(f"profile: track key {k!r} must be lower-case letters, digits and _")
            ok = (isinstance(x, str) and x.strip()) or (
                isinstance(x, dict) and set(x) <= {"label", "description"} and isinstance(x.get("label"), str)
                and x["label"].strip() and isinstance(x.get("description", ""), str)
            )
            if not ok:
                raise SystemExit(f"profile: track {k!r} must be a label, or {{label, description?}}")
    for f in prof["title_flags"]:
        if not (isinstance(f, dict) and set(f) == {"label", "pattern"} and all(isinstance(f[x], str) and f[x] for x in f)):
            raise SystemExit("profile: each title_flags entry is {label, pattern}")
        re.compile(f["pattern"])
    sl = prof["source_labels"]
    if not isinstance(sl, dict) or set(sl) - set(SOURCE_DEFAULTS):
        raise SystemExit(f"profile: source_labels allows only {sorted(SOURCE_DEFAULTS)}")
    for k, x in sl.items():
        if not (isinstance(x, dict) and x and set(x) <= {"label", "description"} and all(isinstance(v, str) and v.strip() for v in x.values())):
            raise SystemExit(f"profile: source_labels.{k} must be {{label?, description?}} with text values")
    for k in ("aliases", "related"):
        if not isinstance(prof[k], dict):
            raise SystemExit(f"profile: {k} must be an object")
    for g in prof["priority_groups"]:
        if not isinstance(g, dict) or "group" not in g or not set(g) <= {"group", "tracks", "title", "label"}:
            raise SystemExit("profile: each priority_groups rule is {group, tracks?, title?, label?}")
        if g.get("title"):
            re.compile(g["title"])
    srch = prof["search"]
    if set(srch) - set(DEFAULTS["search"]):
        raise SystemExit(f"profile: search allows only {sorted(DEFAULTS['search'])}")
    if srch["location"] is not None and not (isinstance(srch["location"], str) and srch["location"].strip()):
        raise SystemExit("profile: search.location must be a place name, or null until the owner sets it")
    if not isinstance(srch["max_years"], int) or not isinstance(srch["first_pull_days"], int):
        raise SystemExit("profile: search.max_years and search.first_pull_days must be whole numbers")
    fc = prof["focus_company"]
    if fc is not None and not (isinstance(fc, dict) and fc.get("key") and fc.get("label")):
        raise SystemExit("profile: focus_company must be {key, label} or null")


def track_labels(tracks):
    """``{key: label}`` from the profile's tracks, whichever form each entry takes (None stays None)."""
    if not tracks:
        return None
    return {k: (x if isinstance(x, str) else x["label"]) for k, x in tracks.items()}


def track_descriptions():
    """``{key: description}`` for the tracks that carry one."""
    return {k: x["description"] for k, x in (_current["tracks"] or {}).items() if isinstance(x, dict) and x.get("description")}


def source_labels():
    """The three postings sources with the owner's names for them, ``{assistant}`` filled in."""
    out = {}
    for k, base in SOURCE_DEFAULTS.items():
        x = dict(base, **(_current["source_labels"].get(k) or {}))
        out[k] = {f: v.replace("{assistant}", _current["assistant"]) for f, v in x.items()}
    return out


def title_flags(title):
    """Labels of the profile's ``title_flags`` that match ``title``."""
    return [f["label"] for f in _current["title_flags"] if re.search(f["pattern"], title, re.I)]


def priority_group(track, title):
    """The owner's priority group for a role, from the ``priority_groups`` rules: the first rule whose conditions all
    hold wins. A rule may name ``tracks`` (a list of track keys) and/or ``title`` (a case-insensitive regular
    expression searched in the title). Returns ``"outside"`` when no rule matches, or ``""`` when the owner has
    set no groups at all (the hint is then left out of reports)."""
    rules_ = _current["priority_groups"]
    if not rules_:
        return ""
    for g in rules_:
        if g.get("tracks") and track not in g["tracks"]:
            continue
        if g.get("title") and not re.search(g["title"], title, re.I):
            continue
        return str(g["group"])
    return "outside"


def tz():
    """The owner's time zone as a fixed UTC offset."""
    return dt.timezone(dt.timedelta(hours=_current["utc_offset_hours"]))


def today_local():
    """Today's date (YYYY-MM-DD) in the owner's time zone; the default for every ``--today``."""
    return dt.datetime.now(tz()).date().isoformat()
