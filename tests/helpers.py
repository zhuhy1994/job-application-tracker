"""Shared fixtures for the unittest files: a small valid data folder."""

import json
import os

TODAY = "2026-10-07"


def role(i, company, title, applied, **kw):
    r = dict(
        schema=2,
        company=company,
        company_key=i.rsplit("-", 2)[0],
        role=title,
        role_known=True,
        batch=i.rsplit("-", 1)[0],
        applied=applied,
        applied_time=None,
        stage="no_reply",
        outcome_date=None,
        first_reply=None,
        precision={},
        track="operations",
        referral=False,
        src=["gmail"],
        steps=[],
        note="",
        updated=applied,
        channel="company_site",
        channel_basis="inferred",
        company_type="tech_mnc",
        referral_kind=None,
    )
    r.update(kw)
    return i, r


def make_data(path, profile=None):
    """Write a minimal valid data folder: two roles, meta/sync.json and (optionally) meta/profile.json."""
    os.makedirs(os.path.join(path, "roles-2026"), exist_ok=True)
    os.makedirs(os.path.join(path, "meta"), exist_ok=True)
    roles = [
        role("acme-20261001-1", "Acme", "Ops Analyst", "2026-10-01"),
        role("beta-20260901-1", "Beta", "Account Manager", "2026-09-01", track="sales"),
    ]
    for i, r in roles:
        with open(os.path.join(path, "roles-2026", i + ".json"), "w") as f:
            json.dump(r, f)
    meta = {"synced": TODAY, "total": 2, "by_stage": {"no_reply": 2}, "fresh_days": 14, "ghost_days": 45}
    with open(os.path.join(path, "meta", "sync.json"), "w") as f:
        json.dump(meta, f)
    if profile is not None:
        with open(os.path.join(path, "meta", "profile.json"), "w") as f:
            json.dump(profile, f)
