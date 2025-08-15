"""Module to test validate.py"""

from unittest import mock

import flywheel

from fw_gear_simnibs.validate import (
    validate,
    validate_inputs,
    validate_session,
    validate_session_files,
    validate_type_exists,
)


# Consolidated test for validate_inputs - covers both success and failure cases
def test_validate_inputs():
    # Test case 1: Transform without previous output (invalid)
    valid, error_message = validate_inputs(
        transformation_matrix_file="/path/to/transform.txt", previous_output_zip=None
    )
    assert valid is False
    assert "When 'Transformation matrix file' is provided" in error_message

    # Test case 2: Transform with previous output (valid)
    valid, error_message = validate_inputs(
        transformation_matrix_file="/path/to/transform.txt",
        previous_output_zip="/path/to/previous_output.zip",
    )
    assert valid is True
    assert error_message is None

    # Test case 3: No inputs (valid)
    valid, error_message = validate_inputs(
        transformation_matrix_file=None, previous_output_zip=None
    )
    assert valid is True
    assert error_message is None


# Remove test_validate_file_bids_returns_none since it's testing incomplete functionality


# Consolidated test for validate_type_exists - covers both success and failure cases
def test_validate_type_exists():
    # Common setup
    mock_session = mock.MagicMock(spec=flywheel.Session)
    mock_session.id = "session123"
    mock_session.parents.project = "project456"
    mock_session.label = "session-label"
    mock_client = mock.MagicMock()

    # Test case 1: Files exist
    mock_files = [mock.MagicMock(spec=flywheel.File)]
    mock_client.files.find.return_value = mock_files
    file_type = "T1"

    files, error = validate_type_exists(mock_session, file_type, mock_client)

    assert files == mock_files
    assert error is None
    mock_client.files.find.assert_called_with(
        f"parents.project={mock_session.parents.project},parents.session={mock_session.id},parent_ref.type=acquisition,classification.Measurement={file_type}"
    )

    # Test case 2: No files exist
    mock_client.files.find.return_value = []
    file_type = "T2"

    files, error = validate_type_exists(mock_session, file_type, mock_client)

    assert files == []
    assert f"Session {mock_session.label} missing {file_type} type files" == error


# Consolidated test for validate_session_files
@mock.patch("fw_gear_simnibs.validate.validate_type_exists")
@mock.patch("fw_gear_simnibs.validate.validate_file_bids")
def test_validate_session_files(mock_validate_file_bids, mock_validate_type_exists):
    # Common setup
    mock_client = mock.MagicMock()
    session_id = "session123"
    mock_session = mock.MagicMock(spec=flywheel.Session)
    mock_client.get_session.return_value = mock_session

    # Test case 1: Missing T1 files (error case)
    mock_validate_type_exists.side_effect = [
        ([], "Session missing T1 type files"),  # T1 error
        ([mock.MagicMock()], None),  # No T2 error
    ]

    valid, error = validate_session_files(session_id, mock_client)

    assert valid is False
    assert "Session missing T1 type files" in error
    mock_validate_type_exists.assert_any_call(mock_session, "T1", mock_client)

    # Reset mocks
    mock_validate_type_exists.reset_mock()
    mock_validate_file_bids.reset_mock()

    # Test case 2: Valid files
    mock_t1_files = [mock.MagicMock(spec=flywheel.File)]
    mock_t2_files = [mock.MagicMock(spec=flywheel.File)]

    mock_validate_type_exists.side_effect = [
        (mock_t1_files, None),  # T1 files
        (mock_t2_files, None),  # T2 files
    ]
    mock_validate_file_bids.return_value = None

    valid, error = validate_session_files(session_id, mock_client)

    assert valid is True
    assert error is None
    mock_validate_type_exists.assert_any_call(mock_session, "T1", mock_client)
    mock_validate_type_exists.assert_any_call(mock_session, "T2", mock_client)


