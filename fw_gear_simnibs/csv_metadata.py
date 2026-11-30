"""Parse the SimNIBS result CSVs and stage them as analysis metadata.

Example of what lands on ``analysis.info`` when fs_ef.csv was missing or
malformed. Its section is staged as ``{}``, and Flywheel drops empty dicts when
it applies the metadata, so the ``fs_ef`` key is absent::

    simnibs:
      ef_summary:
        montage1: {current_a: 0.002, ebrain_per_i: 0.11}
"""

from __future__ import annotations

import csv
import logging
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Optional, Union

from flywheel_gear_toolkit import GearToolkitContext

EF_SUMMARY_FILENAME = "ef_summary.csv"
FS_EF_FILENAME = "fs_ef.csv"

SIMULATION_COLUMN = "Simulation"
CURRENT_COLUMN = "Current(A)"
EBRAIN_PER_I_COLUMN = "Ebrain/I(V/(m*mA))"
FS_KEY_COLUMN = "FS_Key"
FS_VALUE_COLUMN = "FS_Value(V/m)"

# A bad cell or column drops the whole file: partial data would look complete.
# A long row raises ValueError in _reject_long_rows. TypeError and AttributeError
# cover short rows, where DictReader fills the missing cells with None and
# float()/.strip() then fail on it.
PARSE_ERRORS = (KeyError, ValueError, TypeError, AttributeError, csv.Error)

log = logging.getLogger(__name__)

# What csv.DictReader yields: a long row puts its extra cells in a list under the
# None key, a short row fills missing cells with None. typing.Optional/Union
# because this alias is evaluated at runtime and ``X | None`` needs Python 3.10.
Rows = Iterable[dict[Optional[str], Union[str, list[str], None]]]


def _read_csv(
    csv_path: Path, shape_rows: Callable[[Rows], dict[str, dict[str, float]]]
) -> dict[str, dict[str, float]]:
    """Read ``csv_path`` and hand its rows to ``shape_rows``.

    Returns:
        What ``shape_rows`` built, or ``{}`` (with a warning logged) when the
        file is missing, malformed or has no data rows.
    """
    # Warn instead of raise: this metadata is a convenience copy of files that
    # are already uploaded, and GEAR-31743 says metadata must not fail the run.
    if not csv_path.exists():
        log.warning("%s not found; skipping its metadata", csv_path.name)
        return {}

    with open(csv_path, newline="") as csv_file:
        # A generator: the long-row check runs as shape_rows iterates, inside the try.
        rows = _reject_long_rows(csv.DictReader(csv_file))
        try:
            parsed = shape_rows(rows)
        except PARSE_ERRORS as e:
            # Log the error type only: the message can echo cell contents.
            log.warning(
                "%s is malformed (%s); skipping its metadata",
                csv_path.name,
                type(e).__name__,
            )
            return {}

    if not parsed:
        log.warning("%s has no data rows; skipping its metadata", csv_path.name)
    return parsed


def _reject_long_rows(rows: Rows) -> Rows:
    """Yield ``rows`` unchanged; raise ValueError at the first row with extra cells."""
    for row in rows:
        # DictReader puts a long row's extra cells under the None key.
        if None in row:
            raise ValueError("row has more cells than the header")
        yield row


def _shape_ef_summary(rows: Rows) -> dict[str, dict[str, float]]:
    """Build ``{simulation: {current_a, ebrain_per_i}}`` from ef_summary rows."""
    ef_summary = {}
    for row in rows:
        simulation = row[SIMULATION_COLUMN].strip()
        ef_summary[simulation] = {
            "current_a": float(row[CURRENT_COLUMN]),
            "ebrain_per_i": float(row[EBRAIN_PER_I_COLUMN]),
        }
    return ef_summary


def _shape_fs_ef(rows: Rows) -> dict[str, dict[str, float]]:
    """Pivot fs_ef rows into ``{simulation: {fs_key: fs_value}}``."""
    fs_ef = {}
    for row in rows:
        simulation = row[SIMULATION_COLUMN].strip()
        fs_key = row[FS_KEY_COLUMN].strip()
        fs_value = float(row[FS_VALUE_COLUMN])
        fs_ef.setdefault(simulation, {})[fs_key] = fs_value
    return fs_ef


# Public per-file parse entry points: the seam the tests target.
def parse_ef_summary(csv_path: Path) -> dict[str, dict[str, float]]:
    """Return ef_summary.csv as ``{simulation: {current_a, ebrain_per_i}}``."""
    return _read_csv(csv_path, _shape_ef_summary)


def parse_fs_ef(csv_path: Path) -> dict[str, dict[str, float]]:
    """Return fs_ef.csv as ``{simulation: {fs_key: fs_value}}``, FS_Key as a string."""
    return _read_csv(csv_path, _shape_fs_ef)


def add_csv_metadata(context: GearToolkitContext) -> None:
    """Stage the result CSVs in ``context.output_dir`` as ``analysis.info.simnibs``.

    Both ``ef_summary`` and ``fs_ef`` are staged. A CSV that is missing,
    malformed or empty is staged as ``{}``, which Flywheel drops when it applies
    the metadata, so that key is absent from ``analysis.info``. CSV problems are
    logged as warnings and never fail the job.
    """
    output_dir = Path(context.output_dir)
    ef_summary = parse_ef_summary(output_dir / EF_SUMMARY_FILENAME)
    fs_ef = parse_fs_ef(output_dir / FS_EF_FILENAME)

    # The toolkit writes .metadata.json on exit, and only when the gear exits 0.
    context.metadata.update_container(
        "analysis", info={"simnibs": {"ef_summary": ef_summary, "fs_ef": fs_ef}}
    )
    log.info(
        "Staged SimNIBS metadata: ef_summary for %d simulation(s), "
        "fs_ef for %d simulation(s)",
        len(ef_summary),
        len(fs_ef),
    )
