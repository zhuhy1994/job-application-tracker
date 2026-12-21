"""The record vocabulary and the waiting rules.

A role record stores only facts that came from an email or from the owner: when they applied, what the company
said and when. Everything a human actually wants to know ("is this still alive?", "when does it go cold?") is
*derived* from those facts on the day you ask, by :class:`View`. Nothing derived is ever written back, so a record
never goes stale just because time passed.

The waiting rules (all in days, set in ``meta/sync.json``):

* ``fresh_days`` (14): with no reply, a role is **New** for this many days, then **Going cold**.
* ``ghost_days`` (45): with no reply at this age, the role counts as **Unlikely**.
* ``ghost_days_referral`` (30): the same for referral applications. A referral reaches a person, and people
  answer quickly, so silence means more, sooner.
* ``conv_days`` (30): a role **in talks** with no new step *from the company* for this long also counts as
  Unlikely. The owner's own follow-ups do not restart the clock.

Two rules keep the numbers honest:

* A portal status ("under review", "screening") is **not** a reply. Only a message from a person, or a decision,
  moves a role out of ``no_reply``.
* ``posting_closed: true`` marks a ``no_reply`` role whose posting stopped taking applications. It becomes Unlikely
  at once, but it is still *not* a reply, so it stays in the reply-rate denominator. It is different from the stage
  ``closed`` ("Hiring closed"), which means the company itself said the role was paused or cancelled.
"""

import datetime as dt
import math
import re
from collections import Counter

from . import config

# ---------------------------------------------------------------- vocabulary of a role record (schema 2)
STAGE = {"active", "no_reply", "rejected", "closed"}

# The generic job families used when the owner sets none. An owner's own families come from profile ``tracks``.
BASE_TRACK = {
    "sales": "Sales",
    "operations": "Operations",
    "development": "Development",
    "traineeship": "Traineeship",
    "project_product": "Project / Product",
    "mixed": "Mixed",
}
TRACK = dict(BASE_TRACK)  # job families; the profile may replace the labels

STEP = {"reply", "interview", "followup", "note", "rejected", "closed"}

# How exact a date is. "estimated" = no source date at all, imputed by a rule the owner set. Such rows still count
# as replies, but stay out of every timing statistic.
PREC = {"approx", "week", "month", "estimated"}

SRC = {"gmail", "user"}  # where a fact came from: an email, or the owner's own report

BASE_CHANNEL = frozenset(
    {
        "company_site",
        "linkedin",
        "direct_to_hr",
        "email",
        "recruiter",
        "unknown",
    }
)
CHANNEL = set(BASE_CHANNEL)  # how the owner applied; a region preset and the profile may add more (config.activate)

BASIS = {"stated", "inferred", "none"}  # whether the channel was stated or inferred (e.g. from an ATS receipt)

CTYPE = {"big_tech", "tech_mnc", "other_mnc", "startup_scaleup", "local_company", "consulting", "government", "unknown"}

RKIND = {"link", "employee", "hiring_contact", "unspecified"}  # kind of referral

# <company_key>-<YYYYMMDD|undated>-<n>: one company, one day, one counter. The id without "-n" is the batch.
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*-(?:\d{8}|undated)-\d+$")

TIME_RE = re.compile(r"^\d\d:\d\d$")

REQ = [
    "schema",
    "company",
    "company_key",
    "role",
    "role_known",
    "batch",
    "applied",
    "stage",
    "outcome_date",
    "first_reply",
    "precision",
    "track",
    "referral",
    "src",
    "steps",
    "note",
    "updated",
]

# Title heuristics for seniority, tried in order (a "Senior Manager" is senior, not mid).
LEVELS = [
    ("trainee", r"trainee|graduate|early career|intern\b|programme"),
    ("senior", r"director|\bhead\b|\blead\b|\bad\b|senior manager|principal"),
    ("mid", r"manager|\bmgr\b|account executive|\bae\b|\bam\b|\bcsm\b|strategist|consultant|enterprise sales"),
    (
        "junior",
        r"associate|\bassoc\b|executive|exec\b|specialist|analyst|\brep\b|representative|\bsdr\b|\bbdr\b"
        r"|coordinator|assistant|trainer|engineer|officer",
    ),
]


def pdate(s):
    """A YYYY-MM-DD string as a date, or None for anything else (never raises)."""
    try:
        return dt.date.fromisoformat(s) if isinstance(s, str) and len(s) == 10 else None
    except ValueError:
        return None


def norm(s):
    """Lowercase, punctuation to spaces, single spaces: the form used to compare names and titles."""
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9& ]", " ", str(s).lower())).strip()


