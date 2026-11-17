"""Module to test main.py"""

import tempfile
import zipfile
from pathlib import Path
from unittest import mock

import pytest

from fw_gear_simnibs.main import (
    get_labels,
    get_xform_mat_path,
    modify_bids_dir_for_algorithm,
    run,
    setup_workdir,  # Still importing for tests, but no longer used in run() directly
)


# Radical
def test_get_xform_mat_path_constructs_correct_path_returns_path():
    # Arrange
    with tempfile.TemporaryDirectory() as temp_dir:
        base_dir = Path(temp_dir)
        subject_label = "123"
        session_label = "456"
        expected_path = (
            base_dir
            / "derivatives"
            / "Simnibs4.1"
            / f"sub-{subject_label}_ses-{session_label}"
            / "MNI2Conform12.txt"
        )

        # Act
        result = get_xform_mat_path(base_dir, subject_label, session_label)

        # Assert
        assert result == expected_path


# Radical
def test_setup_workdir_with_transform_matrix_without_previous_output_raises_error():
    # Arrange
    with tempfile.TemporaryDirectory() as temp_dir:
        transform_path = Path(temp_dir) / "transform_matrix.txt"
        input_files = {"Transformation matrix file": str(transform_path)}
        work_dir = Path(temp_dir) / "work_dir"
        subject_label = "123"
        session_label = "456"

        # Act & Assert
        with pytest.raises(
            ValueError,
            match="Transformation matrix file provided without Previous output for rerun",
        ):
            setup_workdir(input_files, work_dir, subject_label, session_label)


# Radical
@mock.patch("fw_gear_simnibs.main.log")
def test_setup_workdir_without_previous_output_returns_early(mock_log):
    # Arrange
    with tempfile.TemporaryDirectory() as temp_dir:
        input_files = {}  # No previous output or transform matrix
        work_dir = Path(temp_dir) / "work_dir"
        subject_label = "123"
        session_label = "456"

        # Act
        setup_workdir(input_files, work_dir, subject_label, session_label)

        # Assert
        mock_log.debug.assert_called_once_with(
            "No previous output zip provided, proceeding with a fresh run"
        )


# Radical
@mock.patch("fw_gear_simnibs.main.zipfile.ZipFile")
@mock.patch("fw_gear_simnibs.main.shutil.copy2")
@mock.patch("fw_gear_simnibs.main.get_xform_mat_path")
def test_setup_workdir_with_transform_matrix_copies_matrix_to_destination(
    mock_get_xform_mat_path, mock_copy2, mock_zipfile
):
    # Arrange
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        input_files = {
            "Previous output for rerun": str(temp_path / "previous_output.zip"),
            "Transformation matrix file": str(temp_path / "transform_matrix.txt"),
        }
        work_dir = temp_path / "work_dir"
        subject_label = "123"
        session_label = "456"

        mock_destination_path = (
            work_dir
            / "derivatives"
            / "Simnibs4.1"
            / f"sub-{subject_label}_ses-{session_label}"
            / "MNI2Conform12.txt"
        )
        mock_get_xform_mat_path.return_value = mock_destination_path

        # Act
        setup_workdir(input_files, work_dir, subject_label, session_label)

        # Assert
        mock_zipfile.assert_called_once_with(
            input_files["Previous output for rerun"], "r"
        )
        mock_get_xform_mat_path.assert_called_once_with(
            base_dir=work_dir, subject_label=subject_label, session_label=session_label
        )
        mock_copy2.assert_called_once_with(
            input_files["Transformation matrix file"], mock_destination_path
        )


# Radical
@mock.patch("fw_gear_simnibs.main.shutil.move")
def test_modify_bids_dir_for_algorithm_moves_subject_dir_to_rawdata(mock_move):
    # Arrange
    with tempfile.TemporaryDirectory() as temp_dir:
        bids_dir = Path(temp_dir)

        # We're still using mocks, but creating paths based on the temp dir for consistency
        subject_dir = bids_dir / "sub-123"
        subject_dir.mkdir()

        # Mock glob to return our subject directory
        target_dir = bids_dir / "rawdata"

        # Act
        modify_bids_dir_for_algorithm(bids_dir)

        # Assert
        mock_move.assert_called_once_with(subject_dir, target_dir)
        assert target_dir.exists()


