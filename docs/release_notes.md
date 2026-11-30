# Release Notes

## 0.4.0 [2026-11-30]

### Enhancements

* Added the contents of `ef_summary.csv` and `fs_ef.csv` to the analysis
  metadata at `analysis.info.simnibs`, so the E-field values can be queried
  without downloading the files. A missing or malformed CSV logs a warning and
  does not fail the job.

### Fixes

* Fixed simulations failing with `Permission denied` while the job still
  reported success, which left `ef_summary.csv` and `fs_ef.csv` with only their
  header rows. `ef_pipeline` now runs in the gear's writable BIDS work
  directory instead of `/flywheel/v0`.

### Maintenance

* Added unit tests for the CSV metadata and the `ef_pipeline` working
  directory.

## 0.1.1

__Fixes__:

* Fix

__Enhancements__:

* Enhancement

## 0.1.0

* Initial Development
