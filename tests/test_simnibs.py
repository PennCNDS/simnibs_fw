"""Tests for simnibs.py."""

from pathlib import Path
from subprocess import Popen
from unittest import mock

from fw_gear_simnibs.simnibs import run_command_with_streaming, run_simnibs


@mock.patch("fw_gear_simnibs.simnibs.subprocess.Popen")
def test_run_command_with_streaming_cwd_given_passes_it_to_popen(
    mock_popen, tmp_path: Path
):
    """The command runs in the requested directory, not the caller's cwd."""
    # Arrange
    # The real Popen class: patching simnibs.subprocess.Popen swaps it on the
    # shared subprocess module, so subprocess.Popen here would be the mock.
    mock_process = mock.MagicMock(spec=Popen)
    # stdout is set in Popen.__init__, so the class spec doesn't expose it.
    mock_process.stdout = mock.MagicMock()
    mock_process.stdout.readline.return_value = ""
    mock_popen.return_value = mock_process

    # Act
    result = run_command_with_streaming(["ef_pipeline"], env={}, cwd=tmp_path)

    # Assert
    assert mock_popen.call_args.kwargs["cwd"] == tmp_path
    assert result == mock_process.wait.return_value


@mock.patch("fw_gear_simnibs.simnibs.run_command_with_streaming")
def test_run_simnibs_runs_ef_pipeline_in_bids_dir(mock_run, tmp_path: Path):
    """ef_pipeline writes temp files to its cwd, and /flywheel/v0 is read-only.

    Running it anywhere unwritable makes the simulations fail silently and leaves
    ef_summary.csv and fs_ef.csv with only their header rows.
    """
    # Arrange
    mock_run.return_value = 0

    # Act
    run_simnibs(tmp_path, "01", "01", tmp_path / "license.txt")

    # Assert
    assert mock_run.call_args.kwargs["cwd"] == tmp_path
