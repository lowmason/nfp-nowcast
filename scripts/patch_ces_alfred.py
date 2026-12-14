# scripts/patch_ces_alfred.py
"""One-shot ALFRED CES frontier patch.

Dry-run (default) reports what would be appended, reading the legacy store bridge unless
--store names another store. --apply writes, and only to the store --store names: the bridge
is frozen, so it is never a default target (plan 21's final review, #9). Never writes ./data.

    uv run python scripts/patch_ces_alfred.py --through 2026-06-12            # dry-run, the bridge (read-only)
    uv run python scripts/patch_ces_alfred.py --apply --store /path/to/scratch-store
"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from upath import UPath

from dotenv import load_dotenv

load_dotenv(".env")  # noqa: E402

from nfp_ingest.capture import capture_ces_alfred_window  # noqa: E402
from nfp_lookups.paths import legacy_store_path  # noqa: E402


def _store(uri: str | None) -> Path | UPath:
    """Resolve --store to a Path/UPath; a dry run defaults to the legacy store bridge."""
    if uri is None:
        return legacy_store_path()
    if uri.startswith(("s3://", "s3a://")):
        from upath import UPath

        return UPath(uri)
    return Path(uri)


def main() -> None:
    """Parse args and run the ALFRED CES frontier patch (dry-run unless --apply)."""
    p = argparse.ArgumentParser(description="ALFRED CES frontier patch")
    p.add_argument("--through", type=date.fromisoformat, default=date.today(),
                   help="Upper bound on vintage_date (YYYY-MM-DD); default today.")
    p.add_argument("--store", default=None,
                   help="Store URI/path; required with --apply (a dry run defaults to the "
                        "legacy store bridge).")
    p.add_argument("--apply", action="store_true", help="Write (default: dry-run).")
    args = p.parse_args()
    if args.apply and args.store is None:
        p.error("--apply writes the store: name it with --store (the legacy bridge is frozen)")

    res = capture_ces_alfred_window(
        through=args.through, store_path=_store(args.store), dry_run=not args.apply
    )
    if args.apply:
        print(f"[APPLIED] appended={res.appended} skipped={res.skipped} corrected={len(res.corrected)}")
    else:
        print(
            f"[DRY-RUN] would_append={res.would_append} already_present={res.skipped} "
            f"corrected={len(res.corrected)}"
        )
    for c in res.corrected:
        print(f"  CORRECTED ref={c.ref_date} code={c.industry_code} rev={c.revision} "
              f"stored={c.stored_employment} incoming={c.incoming_employment}")


if __name__ == "__main__":
    main()
