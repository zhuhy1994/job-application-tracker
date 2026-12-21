"""Job application tracker.

Reads the facts of a job search (applications, replies, interviews, leads, postings) from plain JSON files and
derives everything else on the day you ask: what is still alive, what is going cold, what is unlikely, and how the
search is going. Designed by Huaying, built with Claude.

Modules, in the order data flows through them:

* :mod:`tracker.config`     whose search this is (name, time zone, aliases, priority groups)
* :mod:`tracker.store`      reading and writing the data folder; the content hash
* :mod:`tracker.rules`      the record vocabulary and the waiting rules (:class:`~tracker.rules.View`)
* :mod:`tracker.validate`   every rule a record must satisfy; ``doctor`` for cross-file consistency
* :mod:`tracker.matching`   company and title matching: the duplicate check before applying
* :mod:`tracker.leads`      merging research conversations into lead records
* :mod:`tracker.postings`   postings assessed in search rounds
* :mod:`tracker.staleness`  is a posting likely outdated?
* :mod:`tracker.sweep`      which Gmail threads changed since the last sweep
* :mod:`tracker.reports`    the Markdown reports and the CSV
* :mod:`tracker.dashboard`  the self-contained HTML dashboard
* :mod:`tracker.gitops`     a sync as one git commit
* :mod:`tracker.cli`        the command line (``python -m tracker --help``)
"""

__version__ = "30.0.0"

from .cli import main  # noqa: E402
from .leads import find_role, lead_plan, ts_norm  # noqa: E402
from .matching import company_key_of, lead_check, slug, title_match, title_words  # noqa: E402
from .postings import postings_csv  # noqa: E402
from .reports import (  # noqa: E402
    BLOCKS,
    BRIEF_BLOCKS,
    BRIEF_TEMPLATE,
    CSV_COLS,
    TEMPLATE,
    TRACKER_BLOCKS,
    csv_diff,
    g_active,
    g_cohort,
    g_company,
    g_digest,
    g_header,
    g_leads,
    g_patterns,
    g_progress,
    g_snapshot,
    g_table,
    g_weeks,
    new_document,
    render,
    summary_line,
    to_csv,
)
from .rules import View, fmt  # noqa: E402
from .store import load, load_leads  # noqa: E402
from .validate import validate, validate_leads, validate_staleness  # noqa: E402

__all__ = [
    "BLOCKS",
    "BRIEF_BLOCKS",
    "BRIEF_TEMPLATE",
    "CSV_COLS",
    "TEMPLATE",
    "TRACKER_BLOCKS",
    "View",
    "company_key_of",
    "csv_diff",
    "find_role",
    "fmt",
    "g_active",
    "g_cohort",
    "g_company",
    "g_digest",
    "g_header",
    "g_leads",
    "g_patterns",
    "g_progress",
    "g_snapshot",
    "g_table",
    "g_weeks",
    "lead_check",
    "lead_plan",
    "load",
    "load_leads",
    "main",
    "new_document",
    "postings_csv",
    "render",
    "slug",
    "summary_line",
    "title_match",
    "title_words",
    "to_csv",
    "ts_norm",
    "validate",
    "validate_leads",
    "validate_staleness",
]
