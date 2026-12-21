"""Region presets: the local job boards, hiring schemes and words of one country, switched on with one setting.

Why this module exists. The tracker was first built for a job search in Singapore, and a few Singapore terms (its
national job boards, its government hiring schemes, "SG" in job titles) were built into the code. For anyone else
they were noise, and some of them were quietly wrong (a Singapore board's 30-day ad lifetime applied to a board the
owner never uses). The code now ships neutral: generic channels, generic boards, UTC. A profile that sets
``"region": "sg"`` gets every Singapore default back in one move, exactly as before.

What a preset may hold (every key is optional; each one *adds to* the neutral base, never replaces it):

``utc_offset_hours``   the time zone used when the profile does not set its own
``channels``           extra application channels (national job boards, a government careers portal)
``title_stopwords``    words ignored when two job titles are compared (the country name, scheme codes)
``schemes``            government hiring schemes a posting can be tagged with
``board_hosts``        job-board hosts, for the outdated-postings check ("is this an aggregator?")
``platform_life``      how many days an ad lives on a board before it closes or is reposted
``site_names``         display names for board hosts ("sg.jobstreet.com" -> "Jobstreet")
``lang``               the page language for the tracker view (``en-SG``)

To add a country, add an entry to :data:`PRESETS` with its sources in comments, and a test.
"""

PRESETS = {
    "sg": {
        "utc_offset_hours": 8,
        # Singapore's national job portal (MyCareersFuture), the public service portal (Careers@Gov) and the
        # region's largest commercial board (Jobstreet, part of SEEK).
        "channels": ["jobstreet", "mycareersfuture", "careers_gov"],
        # "SG"/"Singapore" in a title says where, not what; CCP and CLT are scheme codes that some ads put in titles.
        "title_stopwords": ["singapore", "sg", "ccp", "clt"],
        # Workforce Singapore career conversion programmes (CCP), Career Trial (CLT), attach-and-train, GRIT.
        "schemes": ["CCP", "CLT", "attach_and_train", "GRIT"],
        "board_hosts": ["sg.jobstreet.com", "jobstreet.com", "mycareersfuture.gov.sg"],
        # Jobstreet (SEEK) and MyCareersFuture ads run 30 days at most.
        "platform_life": {"sg.jobstreet.com": 30, "jobstreet.com": 30, "mycareersfuture.gov.sg": 30},
        "site_names": {"sg.jobstreet.com": "Jobstreet", "jobstreet.com": "Jobstreet", "mycareersfuture.gov.sg": "MyCareersFuture"},
        "lang": "en-SG",
    },
}

# The neutral base the presets add to. Kept here, next to the presets, so the whole picture is in one place.
BASE = {
    "utc_offset_hours": 0,
    "board_hosts": ["linkedin.com", "indeed.com", "to.indeed.com"],
    # LinkedIn job posts expire after 180 days by default.
    "platform_life": {"linkedin.com": 180},
    "site_names": {"linkedin.com": "LinkedIn", "indeed.com": "Indeed"},
    "lang": "en",
}


def preset(region):
    """The preset for ``region`` (``None`` or ``""`` means no region: an empty preset). Unknown names are an error
    with the list of known ones, because a typo would otherwise switch nothing on without a word."""
    if not region:
        return {}
    if region not in PRESETS:
        raise SystemExit(f"profile: region {region!r} is not known; known regions: {sorted(PRESETS)} (or null)")
    return PRESETS[region]


def merged(region):
    """The base with the region's additions: lists joined (base first, no repeats), mappings merged, single values
    replaced. This is what every other module reads."""
    out = {k: (list(v) if isinstance(v, list) else dict(v) if isinstance(v, dict) else v) for k, v in BASE.items()}
    for k, v in preset(region).items():
        if isinstance(v, list):
            out[k] = out.get(k, []) + [x for x in v if x not in out.get(k, [])]
        elif isinstance(v, dict):
            out[k] = dict(out.get(k, {}), **v)
        else:
            out[k] = v
    for k in ("channels", "title_stopwords", "schemes"):
        out.setdefault(k, [])
    return out
