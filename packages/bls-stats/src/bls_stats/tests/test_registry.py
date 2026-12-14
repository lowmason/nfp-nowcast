from bls_stats.registry import REGISTRY, SERIES_LAYOUTS, Frequency, RefDateRule

EXPECTED_LAYOUT_LEN = {"CE": 13, "BD": 28, "JT": 21}


def test_four_programs() -> None:  # Req 1
    assert set(REGISTRY) == {"ces", "jolts", "bed", "qcew"}


def test_layout_widths_sum_to_documented_totals() -> None:
    assert set(SERIES_LAYOUTS) == set(EXPECTED_LAYOUT_LEN)  # Req 2: no dropped layout
    for prefix, total in EXPECTED_LAYOUT_LEN.items():
        widths = sum(w for _, w in SERIES_LAYOUTS[prefix])
        assert widths == total, prefix


def test_periodic_programs_have_feeds_and_archives() -> None:
    for spec in REGISTRY.values():
        assert spec.feed_url.startswith("https://www.bls.gov/feed/")
        assert spec.archive_url


def test_unit_columns() -> None:  # ARCH §4.3
    assert REGISTRY["ces"].unit_columns == ("series_id",)
    assert REGISTRY["qcew"].unit_columns == (
        "area_fips",
        "own_code",
        "industry_code",
        "agglvl_code",
        "size_code",
    )


def test_frequencies() -> None:
    assert REGISTRY["qcew"].frequency == Frequency.QUARTERLY
    assert set(Frequency) == {Frequency.MONTHLY, Frequency.QUARTERLY}  # Req 2
    assert set(RefDateRule) == {
        RefDateRule.DAY_12,
        RefDateRule.LAST_BUSINESS_DAY,
        RefDateRule.QUARTER_END_12,
    }
