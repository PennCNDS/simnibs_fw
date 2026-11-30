"""Main module."""

import logging
import shutil
import zipfile
from pathlib import Path

from flywheel_gear_toolkit import GearToolkitContext

from fw_gear_simnibs.csv_metadata import add_csv_metadata
from fw_gear_simnibs.download_bids import download_bids
from fw_gear_simnibs.freesurfer_license import setup_freesurfer_license
from fw_gear_simnibs.process_output import process_output
from fw_gear_simnibs.simnibs import run_simnibs
from fw_gear_simnibs.validate import validate

log = logging.getLogger(__name__)


def get_xform_mat_path(base_dir: Path, subject_label: str, session_label: str):
    matrix_path = (
        base_dir
        / "derivatives"
        / "Simnibs4.1"
        / f"sub-{subject_label}_ses-{session_label}"
        / "MNI2Conform12.txt"
    )
    return matrix_path


def setup_workdir(
    input_files: dict, work_dir: Path, subject_label: str, session_label: str
) -> None:
    """Set up the working directory for a rerun using a previous output zip file
    and optional transformation matrix.

    Note: This function is kept for backward compatibility but the main functionality
    has been moved to the run function.

    Args:
        input_files: Dictionary of input file paths
        work_dir: Path to the working directory
        subject_label: Subject label
        session_label: Session label

    Returns:
        destination_matrix_path (Path): The path of the transformation matrix, if provided

    Raises:
        ValueError: If transformation matrix is provided without previous output zip
    """
    # Check for required inputs
    has_previous_output = "Previous output for rerun" in input_files
    has_transform_matrix = "Transformation matrix file" in input_files
    destination_matrix_path = None

    # Validate inputs - transformation matrix requires previous output
    if has_transform_matrix and not has_previous_output:
        error_msg = "Transformation matrix file provided without Previous output for rerun. Both must be provided together."
        log.error(error_msg)
        raise ValueError(error_msg)

    # If no previous output, nothing to do
    if not has_previous_output:
        log.debug("No previous output zip provided, proceeding with a fresh run")
        return None

    # Get the path to the previous output zip
    previous_output_zip = input_files["Previous output for rerun"]
    log.info(f"Previous output zip found: {previous_output_zip}")

    # Extract previous output zip
    log.info(f"Extracting previous output to {work_dir}")
    try:
        with zipfile.ZipFile(previous_output_zip, "r") as zip_ref:
            zip_ref.extractall(work_dir)
        log.info(f"Successfully extracted previous output to {work_dir}")
    except Exception as e:
        log.error(f"Error extracting previous output zip: {e}")
        raise

    # Handle transformation matrix if provided
    if has_transform_matrix:
        transform_matrix_path = input_files["Transformation matrix file"]
        log.info(f"Transformation matrix found: {transform_matrix_path}")
        destination_matrix_path = get_xform_mat_path(
            base_dir=work_dir, subject_label=subject_label, session_label=session_label
        )

        # Copy the transformation matrix to the specified location
        try:
            shutil.copy2(transform_matrix_path, destination_matrix_path)
            log.info(
                f"Successfully copied transformation matrix to {destination_matrix_path}"
            )
        except Exception as e:
            log.error(f"Error copying transformation matrix: {e}")
            raise
    return destination_matrix_path


def modify_bids_dir_for_algorithm(bids_dir: Path):
    subject_dir = list(bids_dir.glob("sub-*"))[0]

    # the algorithm requires a "rawdata" folder
    target_dir = bids_dir / "rawdata"
    target_dir.mkdir(exist_ok=True)
    shutil.move(subject_dir, target_dir)


def get_labels(bids_hierarchy):
    subject_label = bids_hierarchy.get("subject_label")
    # Flywheel bids_hierarchy returns subject label with "sub-" appended
    if subject_label.startswith("sub-"):
        subject_label = subject_label[4:]

    session_label = bids_hierarchy.get("session_label")
    # Flywheel bids_hierarchy returns session label with "ses-" appended
    if session_label.startswith("ses-"):
        session_label = session_label[4:]

    return subject_label, session_label


def run(
    context: GearToolkitContext,
    session_id: str = None,
    previous_output_zip: str = None,
    transformation_matrix_file: str = None,
):
    """Run the SimNIBS gear processing.

    Args:
        context: The GearToolkitContext object
        session_id: The flywheel session to process
        previous_output_zip: Path to previous output zip file (optional)
        transformation_matrix_file: Path to transformation matrix file (optional)

    Returns:
        int: Exit code (0 for success, non-zero for errors)
    """
    client = context.client

    # Steps go from easiest to do/check to hardest to do/check

    # Setup freesurfer license here while we still have/use the gear context
    fs_license_path = setup_freesurfer_license(context)

    # Validate the session and the files on the session
    valid = validate(
        session_id=session_id,
        client=client,
        transformation_matrix_file=transformation_matrix_file,
        previous_output_zip=previous_output_zip,
    )
    if not valid:
        return 1

    # Download BIDS structure
    try:
        bids_hierarchy, bids_dir = download_bids(context)
    except Exception as e:
        log.exception(e)
        return 1

    modify_bids_dir_for_algorithm(bids_dir)
    subject_label, session_label = get_labels(bids_hierarchy)

    # Check if this is a rerun based on presence of previous_output_zip
    rerun = previous_output_zip is not None

    transform_matrix_path = None
    try:
        # Process previous output and transformation matrix directly instead of calling setup_workdir
        if previous_output_zip:
            log.info(f"Previous output zip found: {previous_output_zip}")

            # Extract previous output zip
            log.info(f"Extracting previous output to {bids_dir}")
            try:
                with zipfile.ZipFile(previous_output_zip, "r") as zip_ref:
                    zip_ref.extractall(bids_dir)
                log.info(f"Successfully extracted previous output to {bids_dir}")
            except Exception as e:
                log.error(f"Error extracting previous output zip: {e}")
                raise

            # Handle transformation matrix if provided
            if transformation_matrix_file:
                log.info(f"Transformation matrix found: {transformation_matrix_file}")
                transform_matrix_path = get_xform_mat_path(
                    base_dir=bids_dir,
                    subject_label=subject_label,
                    session_label=session_label,
                )

                # Copy the transformation matrix to the specified location
                try:
                    shutil.copy2(transformation_matrix_file, transform_matrix_path)
                    log.info(
                        f"Successfully copied transformation matrix to {transform_matrix_path}"
                    )
                except Exception as e:
                    log.error(f"Error copying transformation matrix: {e}")
                    raise
        elif transformation_matrix_file:
            # If transformation matrix is provided without previous output, raise an error
            error_msg = "Transformation matrix file provided without Previous output for rerun. Both must be provided together."
            log.error(error_msg)
            raise ValueError(error_msg)
        else:
            log.debug("No previous output zip provided, proceeding with a fresh run")

    except ValueError as e:
        log.error(f"Setup failed: {e}")
        return 1

    result, results_dir = run_simnibs(
        bids_dir=bids_dir,
        subject_label=subject_label,
        session_label=session_label,
        fs_license_path=fs_license_path,
        rerun=rerun,
        transform_matrix_path=transform_matrix_path,
    )

    # Process and organize the output files
    result += process_output(results_dir, context.output_dir)
    add_csv_metadata(context)

    if result > 0:
        log.error(
            "Error encountered while processing simnibs.  "
            "Please see gear logs for more information"
        )

    return result