# Radical
def test_get_labels_removes_sub_ses_prefixes_returns_labels():
    # Arrange
    bids_hierarchy = {"subject_label": "sub-123", "session_label": "ses-456"}

    # Act
    subject_label, session_label = get_labels(bids_hierarchy)

    # Assert
    assert subject_label == "123"
    assert session_label == "456"


# Radical
@mock.patch("fw_gear_simnibs.main.setup_freesurfer_license")
@mock.patch("fw_gear_simnibs.main.validate")
def test_run_with_invalid_validation_returns_error(
    mock_validate, mock_setup_freesurfer
):
    # Arrange
    mock_context = mock.MagicMock()
    mock_client = mock.MagicMock()
    mock_context.client = mock_client

    session_id = "session123"

    mock_validate.return_value = False  # Validation fails

    # Act
    result = run(mock_context, session_id)

    # Assert
    mock_setup_freesurfer.assert_called_once_with(mock_context)
    # Validate is called with specific parameters
    mock_validate.assert_called_once_with(
        session_id=session_id,
        client=mock_client,
        transformation_matrix_file=None,
        previous_output_zip=None,
    )
    assert result == 1  # Error exit code


# Radical
@mock.patch("fw_gear_simnibs.main.setup_freesurfer_license")
@mock.patch("fw_gear_simnibs.main.validate")
@mock.patch("fw_gear_simnibs.main.download_bids")
@mock.patch("fw_gear_simnibs.main.modify_bids_dir_for_algorithm")
@mock.patch("fw_gear_simnibs.main.get_labels")
@mock.patch("fw_gear_simnibs.main.setup_workdir")
@mock.patch("fw_gear_simnibs.main.run_simnibs")
@mock.patch("fw_gear_simnibs.main.process_output")
@mock.patch("fw_gear_simnibs.main.add_csv_metadata")
def test_run_with_valid_inputs_executes_complete_workflow_returns_success(
    mock_add_csv_metadata,
    mock_process_output,
    mock_run_simnibs,
    mock_setup_workdir,
    mock_get_labels,
    mock_modify_bids_dir,
    mock_download_bids,
    mock_validate,
    mock_setup_freesurfer,
):
    # Arrange
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)

        mock_context = mock.MagicMock()
        mock_client = mock.MagicMock()
        mock_context.client = mock_client

        mock_run_simnibs.return_value = 0, ""
        mock_process_output.return_value = 0

        # Create a real zip file for testing
        previous_output_zip = str(temp_path / "output.zip")
        with zipfile.ZipFile(previous_output_zip, "w") as zipf:
            # Add a dummy file to the zip
            dummy_file = temp_path / "dummy.txt"
            with open(dummy_file, "w") as f:
                f.write("test content")
            zipf.write(dummy_file, arcname="dummy.txt")

        session_id = "session123"

        mock_fs_license_path = temp_path / "license.txt"
        mock_setup_freesurfer.return_value = mock_fs_license_path

        mock_validate.return_value = True

        mock_bids_hierarchy = {"subject_label": "sub-123", "session_label": "ses-456"}
        mock_bids_dir = temp_path / "bids"
        mock_download_bids.return_value = (mock_bids_hierarchy, mock_bids_dir)

        mock_subject_label = "123"
        mock_session_label = "456"
        mock_get_labels.return_value = (mock_subject_label, mock_session_label)

        mock_results_dir = temp_path / "results"
        mock_run_simnibs.return_value = (0, mock_results_dir)

        # Set output directory to a temporary location
        mock_context.output_dir = temp_path / "output"

        # Act
        result = run(mock_context, session_id, previous_output_zip)

        # Assert
        mock_setup_freesurfer.assert_called_once_with(mock_context)

        # Validate that validation is called with the correct parameters
        mock_validate.assert_called_once_with(
            session_id=session_id,
            client=mock_client,
            transformation_matrix_file=None,
            previous_output_zip=previous_output_zip,
        )

        mock_download_bids.assert_called_once_with(mock_context)
        mock_modify_bids_dir.assert_called_once_with(mock_bids_dir)
        mock_get_labels.assert_called_once_with(mock_bids_hierarchy)

        # We no longer call setup_workdir since that functionality is now directly in run
        # Instead of checking that, we can check that the appropriate mocked functions were called

        mock_run_simnibs.assert_called_once()
        mock_process_output.assert_called_once_with(
            mock_results_dir, mock_context.output_dir
        )
        mock_add_csv_metadata.assert_called_once_with(mock_context)

        assert result == 0
