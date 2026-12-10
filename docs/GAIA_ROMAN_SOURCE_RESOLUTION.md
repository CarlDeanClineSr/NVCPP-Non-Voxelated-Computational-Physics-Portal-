# Gaia–Roman independent source resolution audit — exploratory v1

Research question: under which separation, flux ratio and image conditions do merged light sources bias measured positions? Start with ordinary stars; compact-object classifications are a later application. Keep the existing six-hour readiness benchmark unchanged.

## Stage A — synthetic comparison

On 2026-12-10 an exploratory independent residual-pursuit trial on run 429's uploaded NPZ matched 24/24 truth positions with 32 detections (8 unmatched; 75% purity), versus the baseline 16/24 with 16 detections (100% purity). This is not a validated improvement. The fixed Gaussian shape, greedy subtraction, approximate noise, and four-pixel scoring radius can produce spurious residual detections. No truth coordinates enter detection. The existing baseline is never overwritten.

The module repeats the original seed and three additional fixed seeds with the existing generator. These are exploratory same-model scenes, not a blind holdout. Report all unmatched sources and detections. Before real-data application, freeze a separate validation design varying separation, flux ratio, subpixel phase, PSF shape, background, noise, crowding and mask behavior; include blank and isolated-source controls and stricter matching radii. Do not select an algorithm using the final validation sample.

Run from a cloned repository in Colab with the standard dependencies installed:
 
    python -m observatory.roman.resolution_experiment benchmark --output /content/drive/MyDrive/Gaia_Roman_Resolution/benchmark_001

## Stage B — actual footprints

STScI's December 8 commissioning documentation identifies PID 1018, LMC, F146, November 17 and 29–30, 795 exposures. A final visit of the first epoch pointed elsewhere: do not assume every observation covers the same field. Query at most ten WFI01 metadata rows and retain provider response bodies and hashes; validate program/filter/detector/date and a bounded LMC ICRS polygon. Generate a TOP 200 Gaia DR4 query for the first eligible dataset (ordered by identifier for reproducibility, not representative sampling). Do not download science bytes or execute Gaia queries in this stage. The ADQL uses catalogue coordinates at reference epoch, so it is a preliminary coverage query, not a final epoch-corrected crossmatch. An empty result is not proof of no coverage; transport failures remain distinct.

    python -m pip install astroquery==0.4.12
    python -m observatory.roman.resolution_experiment discover --output /content/drive/MyDrive/Gaia_Roman_Resolution/discovery_001

Each output directory must be new. No paid features, new credentials, automated workflow, or modification to the collector/readiness/L1/holdout logic.

After the metadata trial: select verified public imaging products and preserve bytes using existing bounded acquisition practices; validate ASDF data/units/DQ/WCS; query Gaia using the footprint plus epoch-motion margin, propagate positions from J2017.5, retain errors and ambiguity, compare isolated and crowded control sources, and characterize optical/IR selection differences. No assumption Roman resolves every Gaia blend. Tabby's Star (KIC 8462852) is a separate later footprint and photometry investigation; no Roman coverage assumed.

Sources:
- https://roman-docs.stsci.edu/roman-news-hub/roman-commissioning-datasets/high-cadence-time-series-datasets
- https://spacetelescope.github.io/mast_notebooks/notebooks/Roman/MAST_metadata_search/MAST_metadata_search.html
- https://gea.esac.esa.int/archive/documentation/GDR4/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html
