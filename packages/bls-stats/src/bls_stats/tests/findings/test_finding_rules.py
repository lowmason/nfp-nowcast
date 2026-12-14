"""The rule registry (BLS Req 15; merge stage S2.1): Req 15's table, as data."""

import pytest
from bls_stats.findings.rules import BLOCK_EFFECTS, RULES, SEVERITIES, STAGES, rule


def test_the_registry_is_req_15s_thirty_two_rows() -> None:
    assert len(RULES) == 32
    assert len({r.id for r in RULES}) == 32
    severities = [r.severity for r in RULES]
    assert (severities.count("block"), severities.count("warn")) == (17, 15)


def test_every_rule_has_a_severity_stages_owners_and_text() -> None:
    for r in RULES:
        assert r.severity in SEVERITIES, r.id
        assert r.stages and set(r.stages) <= set(STAGES), r.id
        assert r.owners and r.text, r.id


def test_every_stage_with_a_block_rule_has_its_effect() -> None:
    blocking = {stage for r in RULES if r.severity == "block" for stage in r.stages}
    assert blocking == set(BLOCK_EFFECTS)


def test_stage_s2_1s_two_rules() -> None:
    vocabulary = rule("closed_vocabulary")
    assert (vocabulary.severity, vocabulary.stages) == ("block", ("native commit", "CES write"))
    own_code = rule("unknown_qcew_own_code")
    assert (own_code.severity, own_code.stages, own_code.owners) == (
        "warn",
        ("native commit",),
        (4,),
    )


def test_n1_reads_as_p1_amends_it() -> None:
    assert rule("n1_knowledge_time_source").text.endswith("(seed and archive events)")


def test_an_unknown_rule_id_is_refused() -> None:
    with pytest.raises(KeyError, match="no rule 'nope'"):
        rule("nope")
