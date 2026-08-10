# -----------------------------------------------------------------------------
# Base stage: set up environment and install system dependencies
# -----------------------------------------------------------------------------

FROM cookpa/cnds-efield:gear-20260706 AS base

# Set environment variable for the application directory
ENV FLYWHEEL="/flywheel/v0"
# Set the working directory
WORKDIR ${FLYWHEEL}

RUN LD_LIBRARY_PATH='' apt-get update \
    && LD_LIBRARY_PATH='' apt-get install -y --no-install-recommends curl ca-certificates \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.7.6 /uv /uvx /bin/

# Set the default entrypoint
ENTRYPOINT ["/opt/conda/envs/simnibs_env/bin/python", "/flywheel/v0/run.py"]


# -----------------------------------------------------------------------------
# Build stage: install production Python dependencies
# -----------------------------------------------------------------------------
FROM base AS build

# Copy production requirements and install them globally
COPY requirements.txt ${FLYWHEEL}/
RUN uv pip install --python /opt/conda/envs/simnibs_env/bin/python -r requirements.txt --no-cache-dir

# -----------------------------------------------------------------------------
# Dev stage: install development dependencies and set up app in editable mode
# -----------------------------------------------------------------------------
FROM build AS dev
# Copy and install development-specific requirements
COPY requirements-dev.txt ${FLYWHEEL}/
RUN uv pip install --python /opt/conda/envs/simnibs_env/bin/python -r requirements-dev.txt --no-cache-dir

# Copy the full application code and install the package without additional dependency resolution
COPY . .
RUN uv pip install --python /opt/conda/envs/simnibs_env/bin/python --no-deps -e. --no-cache-dir



# -----------------------------------------------------------------------------
# Final production image: assemble the app for production use
# -----------------------------------------------------------------------------
FROM base

# Copy the virtual environment built in the 'build' stage
COPY --from=build /opt/conda/envs/simnibs_env /opt/conda/envs/simnibs_env

# Copy the complete application code
COPY . .

# Install the package in editable mode (without additional dependency resolution)
RUN uv pip install --python /opt/conda/envs/simnibs_env/bin/python --no-deps -e. --no-cache-dir

# Ensure the entrypoint script is executable
RUN chmod a+x "${FLYWHEEL}/run.py"

RUN useradd -lmUu31337 flywheel;
USER flywheel

