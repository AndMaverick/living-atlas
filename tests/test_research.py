"""Dossiers, research coverage kept apart from architecture, provider convergence, and the source review tool."""
import json
import os
import sys
from types import SimpleNamespace

import pytest

from living_atlas import dossier as dz
from living_atlas.cli import main
from living_atlas.exposure import _convergence, build, describe, load_atlas

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import review  # noqa: E402


def _write(tmp_path, **over):
    d = {"provider": "X", "org": "org:x", "category": "payments", "researched": "2026-12-01",
         "relationships": {"ownership": {"state": "gap", "reason": "not yet sourced"}}, "unresolved": []}
    d.update(over)
    (tmp_path / "x.json").write_text(json.dumps(d))
    return str(tmp_path)


def test_shipped_dossiers_load_and_name_real_relationships():
    loaded = dz.load()
    assert len(loaded) >= 17
    assert all(set(r for r, _, _ in d.states) <= set(dz.RELS) for d in loaded.values())


def test_a_dossier_cannot_claim_documented_by_hand(tmp_path):
    with pytest.raises(ValueError, match="documented comes from claims"):
        dz.load(_write(tmp_path, relationships={"ownership": {"state": "documented", "reason": "trust me"}}))


def test_a_dossier_needs_a_reason_and_known_keys(tmp_path):
    with pytest.raises(ValueError, match="needs a reason"):
        dz.load(_write(tmp_path, relationships={"ownership": {"state": "gap", "reason": " "}}))
    with pytest.raises(ValueError, match="unknown relationship"):
        dz.load(_write(tmp_path, relationships={"vibes": {"state": "gap", "reason": "x"}}))
    with pytest.raises(ValueError, match="unknown key"):
        dz.load(_write(tmp_path, score=90))


def test_states_come_from_claims_then_the_dossier_then_unresearched():
    atlas = load_atlas()
    loaded = dz.load()
    st = dz.states(atlas, "org:openai-group-pbc", "2026-12-01", loaded.get("org:openai-group-pbc"))
    assert st["ownership"][0] == "documented"
    nobody = dz.states(atlas, "org:nobody", "2026-12-01")
    assert {s for s, _ in nobody.values()} == {"unresearched"}


def test_unresearched_vendors_do_not_lower_the_architecture_score(tmp_path, capsys):
    # PostHog and Segment are in the Atlas; a made-up host is not. The score must rest on researched providers only.
    (tmp_path / "a.py").write_text('import requests\nrequests.post("https://eu.i.posthog.com/capture", json={})\n')
    main(["fingerprint", str(tmp_path), "--as-of", "2026-12-01", "--json"])
    base = {d["name"]: d["score"] for d in json.loads(capsys.readouterr().out)["dimensions"]}
    (tmp_path / "b.py").write_text('import requests\nrequests.post("https://api.never-researched-vendor.example/v1", json={})\n')
    main(["fingerprint", str(tmp_path), "--as-of", "2026-12-01", "--json"])
    more = json.loads(capsys.readouterr().out)
    assert {d["name"]: d["score"] for d in more["dimensions"]}["Ownership transparency"] == base["Ownership transparency"]
    assert more["research_coverage"]


def test_coverage_is_reported_beside_the_scores(tmp_path, capsys):
    (tmp_path / "a.py").write_text('import requests\nrequests.post("https://eu.i.posthog.com/capture", json={})\n')
    main(["fingerprint", str(tmp_path), "--as-of", "2026-12-01"])
    out = capsys.readouterr().out
    assert "providers with a dossier" in out and "relationships documented" in out


def _vendor(name, *parent_sets):
    return SimpleNamespace(name=name, hosts=tuple(SimpleNamespace(parents=tuple(p)) for p in parent_sets))


def test_convergence_finds_the_parent_every_provider_in_a_role_shares():
    vs = [_vendor("A", ["org:amazon"], ["org:google"]), _vendor("B", ["org:amazon"])]
    cats = {"A": "model_api", "B": "model_api"}
    assert _convergence(vs, cats) == (("model_api", ("A", "B"), ("org:amazon",)),)


def test_convergence_is_silent_without_a_shared_parent_or_a_shared_role():
    assert _convergence([_vendor("A", ["org:amazon"]), _vendor("B", ["org:google"])], {"A": "model_api", "B": "model_api"}) == ()
    assert _convergence([_vendor("A", ["org:amazon"]), _vendor("B", ["org:amazon"])], {"A": "model_api", "B": "vector_db"}) == ()
    assert _convergence([_vendor("A", ["org:amazon"])], {"A": "model_api"}) == ()


