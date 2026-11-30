import logging
import os
import subprocess
import sys
from typing import List, Optional

log = logging.getLogger()


def run_command_with_streaming(
    cmd_args: List[str],
    env: Optional[dict] = None,
    cwd: Optional[os.PathLike] = None,
) -> int:
    """Run a system command and stream output in real-time.

    Args:
        cmd_args: List of command arguments
        env: Optional environment variables dictionary
        cwd: Optional working directory for the command

    Returns:
        Return code from the process
    """
    log.info("executing: " + " ".join(cmd_args))
    print("executing: " + " ".join(cmd_args))

    process = subprocess.Popen(
        cmd_args,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,  # Redirect stderr to stdout
        text=True,
        bufsize=1,  # Line buffered
        env=env,
        cwd=cwd,
    )

    # Stream output in real-time
    for line in iter(process.stdout.readline, ""):
        print(line, end="")  # Print to console
        sys.stdout.flush()  # Ensure output is flushed immediately

    # Wait for process to complete and get return code
    return process.wait()


def run_simnibs(  # noqa: PLR0913
    bids_dir: os.PathLike,
    subject_label: str,
    session_label: str,
    fs_license_path: os.PathLike,
    rerun: bool = False,
    transform_matrix_path: Optional[os.PathLike] = None,
):
    """Run the SimNIBS pipeline.

    Args:
        bids_dir: Path to the BIDS directory
        subject_label: Subject ID
        session_label: Session ID
        fs_license_path: Path to the FreeSurfer license file
        rerun: Whether this is a rerun of a previous simulation
        transform_matrix_path: Optional path to transformation matrix file

    Returns:
        Tuple containing:
        - result: Return code from the process
        - results_dir: Path to the results directory
    """
    cmd_args = [
        "ef_pipeline",
        "--bids_dir",
        bids_dir,
        "--sub",
        subject_label,
        "--ses",
        session_label,
        "--fs_lic",
        fs_license_path,
    ]

    if rerun:
        cmd_args.append("--rerun")

    # Add transformation matrix if provided
    if transform_matrix_path and os.path.exists(transform_matrix_path):
        cmd_args.extend(["--transform", transform_matrix_path])
        log.info(f"Using transformation matrix: {transform_matrix_path}")

    cmd_args = [str(arg) for arg in cmd_args]
    env = os.environ
    # ef_pipeline's run_simulations and gather_ef_over_simulation write temp files
    # to the current directory. The gear's default cwd, /flywheel/v0, is not
    # writable by the gear user, so without this the simulations silently fail
    # and the result CSVs come out header-only.
    result = run_command_with_streaming(cmd_args, env, cwd=bids_dir)

    if result != 0:
        log.error("Error encountered while running simnibs")

    results_dir = bids_dir / "derivatives"
    return result, results_dir
