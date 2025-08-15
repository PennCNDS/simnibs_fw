import logging
import os

from flywheel_gear_toolkit import GearToolkitContext
from flywheel_gear_toolkit.licenses.freesurfer import install_freesurfer_license

log = logging.getLogger()


def setup_freesurfer_license(
    gear_context: GearToolkitContext,
) -> str:
    """Installs the freesurfer license to a specific location

    Args:
        gear_context: GearToolkitContext object
        app_context: BIDSAppContext,
        find_fs_license (boolean): Toggle the methods to hunt down
            and/or copy FreeSurfer license information
    Returns:
        errors (list): Non-validator errors that occurred while trying
                    to download BIDS data.
    """
    # Check for FreeSurfer license, if the algorithm uses it.
    if hasattr(gear_context, "writable_dir"):
        # explicitly send to writable directory
        install_freesurfer_license(gear_context, gear_context.writable_dir)
        os.environ["FS_LICENSE"] = str(gear_context.writable_dir / "license.txt")
        log.debug("Set FS_LICENSE environment variable to %s", os.environ["FS_LICENSE"])
    else:
        log.debug(
            "Writable_dir not set in gear_context. Installing FS license in usual spot."
        )
        install_freesurfer_license(
            gear_context, str(gear_context.work_dir / "license.txt")
        )
        os.environ["FS_LICENSE"] = str(gear_context.work_dir / "license.txt")

    return os.environ["FS_LICENSE"]