def test_two_real_model_providers_converge_on_the_hyperscalers():
    exp = build(["OpenAI", "Anthropic"], load_atlas(), "2026-12-01", categories={"OpenAI": "model_api", "Anthropic": "model_api"})
    assert exp.convergence and exp.convergence[0][0] == "model_api"
    text = " ".join(describe(exp))
    assert "Different model providers (Anthropic and OpenAI) both document" in text and "does not diversify" in text


def test_review_lists_nothing_on_the_day_of_retrieval_and_something_a_year_later():
    assert review.due(__import__("datetime").date(2026, 12, 1)) == []
    later = review.due(__import__("datetime").date(2027, 12, 1))
    assert later and any(row[5] for row in later)


def test_review_check_reports_only_the_claims_whose_words_vanished():
    text = open(os.path.join(review.ba.SRC, "posthog_terms.txt"), encoding="utf-8").read().split("\n---\n", 1)[1]
    assert review.check("posthog_terms", text)["broken"] == []
    changed = review.check("posthog_terms", text.replace("California", "Nevada"))
    assert len(changed["broken"]) == 1 and "State of California" in changed["broken"][0][1][0]
    with pytest.raises(SystemExit):
        review.check("not_an_extract", text)


def test_a_host_the_customer_picks_does_not_count_as_the_providers_dependency():
    chosen = SimpleNamespace(parents=("org:amazon",), chosen=True)
    fixed = SimpleNamespace(parents=("org:amazon",), chosen=False)
    vs = [SimpleNamespace(name="A", hosts=(chosen,)), SimpleNamespace(name="B", hosts=(fixed,))]
    assert _convergence(vs, {"A": "vector_db", "B": "vector_db"}) == ()


def test_two_real_vector_databases_are_not_called_converged_when_one_leaves_hosting_to_the_customer():
    exp = build(["Weaviate", "Zilliz"], load_atlas(), "2026-12-01", categories={"Weaviate": "vector_db", "Zilliz": "vector_db"})
    assert exp.convergence == ()
    assert any("a cloud its customers can choose" in l for l in describe(exp))


def test_archive_grades_quotes_against_a_primary_document(tmp_path, monkeypatch):
    import archive
    page = tmp_path / "p.html"
    page.write_text("<html><script>x</script><body>The laws of the State of <b>California</b>, United States, where PostHog is based.</body></html>")
    monkeypatch.setattr(archive.ba, "SRC", str(tmp_path / "src"))
    os.makedirs(tmp_path / "src")
    prov = {"posthog_terms.txt": {"url": page.as_uri(), "retrieved_at": "2026-12-01T00:00:00Z"}}
    (tmp_path / "src" / "PROVENANCE.json").write_text(json.dumps(prov))
    r = archive.archive("posthog_terms", fetch=lambda u: page.read_bytes())
    grades = {g for _, qs in r["claims"] for _, g in qs}
    assert grades <= {"exact", "cells", "missing"} and (tmp_path / "src" / "posthog_terms.page").exists()
    assert archive.grade("a | b", "a then b") == "cells" and archive.grade("zzz", "a then b") == "missing"


def test_dispatch_analysis_counts_only_documented_providers():
    import dispatch_analysis as da
    res = da.analyse("2026-12-01")
    assert res["providers"] == 40 and res["snapshot"].startswith("2026-12-01-")
    model = res["diversification"]["model"]
    assert model["documented"] + len(model["undocumented"]) == model["providers"]
    assert not any(j.startswith("jur:") for j in res["jurisdictions"]["outside_us"])


def test_every_mapped_provider_points_at_an_organization_the_targets_know():
    from living_atlas.exposure import VENDOR_ORG
    targets = {t["org"] for t in json.load(open(os.path.join(os.path.dirname(dz.__file__), "data", "atlas", "targets.json")))["targets"]}
    atlas_orgs = {c.subject for c in load_atlas().all_claims()} | {c.object for c in load_atlas().all_claims()}
    unknown = {v: o for v, o in VENDOR_ORG.items() if o not in targets and o not in atlas_orgs}
    assert not unknown, unknown


