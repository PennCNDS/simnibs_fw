import logging
import os
import shutil
import zipfile
from pathlib import Path

GLOBS_TO_COPY = [
    "Efield_Output/*/ef_summary.csv",
    "Efield_Output/*/fs_ef.csv",
    "qa/*/*.html",
]

log = logging.getLogger(__name__)


def zip_directory(directory_path: Path, output_filename: Path) -> None:
    """Zip a directory into a zip file.

    Args:
        directory_path: Path to the directory to zip
        output_filename: Path to the output zip file
    """

    with zipfile.ZipFile(output_filename, "w", zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(directory_path):
            # Calculate the relative path for files to be stored in the zip
            relative_root = os.path.relpath(root, os.path.dirname(directory_path))

            for file in files:
                file_path = os.path.join(root, file)
                # Define the archive name (how the file will appear in the zip)
                archive_name = os.path.join(relative_root, file)
                zipf.write(file_path, archive_name)


def process_output(results_dir: Path, output_dir: Path) -> None:
    """Process the SimNIBS output directory.

    1. Copies specific paths from results_dir to output_dir
    2. Zips directories while copying
    3. Creates a full derivatives.zip of all results

    Args:
        results_dir: Path to the SimNIBS results directory (bids/derivatives)
        output_dir: Path to the output directory where files will be copied/zipped
    """
    if not results_dir.exists():
        log.error(f"Results directory does not exist: {results_dir}")
        return 1

    if not output_dir.exists():
        log.info(f"Creating output directory: {output_dir}")
        output_dir.mkdir(parents=True, exist_ok=True)

    # 1. Loop through paths to copy
    for glob_string in GLOBS_TO_COPY:
        files_to_copy = results_dir.glob(glob_string)
        for file_to_copy in files_to_copy:
            destination_path = output_dir / file_to_copy.name
            # If it's a file, just copy it
            log.info(f"Copying file {file_to_copy} to {destination_path}")
            shutil.copy2(file_to_copy, destination_path)

    # 3. Zip entire results directory
    derivatives_zip = output_dir / "derivatives.zip"
    log.info("Creating derivatives.zip of entire results directory")
    zip_directory(results_dir, derivatives_zip)

    return 0
