"""Consumer CLI (nfp-vintages): model-data snapshots, legacy-store status, FRED indicators.

Usage::

    nfp-vintages snapshot --as-of T [--grid-end E]   # hash-pinned ModelData (day-12)
    nfp-vintages status [--as-of T] [--store URI]    # legacy-store coverage + uncaptured alarm
    nfp-vintages indicators                          # refresh the FRED indicator store

Forward capture belongs to the producer (``bls-stats ingest`` and ``sweep``;
``specs/bls-stats-merge.md`` M3): ``update`` and ``watch`` were removed in stage S0.
Until stage S5 every command reads the read-only legacy store bridge,
``NFP_LEGACY_STORE_URI`` (M12). Exit codes: 0 on success, 2 on a usage error, 1 on any
other failure.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import typer
from dotenv import load_dotenv

app = typer.Typer(
    help="Consumer CLI (nfp-vintages): snapshots, legacy-store status, indicators.",
    no_args_is_help=True,
)


@app.callback()
def main() -> None:
    """Load the repository-root ``.env`` once, before any command resolves a store path."""
    from nfp_lookups.paths import dotenv_path

    load_dotenv(dotenv_path())


def _run_snapshot(as_of: date, grid_end: date | None = None) -> None:
    """Write hash-pinned ModelData snapshot(s); plain helper (no Typer types)."""
    from nfp_ingest.snapshots import snapshot_model_data

    if as_of.day != 12:
        raise ValueError("--as-of must fall on the 12th (day-12 convention)")

    if grid_end is None:
        dates = [as_of]
    else:
        dates = []
        y, m = as_of.year, as_of.month
        while date(y, m, 12) <= grid_end:
            dates.append(date(y, m, 12))
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)

    for d in dates:
        path, digest = snapshot_model_data(d)
        print(f"  {d}: {path} (hash {digest[:12]})")


@app.command()
def status(
    as_of: str | None = typer.Option(
        None, "--as-of", help="Knowability cutoff for the UNCAPTURED alarm (YYYY-MM-DD)."
    ),
    store: str | None = typer.Option(
        None, "--store", help="Override the store URI/path (default: the legacy store bridge, NFP_LEGACY_STORE_URI)."
    ),
) -> None:
    """Read-only legacy-store coverage + 'what's uncaptured' report (spec §8)."""
    from datetime import date as _date

    from nfp_lookups.paths import legacy_store_path

    from nfp_vintages.store_status import compute_status, format_status

    if store is not None:
        if store.startswith(("s3://", "s3a://")):
            from upath import UPath

            store_path = UPath(store)
        else:
            store_path = Path(store)
    else:
        store_path = legacy_store_path()

    as_of_date = _date.fromisoformat(as_of) if as_of is not None else None
    report = compute_status(store_path, as_of=as_of_date)
    print(format_status(report))


@app.command()
def snapshot(
    as_of: str = typer.Option(..., "--as-of", help="Knowledge cutoff, YYYY-MM-DD (day-12)."),
    grid_end: str | None = typer.Option(
        None, "--grid-end", help="If set, snapshot every month's 12th from --as-of through here."
    ),
) -> None:
    """Write hash-pinned ModelData snapshot(s) for the given as-of date(s)."""
    from datetime import date as _date

    end = _date.fromisoformat(grid_end) if grid_end is not None else None
    try:
        _run_snapshot(_date.fromisoformat(as_of), end)
    except ValueError as exc:
        raise typer.BadParameter(str(exc), param_hint="--as-of") from exc


@app.command()
def indicators() -> None:
    """Refresh the FRED indicator store under NFP_DATA_URI.

    The consumer's only write of source data outside the store (M3); it replaces the
    former ``--only indicators`` option of the removed capture command.
    """
    from nfp_ingest.indicators import download_indicators

    results = download_indicators()
    total = sum(results.values()) if results else 0
    print(f"  Indicators: {total} rows across {len(results or {})} series")


if __name__ == '__main__':
    app()