def test_observing_a_source_appends_history_and_resets_the_review_clock(tmp_path, monkeypatch):
    from datetime import date
    monkeypatch.setattr(review, "OBSERVATIONS", str(tmp_path / "OBS.jsonl"))
    text = open(os.path.join(review.ba.SRC, "posthog_terms.txt"), encoding="utf-8").read().split("\n---\n", 1)[1]
    a = review.observe("posthog_terms", text, "2027-06-01T00:00:00Z")
    b = review.observe("posthog_terms", text.replace("California", "Nevada"), "2027-06-02T00:00:00Z")
    assert a["broken"] == [] and len(b["broken"]) == 1
    assert len(open(tmp_path / "OBS.jsonl").read().splitlines()) == 2
    names = {r[0] for r in review.due(date(2027, 8, 1))}
    assert "posthog_terms" not in names  # read again in June, so not due in August


def test_the_package_imports_nothing_that_can_reach_the_network():
    import re
    root = os.path.dirname(dz.__file__)
    banned = re.compile(r"^\s*(import|from)\s+(urllib|socket|requests|http|subprocess|ssl|ftplib|smtplib|telnetlib)\b", re.M)
    hits = [f for f in os.listdir(root) if f.endswith(".py") and banned.search(open(os.path.join(root, f), encoding="utf-8").read())]
    assert hits == []


# --- scheduled source review -------------------------------------------------------------------------

import scheduled_review as sr  # noqa: E402


def test_the_scheduled_review_will_not_run_without_a_contact(tmp_path):
    with pytest.raises(SystemExit, match="RESEARCH_CONTACT"):
        sr.run(__import__("datetime").date(2026, 12, 1), "  ", log=str(tmp_path / "log"))


def test_the_scheduled_review_archives_logs_and_survives_a_dead_site(tmp_path, monkeypatch):
    import datetime
    import archive as ar
    monkeypatch.setattr(ar.ba, "SRC", str(tmp_path))
    prov = json.load(open(os.path.join(os.path.dirname(__file__), "..", "living_atlas", "data", "atlas", "sources", "PROVENANCE.json")))
    names = sorted(prov)[:2]
    (tmp_path / "PROVENANCE.json").write_text(json.dumps({n: prov[n] for n in names}))
    calls, agents = [], []

    def fetch(url):
        calls.append(url)
        if len(calls) == 2:
            raise OSError("host unreachable")
        return b"<html><body>nothing relevant here</body></html>"

    real = ar.archive

    def spy(n, fetch=None, user_agent=""):
        agents.append(user_agent)
        return real(n, fetch=fetch, user_agent=user_agent)

    monkeypatch.setattr(sr.ar, "archive", spy)
    log = str(tmp_path / "ARCHIVE_LOG.jsonl")
    rows = sr.run(datetime.date(2026, 12, 1), "a research contact", fetch=fetch, pause=0, log=log)
    assert len(rows) == 2 and sum("error" in r for r in rows) == 1
    assert all("a research contact" in a for a in agents)
    lines = [json.loads(x) for x in open(log)]
    assert [r["extract"] for r in lines] == [n[:-4] for n in names]
    ok = next(r for r in lines if "error" not in r)
    assert ok["page_sha256"] and (tmp_path / (ok["extract"] + ".page")).exists()
    assert ok["extract"] not in sr.targets(datetime.date(2026, 12, 2))     # archived and not due, so not fetched again


def test_archive_reads_text_out_of_a_pdf():
    import archive as ar
    body = b"BT /F1 12 Tf 72 720 Td (Amazon Web Services, Inc. Delaware) Tj ET"
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(body) + body + b"\nendstream", b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    x = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offs)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, x)
    assert ar.grade("Amazon Web Services, Inc. Delaware", ar.to_text(out)) == "exact"
    assert ar.to_text(b"%PDF-1.4 not really a pdf") == ""


def test_reassessment_record_covers_every_claim_with_a_known_grade():
    import json
    import os
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    rec = json.load(open(os.path.join(root, "docs", "findings", "evidence-reassessment-2026-12-01.json"), encoding="utf-8"))
    believed = [json.loads(l) for l in open(os.path.join(root, "living_atlas", "data", "atlas", "claims.jsonl"), encoding="utf-8")]
    assert len(rec["claims"]) == len(believed)
    keys = {(c["subject"], c["predicate"], c["object"], c["valid_from"]) for c in believed}
    assert {(r["s"], r["p"], r["o"], r["vf"]) for r in rec["claims"]} == keys
    for r in rec["claims"]:
        assert r["grade"] in {"A", "B", "C", "D", "U", "S"}
        if r["grade"] in {"C", "D", "U"}:
            assert r.get("note") or r["tier"] == "independent_reporting"
