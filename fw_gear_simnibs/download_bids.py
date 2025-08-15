import logging
from pathlib import Path

from flywheel_bids.flywheel_bids_app_toolkit.prep import get_bids_data
from flywheel_gear_toolkit import GearToolkitContext

log = logging.getLogger()


def download_bids(context: GearToolkitContext):
    """Downloads all BIDS curated "anat" files of the target container

    Args:
        context (GearToolkitContext): Flywheel's Gear toolkit context

    Raises:
        Exception: Any errors encountered during download.

    Returns:
        Tuple[Dict, List[str]]: A dictionary containing the flywheel subject and session label, and
        a list of any errors encountered.
    """
    bids_modalities = ["anat"]
    tree_title = "tree_title"
    log.info("Downloading BIDS data")
    hierarchy, errors = get_bids_data(
        gear_context=context,
        bids_modalities=bids_modalities,
        tree_title=tree_title,
        tree=False,
    )

    if errors:
        log.error("Error downloading BIDS data")
        error_message = "\n".join(errors)
        raise Exception(error_message)

    log.info("Success")

    # The non settable download path of bids.
    bids_dir = Path(context.work_dir) / "bids"

    log.debug("Bids downloaded to: %s", str(bids_dir))

    return hierarchy, bids_dir
