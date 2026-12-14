"""Tests for QCEW aggregation logic, moved from nfp_lookups (A3)."""


class TestAggregation:
    """Tests for QCEW aggregation logic."""

    def test_aggregate_to_hierarchy_basic(self):
        """aggregate_to_hierarchy produces sector, supersector, domain rows."""
        from datetime import date

        import polars as pl
        from nfp_ingest.qcew import aggregate_to_hierarchy

        rows = []
        for month in range(1, 4):
            for sector in ['52', '53']:
                rows.append({
                    'industry_code': sector,
                    'ref_date': date(2023, month, 1),
                    'employment': 100000,
                    'qtr': 1,
                    'geographic_type': 'national',
                    'geographic_code': 'US',
                })

        df = pl.DataFrame(rows)
        result = aggregate_to_hierarchy(df)

        levels = set(result['industry_level'].unique().to_list())
        assert levels == {'sector', 'supersector', 'domain'}

    def test_supersector_sums_components(self):
        """Supersector employment equals sum of component sector employment."""
        from datetime import date

        import polars as pl
        from nfp_ingest.qcew import aggregate_to_hierarchy

        d = date(2023, 1, 1)
        rows = [
            {'industry_code': '52', 'ref_date': d, 'employment': 100,
             'qtr': 1, 'geographic_type': 'national', 'geographic_code': 'US'},
            {'industry_code': '53', 'ref_date': d, 'employment': 50,
             'qtr': 1, 'geographic_type': 'national', 'geographic_code': 'US'},
        ]
        result = aggregate_to_hierarchy(pl.DataFrame(rows))

        ss55 = result.filter(
            (pl.col('industry_code') == '55')
            & (pl.col('industry_level') == 'supersector')
        )
        assert len(ss55) == 1
        assert ss55['employment'][0] == 150

    def test_domain_private_excludes_govt(self):
        """Domain 05 (Total Private) excludes government employment."""
        from datetime import date

        import polars as pl
        from nfp_ingest.qcew import aggregate_to_hierarchy

        d = date(2023, 1, 1)
        rows = [
            {'industry_code': '51', 'ref_date': d, 'employment': 300,
             'qtr': 1, 'geographic_type': 'national', 'geographic_code': 'US'},
            {'industry_code': '91', 'ref_date': d, 'employment': 100,
             'qtr': 1, 'geographic_type': 'national', 'geographic_code': 'US'},
        ]
        result = aggregate_to_hierarchy(pl.DataFrame(rows))

        d05 = result.filter(
            (pl.col('industry_code') == '05')
            & (pl.col('industry_level') == 'domain')
        )
        d00 = result.filter(
            (pl.col('industry_code') == '00')
            & (pl.col('industry_level') == 'domain')
        )
        assert d05['employment'][0] == 300
        assert d00['employment'][0] == 400

    def test_build_growth_panel_schema(self):
        """_build_growth_panel produces PANEL_SCHEMA-conforming output."""
        from datetime import date

        import polars as pl
        from nfp_ingest.qcew import _build_growth_panel, aggregate_to_hierarchy
        from nfp_lookups.schemas import PANEL_SCHEMA

        rows = []
        for month in range(1, 7):
            rows.append({
                'industry_code': '51', 'ref_date': date(2023, month, 1),
                'employment': 100000 + month * 1000,
                'qtr': (month - 1) // 3 + 1,
                'geographic_type': 'national', 'geographic_code': 'US',
            })

        all_levels = aggregate_to_hierarchy(pl.DataFrame(rows))
        panel = _build_growth_panel(all_levels)

        assert set(panel.columns) == set(PANEL_SCHEMA.keys())
        for col, dtype in PANEL_SCHEMA.items():
            assert panel.schema[col] == dtype, f'{col}: {panel.schema[col]} != {dtype}'

    def test_government_extraction(self):
        """_extract_government_employment maps ownership to CES sectors."""
        import polars as pl
        from nfp_ingest.qcew import _extract_government_employment

        raw = pl.DataFrame({
            'own_code': ['1', '2', '3', '5'],
            'industry_code': ['10', '10', '10', '10'],
            'year': [2023, 2023, 2023, 2023],
            'qtr': [1, 1, 1, 1],
            'month1_emplvl': [100, 200, 400, 9999],
            'month2_emplvl': [101, 201, 401, 9999],
            'month3_emplvl': [102, 202, 402, 9999],
            'geographic_type': ['national'] * 4,
            'geographic_code': ['US'] * 4,
        })
        result = _extract_government_employment(raw)

        codes = sorted(result['industry_code'].unique().to_list())
        assert codes == ['91', '92', '93']
        assert len(result) == 9  # 3 ownership × 3 months
