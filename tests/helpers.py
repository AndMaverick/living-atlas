"""Synthetic fixtures only. No real provider appears in any test."""
import random

from living_atlas import Atlas, Claim, Source

H = "a" * 64


def src(day="2026-01-01", n=0):
    return Source(f"https://example.invalid/page-{n}", f"{day}T00:00:00Z", format(n, "x").rjust(64, "0"))


def claim(subject, predicate, obj, valid_from, recorded="2026-01-02", valid_to=None, status="verified", n=0, **kw):
    return Claim(subject=subject, predicate=predicate, object=obj, valid_from=valid_from,
                 valid_to=valid_to, recorded_at=recorded + "T12:00:00Z", status=status,
                 sources=(src(recorded, n),), **kw)


ORGS = [f"org:co{i}" for i in range(6)]
REGIONS = [f"region:r{i}" for i in range(4)]
SERVICES = [f"service:s{i}" for i in range(3)]
JURS = ["jur:AE", "jur:US", "jur:DE", "jur:SG"]


def random_atlas(seed, size=60):
    rng = random.Random(seed)
    atlas = Atlas()
    pool = []
    for n in range(size):
        kind = rng.choice(["owns", "domiciled_in", "operates", "sits_in", "processes_in", "subprocessor_of"])
        a, b = {
            "owns": (ORGS, ORGS), "domiciled_in": (ORGS, JURS), "operates": (ORGS, REGIONS),
            "sits_in": (REGIONS, JURS), "processes_in": (SERVICES, REGIONS), "subprocessor_of": (ORGS, ORGS),
        }[kind]
        s, o = rng.choice(a), rng.choice(b)
        if kind in ("owns", "subprocessor_of") and s == o:
            continue
        year = rng.choice([2023, 2024, 2025, 2026])
        vf = f"{year}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
        vt = None
        if rng.random() < 0.4:
            y2 = year + rng.randint(0, 2)
            vt = f"{y2}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
            if vt <= vf:
                vt = None
        rec = f"{rng.choice([2025, 2026])}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
        status = rng.choice(["verified", "verified", "reported", "disputed"])
        extra = {"attrs": (("share", rng.choice([0.2, 0.51, 1.0])),)} if kind == "owns" else {}
        try:
            c = atlas.add(claim(s, kind, o, vf, rec, vt, status, n, **extra))
        except ValueError:
            continue
        pool.append(c)
    for c in rng.sample(pool, k=min(len(pool) // 5, len(pool))):
        day = c.recorded_at[:10]
        y, m, d = int(day[:4]), int(day[5:7]), int(day[8:])
        later = f"{y + rng.randint(0, 1)}-{min(12, m + rng.randint(0, 3)):02d}-{d:02d}T13:00:00Z"
        if later >= c.recorded_at:
            atlas.supersede(c.id, later, "synthetic correction")
    return atlas


def probes(seed, count=40):
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        v = f"{rng.choice([2023, 2024, 2025, 2026, 2027])}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
        k = rng.choice([None, f"{rng.choice([2025, 2026, 2027])}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"])
        out.append((v, k, rng.choice(["disputed", "inferred", "reported", "verified"])))
    return out
