"""Retention TTL cleanup for run artifacts, screenshots and case history."""

from __future__ import annotations

import logging
import shutil
import time
from datetime import UTC, datetime

from sqlalchemy import delete

from .config import get_settings
from .db import get_session
from .models import CaseRunHistory

log = logging.getLogger("zentriq.retention")

ARTIFACT_TTL_FILES = {
    "review.json",
    "test_selection.json",
    "visual_diff.png",
    "fix.patch",
    "audit.json",
}


def _older_than(path, cutoff: float) -> bool:  # noqa: ANN001
    try:
        return path.stat().st_mtime < cutoff
    except OSError:
        return False


async def run_retention_cleanup(
    *,
    artifact_days: int | None = None,
    history_days: int | None = None,
) -> dict:
    """Delete artifacts and case_run_history older than the configured TTL.

    Screenshots, selection JSON and old run directories are removed from the
    artifact volume, while the Run/plan rows stay queryable in Postgres.
    """
    settings = get_settings()
    a_days = max(1, int(artifact_days if artifact_days is not None else settings.zentriq_artifact_retention_days))
    h_days = max(1, int(history_days if history_days is not None else settings.zentriq_history_retention_days))
    now = time.time()
    a_cutoff = now - a_days * 86400
    h_cutoff = now - h_days * 86400
    runs_dir = settings.runs_dir
    deleted_files = 0
    deleted_dirs = 0
    recent_kept = 0

    if runs_dir.exists():
        for entry in list(runs_dir.iterdir()):
            if entry.is_file():
                # Zip bundles older than the retention window.
                if _older_than(entry, a_cutoff):
                    try:
                        entry.unlink()
                        deleted_files += 1
                    except OSError:
                        pass
                continue
            if not entry.is_dir():
                continue
            if _older_than(entry, a_cutoff):
                try:
                    shutil.rmtree(entry)
                    deleted_dirs += 1
                except OSError as exc:  # noqa: BLE001
                    log.warning("retention could not remove %s: %s", entry, exc)
                continue
            recent_kept += 1
            shots = entry / "screenshots"
            if shots.is_dir():
                for shot in shots.rglob("*"):
                    if shot.is_file() and _older_than(shot, a_cutoff):
                        try:
                            shot.unlink()
                            deleted_files += 1
                        except OSError:
                            pass
            for name in ARTIFACT_TTL_FILES:
                for path in entry.rglob(name):
                    if path.is_file() and _older_than(path, a_cutoff):
                        try:
                            path.unlink()
                            deleted_files += 1
                        except OSError:
                            pass

    deleted_history = 0
    try:
        async with get_session() as session:
            result = await session.execute(
                delete(CaseRunHistory).where(
                    CaseRunHistory.created_at < datetime.fromtimestamp(h_cutoff, tz=UTC)
                )
            )
            deleted_history = int(result.rowcount or 0)
            await session.commit()
    except Exception as exc:  # noqa: BLE001 - cleanup must never crash a worker
        log.warning("retention history cleanup skipped: %s", exc)

    return {
        "ran_at": datetime.now(UTC).isoformat(),
        "artifact_retention_days": a_days,
        "history_retention_days": h_days,
        "cutoff_artifact": datetime.fromtimestamp(a_cutoff, tz=UTC).isoformat(),
        "cutoff_history": datetime.fromtimestamp(h_cutoff, tz=UTC).isoformat(),
        "deleted_files": deleted_files,
        "deleted_run_dirs": deleted_dirs,
        "deleted_history_rows": deleted_history,
        "recent_run_dirs_kept": recent_kept,
    }


def retention_loop_interval() -> float:
    return max(60.0, float(get_settings().zentriq_retention_interval_sec))
