"""Gmail sweep checker: which job-application threads changed since the last sweep?

The checker never sees email content. The agent lists the threads in the job-applications label and writes one
line per thread to a plain text file::

    <thread_id> <message_count> [YYYY-MM-DD]

This module compares that listing with the ledger (``meta/gmail-ledger.json``), which records, for every thread
already read, its message count, whether it sits in the label, and which applications it belongs to (``map``).
The comparison is pure set arithmetic on ids and counts, so it is cheap, repeatable and private.

What it reports, and why each one matters:

* **NEW**: a labelled thread the ledger does not know. Read it, add the application, add the thread to the ledger.
  Threads dated before the ledger's ``window_start`` are skipped (old mail that was labelled in bulk).
* **GREW**: a known thread has more messages: a reply or a rejection arrived. Read the new message(s).
* **SHRANK**: fewer messages than recorded, usually a deleted message. Worth a look.
* **MISSING**: an in-window ledger thread is no longer labelled (label removed by mistake?). A ``--partial`` listing
  (recent threads only) cannot tell, so this check is skipped for it; run a full listing about monthly.
* **LABELLED NOW**: a thread the ledger kept outside the label has been labelled; flip ``in_label``.
* **WATCHLIST**: threads kept outside the label on purpose (for example the owner's own sent mail) are checked by
  id from a second file; without it they are listed to fetch.
* **UNMAPPED**: an application sourced from Gmail that no ledger thread maps to (its evidence would be lost).
* **DANGLING**: a ledger thread that maps to an application the tracker no longer has.

``--apply`` records the new counts and the sweep date, and refuses while any NEW thread is unresolved, so a
thread can never be marked as read before its application exists.

Exit status: 0 when clean, 1 when something needs action.
"""

import sys

from . import config


def read_listing(path):
    """Parse a listing file into ``{thread_id: (message_count, date_or_None)}``. Blank or short lines are ignored."""
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if len(parts) >= 2:
                out[parts[0]] = (int(parts[1]), parts[2] if len(parts) > 2 else None)
    return out


def check(ledger, roles, seen, watch=None, partial=False):
    """Compare a label listing with the ledger.

    Returns ``(sections, problems, skipped)``: ``sections`` is a list of ``(title, items, fatal)`` in report order,
    ``problems`` counts the fatal sections that have items, and ``skipped`` lists the ids auto-skipped as older
    than the window."""
    threads = ledger["threads"]
    window = ledger["window_start"]
    in_label = {k: v for k, v in threads.items() if v["in_label"]}
    outside = {k: v for k, v in threads.items() if not v["in_label"]}
    skipped = [k for k, (n, d) in seen.items() if k not in threads and d and d < window]
    sections = [
        (
            "NEW in label, unlisted (read it, add the role, add to ledger)",
            [
                f"{k} ({n} msgs, {d or 'no date'})"
                for k, (n, d) in seen.items()
                if k not in threads and k not in skipped
            ],
            True,
        ),
        (
            "GREW (more messages: read the thread, log the reply or rejection)",
            [
                f"{k} {in_label[k]['n']}->{n} {in_label[k]['map']}"
                for k, (n, d) in seen.items()
                if k in in_label and n > in_label[k]["n"]
            ],
            True,
        ),
        (
            "SHRANK (fewer messages: check)",
            [f"{k} {in_label[k]['n']}->{n}" for k, (n, d) in seen.items() if k in in_label and n < in_label[k]["n"]],
            True,
        ),
        (
            "MISSING from label (in-window ledger thread no longer labelled)",
            (
                []
                if partial
                else [
                    f"{k} {v['map']}"
                    for k, v in in_label.items()
                    if k not in seen and not (v.get("d") and v["d"] < window)
                ]
            ),
            True,
        ),
        ("LABELLED NOW (ledger said outside the label: flip in_label)", [k for k in outside if k in seen], True),
    ]
    if watch is None:
        sections.append(
            (
                "WATCHLIST to fetch by id (metadata only, outside the label)",
                [f"{k} stored {v['n']} {v['map']}" for k, v in outside.items() if k not in seen],
                False,
            )
        )
    else:
        sections.append(
            (
                "WATCHLIST changed (outside-label thread grew or unreadable)",
                [
                    f"{k} {v['n']}->{watch.get(k, ('missing',))[0]}"
                    for k, v in outside.items()
                    if k not in seen and watch.get(k, (None,))[0] != v["n"]
                ],
                True,
            )
        )
    mapped = {b for v in threads.values() for b in v["map"]} | set(ledger.get("acknowledged", {}))
    batches = {r["batch"] for r in roles}
    sections.append(
        (
            "UNMAPPED (tracker row sourced from Gmail with no ledger thread)",
            sorted({r["batch"] for r in roles if "gmail" in r.get("src", []) and r["batch"] not in mapped}),
            True,
        )
    )
    sections.append(
        (
            "DANGLING (ledger maps to a batch the tracker does not have)",
            sorted(b for b in mapped if b not in batches),
            True,
        )
    )
    problems = sum(1 for _, items, fatal in sections if fatal and items)
    return sections, problems, skipped


def apply_listing(ledger, seen, skipped, partial, today=None):
    """Record the listing in the ledger (counts, ``in_label``, sweep dates). Returns the updated ledger, or raises
    ``ValueError`` while a NEW thread is unresolved."""
    threads = ledger["threads"]
    if any(k not in threads and k not in skipped for k in seen):
        raise ValueError("--apply refused: resolve NEW threads first")
    for k, (n, _) in seen.items():
        if k in threads:
            threads[k]["n"] = n
            threads[k]["in_label"] = True
    ledger["last_sweep"] = today or config.today_local()
    if not partial:
        ledger["last_full_sweep"] = ledger["last_sweep"]
    return ledger


def report(sections, problems, skipped, partial, window, out=sys.stdout):
    """Print the sections in the fixed order the agent's guide expects."""
    for i, (title, items, _) in enumerate(sections):
        print(f"{title}: {len(items)}", file=out)
        for item in items:
            print("  -", item, file=out)
        if i == 3 and partial:
            print("PARTIAL sweep: MISSING not checked (run a full label listing about monthly)", file=out)
    if skipped:
        print(f"auto-skipped as before {window}: {len(skipped)}", file=out)


def main(argv=None):
    """Standalone form, kept for scripts and tests::

    python -m tracker.sweep LEDGER.json ROLES.json SEEN.txt [WATCH.txt] [--apply OUT.json] [--partial] [--today D]
    """
    import json

    from .store import write_json

    args = list(sys.argv[1:] if argv is None else argv)
    partial = "--partial" in args
    if partial:
        args.remove("--partial")
    out_path = today = None
    for flag in ("--apply", "--today"):
        if flag in args:
            i = args.index(flag)
            if flag == "--apply":
                out_path = args[i + 1]
            else:
                today = args[i + 1]
            del args[i : i + 2]
    if len(args) < 3:
        print(main.__doc__)
        return 2
    with open(args[0], encoding="utf-8") as f:
        ledger = json.load(f)
    with open(args[1], encoding="utf-8") as f:
        roles = json.load(f)
    seen = read_listing(args[2])
    watch = read_listing(args[3]) if len(args) > 3 else None
    sections, problems, skipped = check(ledger, roles, seen, watch, partial)
    report(sections, problems, skipped, partial, ledger["window_start"])
    if out_path:
        try:
            write_json(out_path, apply_listing(ledger, seen, skipped, partial, today))
            print(f"ledger written to {out_path} (labels, counts, last_sweep)")
        except ValueError as e:
            print(e)
    print("OK clean" if not problems else f"ACTION NEEDED ({problems} groups)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
