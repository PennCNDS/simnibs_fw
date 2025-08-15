import logging
from typing import Optional, Tuple

import flywheel

log = logging.getLogger()


def validate_inputs(
    transformation_matrix_file: Optional[str] = None,
    previous_output_zip: Optional[str] = None,
) -> Tuple[bool, Optional[str]]:
    """Validate the input files against required conditions.

    Args:
        transformation_matrix_file: Path to transformation matrix file (optional)
        previous_output_zip: Path to previous output zip file (optional)

    Returns:
        Tuple containing:
        - valid: Boolean indicating if inputs are valid
        - error_message: Error message if inputs are invalid, None otherwise
    """
    # Check if transformation matrix is provided but previous output is missing
    has_transform = transformation_matrix_file is not None
    has_previous_output = previous_output_zip is not None

    if has_transform and not has_previous_output:
        return (
            False,
            "When 'Transformation matrix file' is provided, 'Previous output for rerun' must also be provided.",
        )

    return True, None


def validate_type_exists(session, file_type, client):
    file_finder_string = f"parents.project={session.parents.project},parents.session={session.id},parent_ref.type=acquisition"
    files = client.files.find(
        file_finder_string + f",classification.Measurement={file_type}"
    )

    file_error = None
    if not files:
        file_error = "Session %s missing %s type files" % (session.label, file_type)
    return files, file_error


def validate_file_bids(
    session_files: list[flywheel.File], expected_bids_type: str
) -> bool:
    # TODO: This checks file metadata to make sure it's properly BIDS curated (do this before
    # attempting to download)
    pass


def validate_session_files(
    session_id: str, client: flywheel.Client
) -> Tuple[bool, Optional[str]]:
    session = client.get_session(session_id)
    t1w_files, t1w_errors = validate_type_exists(session, "T1", client)
    t2w_files, t2w_errors = validate_type_exists(session, "T2", client)

    # First validate that the session even has T1 and T2 weighted images
    file_error = ""
    if t1w_errors:
        file_error = t1w_errors
    if t2w_errors:
        file_error = file_error + " " + t2w_errors

    if file_error:
        return False, file_error

    # Now perform a BIDS validation
    t1_bids_errors = validate_file_bids(t1w_files, "t1")
    t2_bids_errors = validate_file_bids(t2w_files, "t2")

    bids_errors = ""
    if t1_bids_errors:
        bids_errors = t1_bids_errors
    if t2_bids_errors:
        bids_errors = bids_errors + " " + t2_bids_errors

    if bids_errors:
        return False, bids_errors

    return True, None


def validate_session(
    session_id: str, client: flywheel.Client
) -> Tuple[bool, Optional[str]]:
    """Perform validation on the parent session id

    Args:
        parent_session_id (str): The ID of the parent session the gear was launched from
        client (flywheel.Client): _description_

    Returns:
        Tuple[bool, Optional[str]]: _description_
    """

    if session_id is None:
        return False, "Gear must be launched at session level"
    try:
        client.get_session(session_id)
    except flywheel.ApiException as e:
        return False, str(e)

    return True, None


def validate(
    session_id: str,
    client: flywheel.Client,
    transformation_matrix_file: Optional[str] = None,
    previous_output_zip: Optional[str] = None,
) -> bool:
    # Log input files if provided
    inputs_provided = []
    if previous_output_zip:
        inputs_provided.append(f"Previous output for rerun: {previous_output_zip}")
    if transformation_matrix_file:
        inputs_provided.append(
            f"Transformation matrix file: {transformation_matrix_file}"
        )

    if inputs_provided:
        log.info(f"Processing {len(inputs_provided)} input files:")
        for input_info in inputs_provided:
            log.info(f"  - {input_info}")

        # Validate inputs
        valid, error_message = validate_inputs(
            transformation_matrix_file=transformation_matrix_file,
            previous_output_zip=previous_output_zip,
        )
        if not valid:
            log.error(error_message)
            return valid
    else:
        log.info("No input files provided")

    # Validate Session
    valid, error_message = validate_session(session_id, client)
    if not valid:
        log.error(error_message)
        return valid

    # Validate files
    valid, error_message = validate_session_files(session_id, client)
    if not valid:
        log.error(error_message)
        return valid

    return True
