"""Module to test process_output.py"""

import tempfile
import zipfile
from pathlib import Path
from unittest import mock

import pytest

from fw_gear_simnibs.process_output import process_output, zip_directory


# Radical
def test_zip_directory_creates_zip_with_correct_structure():
    # Arrange
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        # Create a directory structure to zip
        source_dir = temp_path / "source_dir"
        source_dir.mkdir()

        # Create some test files and directories
        test_file1 = source_dir / "test1.txt"
        test_file1.write_text("Test content 1")

        subdir = source_dir / "subdir"
        subdir.mkdir()
        test_file2 = subdir / "test2.txt"
        test_file2.write_text("Test content 2")

        # Create the output zip filename
        output_zip = temp_path / "output.zip"

        # Act
        zip_directory(source_dir, output_zip)

        # Assert
        assert output_zip.exists()

        # Check the contents of the zip file
        with zipfile.ZipFile(output_zip, "r") as zipf:
            file_list = zipf.namelist()
            assert "source_dir/test1.txt" in file_list
            assert "source_dir/subdir/test2.txt" in file_list

            # Check file content
            with zipf.open("source_dir/test1.txt") as f:
                content = f.read().decode("utf-8")
                assert content == "Test content 1"


# Radical
@mock.patch("fw_gear_simnibs.process_output.log")
def test_process_output_skips_when_results_dir_does_not_exist(mock_log):
    # Arrange
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        results_dir = temp_path / "nonexistent_dir"  # This directory doesn't exist
        output_dir = temp_path / "output_dir"
        output_dir.mkdir()

        # Act
        process_output(results_dir, output_dir)

        # Assert
        mock_log.error.assert_called_once_with(
            f"Results directory does not exist: {results_dir}"
        )
        # Verify no files were created in output_dir
        assert len(list(output_dir.iterdir())) == 0


# Radical
def test_zip_directory_raises_when_output_file_path_is_invalid():
    # Arrange
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create a source directory
        source_dir = Path(temp_dir) / "source"
        source_dir.mkdir()

        # Create a test file
        test_file = source_dir / "test.txt"
        test_file.write_text("Test content")

        # Create an invalid output path (to a directory that doesn't exist)
        invalid_dir = Path(temp_dir) / "invalid" / "nonexistent"
        output_zip = invalid_dir / "output.zip"

        # Act & Assert
        # This should raise FileNotFoundError or similar when trying to create
        # a zip file in a non-existent directory
        with pytest.raises((FileNotFoundError, OSError)):
            zip_directory(source_dir, output_zip)


# Radical
@mock.patch("fw_gear_simnibs.process_output.log")
@mock.patch("fw_gear_simnibs.process_output.shutil.copy2")
@mock.patch("fw_gear_simnibs.process_output.zip_directory")
def test_process_output_creates_output_dir_when_it_does_not_exist(
    mock_zip_directory, mock_copy2, mock_log
):
    # Arrange
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        results_dir = temp_path / "results_dir"
        results_dir.mkdir()
        output_dir = temp_path / "output_dir"  # This directory doesn't exist yet

        # Setup mock for Path.glob to return no files to copy
        with mock.patch("pathlib.Path.glob", return_value=[]):
            # Act
            process_output(results_dir, output_dir)

            # Assert
            mock_log.info.assert_any_call(f"Creating output directory: {output_dir}")
            assert output_dir.exists()
            # Verify zip_directory was called with correct arguments
            mock_zip_directory.assert_called_once_with(
                results_dir, output_dir / "derivatives.zip"
            )


# Radical
@mock.patch("fw_gear_simnibs.process_output.log")
def test_process_output_copies_files_matching_glob_patterns(mock_log):
    # Arrange
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        results_dir = temp_path / "results_dir"
        results_dir.mkdir()

        # Create directory structure matching one of the glob patterns
        efield_dir = results_dir / "Efield_Output" / "sub-01"
        efield_dir.mkdir(parents=True)
        ef_summary_file = efield_dir / "ef_summary.csv"
        ef_summary_file.write_text("ef summary data")

        fs_ef_file = efield_dir / "fs_ef.csv"
        fs_ef_file.write_text("fs ef data")

        # Create qa directory structure
        qa_dir = results_dir / "qa" / "sub-01"
        qa_dir.mkdir(parents=True)
        qa_file = qa_dir / "report.html"
        qa_file.write_text("<html>QA Report</html>")

        output_dir = temp_path / "output_dir"
        output_dir.mkdir()

        # Act
        process_output(results_dir, output_dir)

        # Assert
        # Check if files were copied correctly
        assert (output_dir / "ef_summary.csv").exists()
        assert (output_dir / "fs_ef.csv").exists()
        assert (output_dir / "report.html").exists()

        # Check derivatives.zip was created
        assert (output_dir / "derivatives.zip").exists()

        # Verify logging happened
        mock_log.info.assert_any_call(
            "Creating derivatives.zip of entire results directory"
        )
