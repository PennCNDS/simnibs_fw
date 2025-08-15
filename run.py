#!/usr/bin/env python
"""The run script."""

import logging
import sys

from flywheel_gear_toolkit import GearToolkitContext

# This design with a separate main and parser module
# allows the gear to be publishable and the main interfaces
# to it can then be imported in another project which enables
# chaining multiple gears together.
from fw_gear_simnibs.main import run
from fw_gear_simnibs.parser import parse_config

# The run.py should be as minimal as possible.
# The gear is split up into 2 main components. The run.py file which is executed
# when the container runs. The run.py file then imports the rest of the gear as a
# module.


log = logging.getLogger(__name__)


def main(context: GearToolkitContext) -> None:  # pragma: no cover
    """Parses gear config and run."""
    # Call parse_config to extract the args, kwargs from the context
    # (e.g. config.json).
    debug, input_files, parent_session_id, client = parse_config(context)

    # Extract specific input files if they exist
    previous_output_zip = input_files.get("Previous output for rerun")
    transformation_matrix_file = input_files.get("Transformation matrix file")

    # Pass the specific inputs by name to fw_gear_simnibs.main.run function
    e_code = run(
        context=context,
        session_id=parent_session_id,
        previous_output_zip=previous_output_zip,
        transformation_matrix_file=transformation_matrix_file,
    )

    # Exit the python script (and thus the container) with the exit
    # code returned by fw_gear_simnibs.main.run function.
    sys.exit(e_code)


# Only execute if file is run as main, not when imported by another module
if __name__ == "__main__":  # pragma: no cover
    # Get access to gear config, inputs, and sdk client if enabled.
    with GearToolkitContext() as gear_context:
        # Initialize logging, set logging level based on `debug` configuration
        # key in gear config.
        gear_context.init_logging()

        # Pass the gear context into main function defined above.
        main(gear_context)
