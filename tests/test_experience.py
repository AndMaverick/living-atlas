"""The chain view, the card and the estate view: what they show, and that nothing from a repository can break out of them."""
import os
import sys

import pytest
import re

from living_atlas import card as cardmod, chain as chainmod, portfolio as pf
from living_atlas.cli import main
from living_atlas.exposure import build, load_atlas

FIX = os.path.join(os.path.dirname(__file__), "fixtures")
AS_OF = "2026-12-01"


def _chain(names):
    atlas = load_atlas()
    return chainmod.build(build(names, atlas, AS_OF, placed=("US",)), atlas, AS_OF), atlas


def test_the_chain_names_the_company_that_stands_behind_several_providers():
    ch, _ = _chain(["OpenAI", "PostHog", "Sentry", "AWS"])
    assert ch.short == "Amazon reaches into 4 of your 4 providers"
    assert ch.lead.startswith(ch.short + ": it owns AWS;") and "documented hosts of" in ch.lead
    assert ch.parents[0] == "org:amazon.com-inc"
    assert "United States" in ch.reach and "not where your data is processed" in ch.reach


def test_a_minority_stake_is_not_called_ownership():
    ch, _ = _chain(["OpenAI", "GitHub", "Anthropic"])
    kinds = {(n, p): k for n, p, k, _ in ch.to_parent}
    assert "stake" in kinds[("OpenAI", "org:microsoft-corp")] and "owned" not in kinds[("OpenAI", "org:microsoft-corp")]
    assert "owned" in kinds[("GitHub", "org:microsoft-corp")]
    assert "it holds about" in ch.lead and "it owns GitHub" in ch.lead and "owns OpenAI" not in ch.lead


def test_a_provider_the_snapshot_cannot_back_is_drawn_hollow_not_guessed():
    from living_atlas.store import Atlas
    atlas = Atlas()
    ch = chainmod.build(build(["OpenAI"], atlas, AS_OF), atlas, AS_OF)
    assert ch.undocumented == ("OpenAI",)
    out = chainmod.svg(ch)
    assert "nothing documented" in out and 'class="node gap"' in out


def test_hovering_a_company_lights_its_providers_and_its_jurisdiction():
    ch, _ = _chain(["OpenAI", "PostHog", "Sentry", "AWS"])
    lit = chainmod._lit(ch)
    q0 = lit["q0"]
    assert {"p0", "p1", "p2", "p3", "q0"} <= q0 and any(k.startswith("j") for k in q0)


def test_the_page_has_exactly_one_fixed_script_and_no_outside_request(tmp_path, capsys):
    out = tmp_path / "r.html"
    assert main(["map", os.path.join(FIX, "ai_startup"), "--out", str(out)]) == 0
    page = out.read_text()
    assert page.count("<script") == 1 and "What your stack stands on" in page and "Your Sovereignty Card" in page
    assert not re.search(r'(src|href)="https?:', page) and "<link" not in page and "@import" not in page


@pytest.mark.skipif(sys.platform == "win32", reason="Windows does not allow these characters in a folder name")
def test_a_hostile_repository_name_cannot_inject_markup(tmp_path):
    evil = tmp_path / '"><script>alert(1)</script>'
    os.makedirs(evil)
    (evil / "a.py").write_text('import requests\nrequests.post("https://api.openai.com/v1/chat/completions")\n')
    atlas = load_atlas()
    r = pf.read_repo(str(evil), atlas, AS_OF)
    page = pf.render([r], str(tmp_path), "credit", AS_OF)
    assert "<script>alert(1)</script>" not in page
    svg = cardmod.render(r.name, r.headline, r.fp, "credit", r.chain.lead, r.chain)
    assert "<script" not in svg and "alert(1)</script>" not in svg


def test_the_card_draws_an_unscorable_axis_open_and_never_as_zero(tmp_path):
    atlas = load_atlas()
    r = pf.read_repo(os.path.join(FIX, "ai_startup"), atlas, AS_OF)
    svg = cardmod.render(r.name, r.headline, r.fp, "AndMaverick Living Atlas, snapshot x, signature verified (k).", r.chain.lead, r.chain)
    assert "not scorable" in svg and 'stroke-dasharray="3 3"' in svg
    assert svg.startswith("<svg") and "<script" not in svg and "http" not in svg.replace("http://www.w3.org/2000/svg", "")


def test_the_estate_view_joins_repositories_and_counts_honestly(tmp_path, capsys):
    out = tmp_path / "e.html"
    assert main(["portfolio", FIX, "--out", str(out)]) == 0
    page = out.read_text()
    assert "Companies behind your estate" in page and "4 repositories" in page and "of 4</span>" in page
    assert "snapshot" in page and "<script" not in page
    assert main(["portfolio", str(tmp_path), "--out", str(tmp_path / "x.html")]) == 2


def test_card_and_portfolio_refuse_a_missing_folder(capsys):
    assert main(["card", "/no/such/folder"]) == 2
    assert main(["portfolio", "/no/such/folder"]) == 2
