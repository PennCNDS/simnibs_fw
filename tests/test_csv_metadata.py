"""Tests for csv_metadata.py."""

from pathlib import Path
from unittest import mock

import pytest
from flywheel_gear_toolkit import GearToolkitContext
from flywheel_gear_toolkit.utils.metadata import Metadata

from fw_gear_simnibs.csv_metadata import add_csv_metadata, parse_ef_summary, parse_fs_ef


@pytest.fixture
def ef_summary_csv(tmp_path: Path) -> Path:
    """A well-formed ef_summary.csv with two simulations, as the gear outputs it."""
    csv_path = tmp_path / "ef_summary.csv"
    csv_path.write_text(
        "Subject,Session,Simulation,Current(A),Ebrain/I(V/(m*mA))\n"
        "sub-01,ses-01,montage1,0.002,0.11\n"
        "sub-01,ses-01,montage2,0.001,0.25\n"
    )
    return csv_path


@pytest.fixture
def fs_ef_csv(tmp_path: Path) -> Path:
    """A well-formed fs_ef.csv with two simulations by two FreeSurfer keys."""
    csv_path = tmp_path / "fs_ef.csv"
    csv_path.write_text(
        "Subject,Session,Simulation,Current(A),FS_Key,FS_Value(V/m)\n"
        "sub-01,ses-01,montage1,0.002,11101,0.08\n"
        "sub-01,ses-01,montage1,0.002,11102,0.12\n"
        "sub-01,ses-01,montage2,0.001,11101,0.3\n"
        "sub-01,ses-01,montage2,0.001,11102,0.4\n"
    )
    return csv_path


@pytest.fixture
def mock_context(tmp_path: Path) -> mock.MagicMock:
    """A gear context whose output_dir is tmp_path and whose metadata is spec'd."""
    context = mock.MagicMock(spec=GearToolkitContext)
    # metadata is set in __init__, so the class spec doesn't expose it.
    context.metadata = mock.MagicMock(spec=Metadata)
    context.output_dir = tmp_path
    return context


EXPECTED_EF_SUMMARY = {
    "montage1": {"current_a": 0.002, "ebrain_per_i": 0.11},
    "montage2": {"current_a": 0.001, "ebrain_per_i": 0.25},
}
EXPECTED_FS_EF = {
    "montage1": {"11101": 0.08, "11102": 0.12},
    "montage2": {"11101": 0.3, "11102": 0.4},
}


def test_parse_ef_summary_valid_csv_returns_values_per_simulation(ef_summary_csv):
    """Subject and Session are dropped; the two numeric columns become floats."""
    # Act
    result = parse_ef_summary(ef_summary_csv)

    # Assert
    assert result == EXPECTED_EF_SUMMARY


def test_parse_ef_summary_missing_file_returns_empty(tmp_path: Path):
    """A missing CSV is a warning, not a crash, so the job keeps its exit code."""
    # Act
    result = parse_ef_summary(tmp_path / "ef_summary.csv")

    # Assert
    assert result == {}


def test_parse_fs_ef_valid_csv_returns_pivoted_values(fs_ef_csv):
    """Rows pivot to {simulation: {fs_key: value}} with FS_Key kept as a string."""
    # Act
    result = parse_fs_ef(fs_ef_csv)

    # Assert
    assert result == EXPECTED_FS_EF


def test_parse_fs_ef_non_numeric_value_returns_empty(tmp_path: Path):
    """One bad cell drops the whole file, so partial data never looks complete."""
    # Arrange
    csv_path = tmp_path / "fs_ef.csv"
    csv_path.write_text(
        "Subject,Session,Simulation,Current(A),FS_Key,FS_Value(V/m)\n"
        "sub-01,ses-01,montage1,0.002,11101,0.08\n"
        "sub-01,ses-01,montage1,0.002,11102,n/a\n"
    )

    # Act
    result = parse_fs_ef(csv_path)

    # Assert
    assert result == {}


def test_add_csv_metadata_both_csvs_present_updates_analysis_info(
    ef_summary_csv, fs_ef_csv, mock_context
):
    """Both parsed CSVs are staged in one update under analysis.info.simnibs."""
    # Act
    add_csv_metadata(mock_context)

    # Assert
    mock_context.metadata.update_container.assert_called_once_with(
        "analysis",
        info={"simnibs": {"ef_summary": EXPECTED_EF_SUMMARY, "fs_ef": EXPECTED_FS_EF}},
    )


def test_add_csv_metadata_no_csvs_writes_empty_sections(mock_context):
    """With nothing parsed, both keys are still written, each as an empty dict."""
    # Act
    add_csv_metadata(mock_context)

    # Assert
    mock_context.metadata.update_container.assert_called_once_with(
        "analysis", info={"simnibs": {"ef_summary": {}, "fs_ef": {}}}
    )
