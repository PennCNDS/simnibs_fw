# simnibs (Simulation of Non-invasive Brain Stimulation)

## Overview

*[Usage](#usage)*

*[FAQ](#faq)*

### Summary

Simulation of Non-invasive Brain Stimulation

### Cite

*No citation information provided*

### License 

*License:* Other

### Classification

*Category:* analysis

*Gear Level:*

- [ ] Project
- [ ] Subject
- [x] Session
- [ ] Acquisition
- [ ] Analysis

----

[[_TOC_]]

----

### Inputs

- api-key
  - __Name__: api-key
  - __Type__: api-key
  - __Optional__: False
  - __Classification__: api-key
  - __Description__: 
  - __Notes__: 

- freesurfer_license_file
  - __Name__: freesurfer_license_file
  - __Type__: file
  - __Optional__: True
  - __Classification__: file
  - __Description__: An optional way to pass in a FreeSurfer License
  - __Notes__: 

- Transformation matrix file
  - __Name__: Transformation matrix file
  - __Type__: file
  - __Optional__: True
  - __Classification__: file
  - __Description__: If rerunning the gear, on previous results, use this transformation matrix.
  - __Notes__: Must be provided along with "Previous output for rerun"

- Previous output for rerun
  - __Name__: Previous output for rerun
  - __Type__: file
  - __Optional__: True
  - __Classification__: file
  - __Description__: The output zip file from a previous run of this gear
  - __Notes__: 

### Config

- debug
  - __Name__: debug
  - __Type__: boolean
  - __Description__: Log debug messages
  - __Default__: false

- freesurfer_license_key
  - __Name__: freesurfer_license_key
  - __Type__: string
  - __Description__: A freesurfer license key, if not provided anywhere else.
  - __Default__: None

### Outputs

#### Files

- derivatives.zip
  - __Name__: derivatives.zip
  - __Type__: zip
  - __Optional__: False
  - __Classification__: 
  - __Description__: Complete archive of all simulation results
  - __Notes__: 

- ef_summary.csv
  - __Name__: ef_summary.csv
  - __Type__: csv
  - __Optional__: False
  - __Classification__: 
  - __Description__: Summary of electric field simulation results
  - __Notes__: 

- fs_ef.csv
  - __Name__: fs_ef.csv
  - __Type__: csv
  - __Optional__: False
  - __Classification__: 
  - __Description__: FreeSurfer electric field results
  - __Notes__: 

- qa HTML reports
  - __Name__: Various HTML reports
  - __Type__: html
  - __Optional__: False
  - __Classification__: 
  - __Description__: Quality assurance HTML reports
  - __Notes__: 

#### Metadata

The gear writes the contents of `ef_summary.csv` and `fs_ef.csv` to the
analysis container at `analysis.info.simnibs`:

```text
simnibs:
  ef_summary: { "<Simulation>": { "current_a": float, "ebrain_per_i": float } }
  fs_ef:      { "<Simulation>": { "<FS_Key>": float, ... } }
```

Example:

```json
{
  "simnibs": {
    "ef_summary": {
      "montage1": { "current_a": 0.002, "ebrain_per_i": 0.11 }
    },
    "fs_ef": {
      "montage1": { "11101": 0.08, "11102": 0.12 }
    }
  }
}
```

- `current_a` is the `Current(A)` column and `ebrain_per_i` is the
  `Ebrain/I(V/(m*mA))` column of `ef_summary.csv`.
- The `fs_ef` values are the `FS_Value(V/m)` column of `fs_ef.csv`.
- The `Subject` and `Session` columns are not stored. The analysis is already
  attached to that session.
- `FS_Key` values are the numeric FreeSurfer `aparc.a2009s+aseg` label IDs,
  as they appear in `fs_ef.csv`.
- Flywheel does not allow `.` in metadata keys. A `.` in a simulation name
  becomes `_`.
- If a CSV is missing, malformed or has no data rows, the gear logs a warning
  and its key is left out (for example, there is no `fs_ef` key). If neither
  CSV has data, `analysis.info` has no `simnibs` key. The job does not fail.

### Pre-requisites

This section contains any prerequisites

#### Prerequisite Gear Runs

A list of gears, in the order they need to be run:

1. __BIDS curation gear__
    - Level: Session
    - The session must be properly BIDS-curated with anatomical data

#### Prerequisite Files

A list of any files (OTHER than those specified by the input) that the gear will need.

1. __T1-weighted image__
    - Origin: Scanner
    - Level: Acquisition
    - Classification: Measurement:T1

2. __T2-weighted image__
    - Origin: Scanner
    - Level: Acquisition
    - Classification: Measurement:T2

#### Prerequisite Metadata

A description of any metadata that is needed for the gear to run.

1. __BIDS metadata__
    - Location: BIDS-compatible metadata in acquisitions
    - Level: Acquisition

## Usage

This section provides a more detailed description of the gear, including not just WHAT it does, but HOW it works in flywheel.

### Description

The SimNIBS gear runs simulations of non-invasive brain stimulation techniques on MRI data. It processes anatomical MR images (T1 and T2) to create subject-specific models of the head, and then simulates the effects of transcranial electric stimulation.

The gear follows these major steps:
1. Validates that required inputs are present and compatible
2. Downloads BIDS-formatted data from the session
3. If rerunning with previous outputs, extracts those files
4. If rerunning with a new transformation matrix, copy that  file to the correct location
5. Runs the SimNIBS pipeline using the `ef_pipeline` command
6. Processes and organizes output files

The gear supports two main execution paths:
- Fresh run: Processes the T1 and T2 images from scratch
- Rerun with previous results: Uses previously computed results and optionally a transformation matrix

#### File Specifications

This section contains specifications on any input files that the gear may need

##### FreeSurfer License File

The FreeSurfer license file must be a valid FreeSurfer license. This can be obtained from the FreeSurfer website.

##### Transformation Matrix File

A transformation matrix file that can be used when rerunning SimNIBS. This must be provided along with the previous output ZIP file.

##### Previous Output for Rerun

A ZIP file containing the output from a previous run of this gear. This can be used to speed up processing by reusing previous results.

### Workflow

```mermaid
graph TD;
    A[T1w Image]:::input --> B[BIDS Curation];
    C[T2w Image]:::input --> B;
    B --> D[Session with BIDS data];
    D:::container --> E((SimNIBS Gear));
    
    %% Optional inputs
    F[FreeSurfer License]:::input -.-> E;
    G[Previous Output]:::input -.-> E;
    H[Transform Matrix]:::input -.-> E;
    
    E:::gear --> I[Validate Inputs];
    I --> J[Download BIDS Data];
    J --> K[Setup FreeSurfer];
    K --> L{Rerun?};
    
    L -- Yes --> M[Extract Previous Output];
    M --> N[Copy Transform Matrix];
    N --> O[Run SimNIBS];
    
    L -- No --> O;
    
    O --> P[Process Outputs];
    P --> Q[Analysis]:::container;
    
    classDef container fill:#57d,color:#fff
    classDef input fill:#7a9,color:#fff
    classDef gear fill:#659,color:#fff
```

Description of workflow:

1. T1w and T2w images must be present in the session and properly BIDS-curated
2. The SimNIBS gear is run on the session
3. Optional inputs can be provided: FreeSurfer license, previous output for rerun, and transformation matrix
4. The gear validates inputs, downloads BIDS data, and sets up FreeSurfer
5. If rerunning, previous outputs are extracted and the transformation matrix is copied
6. SimNIBS runs the `ef_pipeline` command to simulate non-invasive brain stimulation
7. Outputs are processed and organized
8. Results are stored in an analysis container

### Use Cases

#### Use Case 1: Fresh Run

__*Conditions__*:
- [x] Session contains properly curated T1w and T2w images
- [x] FreeSurfer license is provided (via file or config)
- [ ] No previous output is provided
- [ ] No transformation matrix is provided

The gear runs a complete SimNIBS pipeline from scratch, processing the anatomical images to create a head model and then running the electric field simulation. This is the default use case and takes the longest to run.

#### Use Case 2: Rerun with Previous Results

__*Conditions__*:
- [x] Session contains properly curated T1w and T2w images
- [x] FreeSurfer license is provided (via file or config)
- [x] Previous output zip is provided
- [ ] No transformation matrix is provided

The gear extracts the previous results and reruns the SimNIBS pipeline using those results as a starting point. This can significantly speed up processing time.

#### Use Case 3: Rerun with Previous Results and Custom Transformation

__*Conditions__*:
- [x] Session contains properly curated T1w and T2w images
- [x] FreeSurfer license is provided (via file or config)
- [x] Previous output zip is provided
- [x] Transformation matrix is provided

The gear extracts the previous results, copies the custom transformation matrix to the correct location, and reruns the SimNIBS pipeline with these inputs. This allows for customization of the transformation used in the simulation.

### Logging

The gear provides detailed logging information about each step of the process:

- Initial validation of inputs and session data
- BIDS data download progress
- FreeSurfer license setup
- Extraction of previous results (if applicable)
- SimNIBS command execution with real-time output streaming
- Output file processing

Log levels can be controlled with the `debug` configuration option. When set to `true`, more detailed logging will be provided.

## FAQ

[FAQ.md](FAQ.md)

## Contributing

[For more information about how to get started contributing to that gear,
checkout [CONTRIBUTING.md](CONTRIBUTING.md).]
<!-- markdownlint-disable-file -->