# Consolidated test for validate_session
def test_validate_session():
    # Common setup
    mock_client = mock.MagicMock()

    # Test case 1: None session_id
    session_id = None
    valid, error = validate_session(session_id, mock_client)

    assert valid is False
    assert error == "Gear must be launched at session level"
    mock_client.get_session.assert_not_called()

    # Test case 2: API exception
    session_id = "invalid_session_id"
    mock_client.get_session.side_effect = flywheel.ApiException("Session not found")

    valid, error = validate_session(session_id, mock_client)

    assert valid is False
    assert "Session not found" in error
    mock_client.get_session.assert_called_once_with(session_id)

    # Reset mock
    mock_client.reset_mock()

    # Test case 3: Valid session
    session_id = "valid_session_id"
    mock_client.get_session.side_effect = None
    mock_session = mock.MagicMock(spec=flywheel.Session)
    mock_client.get_session.return_value = mock_session

    valid, error = validate_session(session_id, mock_client)

    assert valid is True
    assert error is None
    mock_client.get_session.assert_called_once_with(session_id)


# Consolidated test for validate function
@mock.patch("fw_gear_simnibs.validate.log")
@mock.patch("fw_gear_simnibs.validate.validate_inputs")
@mock.patch("fw_gear_simnibs.validate.validate_session")
@mock.patch("fw_gear_simnibs.validate.validate_session_files")
def test_validate(
    mock_validate_session_files, mock_validate_session, mock_validate_inputs, mock_log
):
    # Common setup
    session_id = "session123"
    mock_client = mock.MagicMock()
    transformation_matrix_file = "/path/to/transform.txt"
    previous_output_zip = "/path/to/previous_output.zip"

    # Test case 1: Invalid inputs
    mock_validate_inputs.return_value = (False, "Invalid inputs error")

    result = validate(
        session_id,
        mock_client,
        transformation_matrix_file=transformation_matrix_file,
        previous_output_zip=previous_output_zip,
    )

    assert result is False
    mock_log.error.assert_called_with("Invalid inputs error")
    mock_validate_session.assert_not_called()

    # Reset mocks
    mock_validate_inputs.reset_mock()
    mock_validate_session.reset_mock()
    mock_validate_session_files.reset_mock()
    mock_log.reset_mock()

    # Test case 2: Invalid session
    mock_validate_inputs.return_value = (True, None)
    mock_validate_session.return_value = (False, "Invalid session error")

    result = validate(
        session_id,
        mock_client,
        transformation_matrix_file=transformation_matrix_file,
        previous_output_zip=previous_output_zip,
    )

    assert result is False
    mock_log.error.assert_called_with("Invalid session error")
    mock_validate_session_files.assert_not_called()

    # Reset mocks
    mock_validate_inputs.reset_mock()
    mock_validate_session.reset_mock()
    mock_validate_session_files.reset_mock()
    mock_log.reset_mock()

    # Test case 3: Valid inputs and session (success case)
    mock_validate_inputs.return_value = (True, None)
    mock_validate_session.return_value = (True, None)
    mock_validate_session_files.return_value = (True, None)

    result = validate(
        session_id,
        mock_client,
        transformation_matrix_file=transformation_matrix_file,
        previous_output_zip=previous_output_zip,
    )

    assert result is True
    mock_validate_inputs.assert_called_once()
    mock_validate_session.assert_called_once_with(session_id, mock_client)
    mock_validate_session_files.assert_called_once_with(session_id, mock_client)


# Add a no input files case to our consolidated validate test
@mock.patch("fw_gear_simnibs.validate.log")
def test_validate_with_no_input_files(mock_log):
    # Arrange
    session_id = "session123"
    mock_client = mock.MagicMock()

    # Use nested patch to mock only inside this test
    with mock.patch(
        "fw_gear_simnibs.validate.validate_session"
    ) as mock_validate_session:
        with mock.patch(
            "fw_gear_simnibs.validate.validate_session_files"
        ) as mock_validate_session_files:
            mock_validate_session.return_value = (True, None)
            mock_validate_session_files.return_value = (True, None)

            # Act
            result = validate(
                session_id,
                mock_client,
                transformation_matrix_file=None,
                previous_output_zip=None,
            )

    # Assert
    assert result is True
    mock_log.info.assert_any_call("No input files provided")