# ---------------------------------------------------------------- derived values (computed on read, never stored)
class View:
    """The roles as they stand on one date.

    ``View(rows, meta, today)`` reads the waiting windows from ``meta`` and answers per role: its status today
    (:meth:`st`, :meth:`phase`), the date it turns Unlikely (:meth:`cold`), whether it ever got a reply
    (:meth:`replied`) and whether that reply was good news (:meth:`positive`). Rates in the reports use only
    *matured* roles (:meth:`matured`): a role applied to three days ago has not had a fair chance to be answered,
    so counting it would make every recent week look worse than it is.
    """

    def __init__(self, rows, meta, today):
        self.rows, self.meta = rows, meta or {}
        self.T = dt.date.fromisoformat(today)
        self.FRESH = int(self.meta.get("fresh_days", 14))
        self.GHOST = int(self.meta.get("ghost_days", 45))
        self.GHOST_REF = int(self.meta.get("ghost_days_referral", self.GHOST))
        self.CONV = int(self.meta.get("conv_days", 30))
        bs = Counter(r["batch"] for r in rows)
        for r in rows:  # two display helpers, kept on the row under "_" names (never saved)
            r["_bs"] = bs[r["batch"]]  # how many roles went to that company that day
            r["_roles"] = r["role"] + (f" [{r['unit']}]" if r.get("unit") and r["unit"] not in r["role"] else "")

    P = staticmethod(lambda s: dt.date.fromisoformat(s) if s else None)

    def age(self, r):
        """Days since the application, or None when undated."""
        return (self.T - self.P(r["applied"])).days if r["applied"] else None

    def last_touch(self, r):
        """The company's latest dated step (a reply or an interview), else its first reply. The owner's own
        follow-ups and notes do not count: chasing a company does not make the role more alive."""
        d = [x["d"] for x in r.get("steps") or [] if x.get("d") and x.get("t") in ("reply", "interview")] + (
            [r["first_reply"]] if r.get("first_reply") else []
        )
        return self.P(max(d)) if d else self.P(r.get("applied"))

    def quiet(self, r):
        """In talks, but no new step from the company for ``conv_days``: counted as Unlikely."""
        lt = self.last_touch(r) if r["stage"] == "active" else None
        return bool(lt) and (self.T - lt).days >= self.CONV

    def ghost(self, r):
        """The waiting window before Unlikely: shorter for a referral, because a person answers sooner."""
        return self.GHOST_REF if r.get("referral") is True else self.GHOST

    def cold(self, r):
        """The date a waiting role turns Unlikely."""
        return self.P(r["applied"]) + dt.timedelta(days=self.ghost(r)) if r["applied"] else None

    @staticmethod
    def timed(r):
        """False when any of the role's dates was imputed (precision ``estimated``). Such a row counts as a reply,
        but a made-up date must not move a median or a weekly count."""
        p = r.get("precision") or {}
        return (
            p.get("outcome_date") != "estimated"
            and p.get("first_reply") != "estimated"
            and p.get("applied") != "estimated"
        )

    def st(self, r):
        """Status today: ``active`` / ``alive`` / ``unlikely`` / ``rejected`` / ``closed``."""
        if r["stage"] == "no_reply":
            return "unlikely" if (r.get("posting_closed") is True or self.age(r) >= self.ghost(r)) else "alive"
        if self.quiet(r):
            return "unlikely"
        return r["stage"]

    def phase(self, r):
        """Like :meth:`st`, with ``alive`` split into ``alive_new`` and ``alive_cooling`` at ``fresh_days``."""
        s = self.st(r)
        if s != "alive":
            return s
        return "alive_new" if self.age(r) < self.FRESH else "alive_cooling"

    @staticmethod
    def iv(r):
        """Number of interviews logged."""
        return sum(1 for x in r.get("steps") or [] if x.get("t") == "interview")

    @staticmethod
    def fr(r):
        """First response date; a rejection or closure with no earlier reply is itself the first response."""
        return r.get("first_reply") or (r["outcome_date"] if r["stage"] in ("rejected", "closed") else None)

    def replied(self, r):
        """Any response at all, automated rejections included."""
        return bool(self.fr(r)) or r["stage"] in ("active", "rejected", "closed")

    def positive(self, r):
        """Real interest: an interview logged, or the role is in talks."""
        return self.iv(r) > 0 or r["stage"] == "active"

    def matured(self, r):
        """Old enough to judge (at least ``fresh_days``), or undated. The denominator for every rate."""
        return r["applied"] is None or self.age(r) >= self.FRESH

    @staticmethod
    def flags(r):
        """The owner's title flags (profile ``title_flags``) that the title or team matches."""
        return config.title_flags(r["role"] + " " + (r.get("unit") or ""))

    @staticmethod
    def group(r):
        """The owner's priority group for this role (profile ``priority_groups``)."""
        return config.priority_group(r["track"], r["role"] + " " + (r.get("unit") or ""))

    @staticmethod
    def level(r):
        """Seniority guessed from the title: trainee / junior / mid / senior, ``unclear``, or ``unknown``."""
        if not r.get("role_known"):
            return "unknown"
        t = r["role"].lower()
        for name, pat in LEVELS:
            if re.search(pat, t):
                return name
        return "unclear"


# ---------------------------------------------------------------- formatting helpers
def fmt(d):
    """'7 Oct' (or 'n/a')."""
    return f"{d.day} {d.strftime('%b')}" if d else "n/a"


def dmy(d, year=True):
    """'7 Oct 2026', or '7 Oct' with year=False."""
    return f"{d.day} {d.strftime('%b')}" + (f" {d.year}" if year else "")


def rmed(a):
    """Median rounded half up to whole days (None for an empty list)."""
    a = sorted(a)
    if not a:
        return None
    m = len(a) // 2
    return math.floor((a[m] if len(a) % 2 else (a[m - 1] + a[m]) / 2) + 0.5)


LAB = {
    "active": "IN TALKS",
    "alive": "Alive",
    "unlikely": "Unlikely (silent past the window)",
    "rejected": "Rejected",
    "closed": "Hiring closed",
}

ORD = ["active", "alive", "unlikely", "rejected", "closed"]


def short(k):
    """Status label without its explanation in brackets."""
    return LAB[k].split(" (")[0]


PHASE_TXT = {
    "alive_new": "new",
    "alive_cooling": "going cold",
    "unlikely": "unlikely",
    "active": "IN TALKS",
    "rejected": "rejected",
    "closed": "hiring closed",
}


def today_local():
    """Today's date in the owner's time zone (see :mod:`tracker.config`)."""
    return config.today_local()
