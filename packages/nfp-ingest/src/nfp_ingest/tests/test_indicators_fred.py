"""Tests for the indicator store (read_indicator, download_indicators), moved from nfp_download (A3)."""

from __future__ import annotations

from datetime import date
from unittest.mock import patch

import httpx
import polars as pl


class TestReadIndicator:
    """Test read_indicator with temp parquet files."""

    def test_reads_existing_parquet(self, tmp_path):
        from nfp_ingest.indicators import read_indicator

        df = pl.DataFrame({
            "ref_date": [date(2024, 1, 1), date(2024, 2, 1)],
            "value": [100.0, 101.0],
        })
        (tmp_path / "claims.parquet").parent.mkdir(parents=True, exist_ok=True)
        df.write_parquet(tmp_path / "claims.parquet")

        result = read_indicator("claims", store_dir=tmp_path)
        assert result is not None
        assert len(result) == 2
        assert set(result.columns) == {"ref_date", "value"}

    def test_missing_file_returns_none(self, tmp_path):
        from nfp_ingest.indicators import read_indicator

        result = read_indicator("nonexistent", store_dir=tmp_path)
        assert result is None


class TestDownloadIndicators:
    """Test download_indicators with mocked FRED client."""

    @patch("nfp_ingest.indicators.fetch_fred_series")
    def test_writes_parquet_files(self, mock_fetch, tmp_path):
        from nfp_ingest.indicators import download_indicators

        mock_fetch.return_value = pl.DataFrame({
            "ref_date": [date(2024, 1, 1), date(2024, 2, 1)],
            "value": [100.0, 101.0],
        })

        results = download_indicators(store_dir=tmp_path, api_key="fake")

        assert len(results) == 2
        for spec_name in ("claims", "jolts"):
            assert results[spec_name] == 2
            assert (tmp_path / f"{spec_name}.parquet").exists()

    @patch("nfp_ingest.indicators.fetch_fred_series")
    def test_handles_download_failure(self, mock_fetch, tmp_path):
        from nfp_ingest.indicators import download_indicators

        mock_fetch.side_effect = httpx.ConnectError("API down")

        results = download_indicators(store_dir=tmp_path, api_key="fake")

        for name in results:
            assert results[name] == 0
