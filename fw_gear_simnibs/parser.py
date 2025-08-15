"""Parser module to parse gear config.json."""

import logging
from pathlib import Path
from typing import Any, Dict, Tuple

from flywheel_gear_toolkit import GearToolkitContext

log = logging.getLogger(__name__)


# This function mainly parses gear_context's config.json file and returns relevant
# inputs and options.
def parse_config(
    gear_context: GearToolkitContext,
) -> Tuple[bool, str, Dict[str, Any]]:
    """Parse the config from the gear context.

    Args:
        gear_context: The GearToolkitContext object

    Returns:
        Tuple containing:
        - debug: Boolean flag for debug mode
        - text: Text content from text input (if available)
        - input_files: Dictionary of input file paths by input name
        - client: The flywheel sdk Client
    """
    debug = gear_context.config.get("debug", False)
    input_files = {}

    # Extract input files from manifest if present
    manifest_inputs = gear_context.manifest.get("inputs", {})

    # Log available input names from manifest
    log.info(f"Available inputs in manifest: {list(manifest_inputs.keys())}")

    # Get all input files configured for this job
    for input_name in manifest_inputs.keys():
        try:
            if input_name != "api-key" and gear_context.get_input(input_name):
                file_path = gear_context.get_input_path(input_name)
                if file_path and Path(file_path).exists():
                    input_files[input_name] = file_path
                    log.info(f"Found input file: {input_name} at {file_path}")
        except Exception as e:
            log.warning(f"Error accessing input {input_name}: {str(e)}")

    destination_analysis = gear_context.get_destination_container()

    parent_session_id = destination_analysis.parents["session"]

    client = gear_context.client

    return debug, input_files, parent_session_id, client
