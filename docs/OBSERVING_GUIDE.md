# Follow a target from the observing plan to the pixels

Field guide · 13 December 2026 · [Return to NVCPP](../README.md)

## Start with M13

Can a faint neighbour keep its place relative to a bright star when the same patch of sky lands on a different detector?

The Roman team chose the globular cluster M13 to test repeated brightness measurements in a crowded field. Its [commissioning log and visit tables](https://roman-docs.stsci.edu/roman-news-hub/roman-commissioning-datasets/high-cadence-time-series-datasets) document different orientations across **two observing epochs**. The full programme includes 140 visits, 1,600 exposures of 66 seconds each and about 29.5 hours across eight filters. Individual stars receive only the exposures that cover their positions in a given filter.

| Epoch | Useful comparison | What could fool us |
|---|---|---|
| October 2, 2026 | Four filters including F146, dithered images | Focus still changing and a 0.1 Hz pointing oscillation |
| November 4–5, 2026 | F146 again, with the cluster on another detector | Thermal changes degraded the wavefront. The time series lacked the earlier dithering. |

Use the overlap to test repeatability. Rotation, detector, sampling and optics changed together. A difference between epochs cannot be attributed to roll alone. This is a teaching choice based on repeated coverage. No ranking of researcher interest is implied.

## Make a record someone else can check

1. In the STScI link above, locate the M13 table and download its visits_L.csv. Pick one F146 visit per epoch. Search [MAST](https://mast.stsci.edu/) by the listed programme and visit. Check the footprint, since a target name alone does not identify the same stars.
2. Record each observation ID, exposure time, detector, filter, UTC, orientation, data level, access status and product URI. Keep scheduled time separate from actual start time. Preserve timeouts and permission errors.
3. For an accessible product, preserve the original bytes, size and SHA-256. Verify ASDF parsing, metadata, science values, uncertainties and data-quality flags. Check units, saturation and the coordinate transform. Stop at metadata if no usable file is available. See [collector limits](ROMAN_PRODUCT_COLLECTOR.md).
4. Measure isolated stars first. Estimate the point spread function, the shape of a single star on the detector, separately per exposure. Use the world coordinate system to align the sky and retain original detector coordinates. Compare a crowded pair in both frames. Test detector-fixed structure, changing optics and registration error before interpreting a second peak.
5. Reserve an unused exposure for prediction checks. Freeze positions, brightness assumptions and scoring rules first. Independent read noise cannot eliminate a shared optical error. This plan is separate from the synthetic experiment.
6. Report depth as a limiting flux or magnitude for a stated filter, crowding level, recovery fraction and false-positive rate. Inject known sources into working copies across brightness and separation. Report successes and misses by bin. Exposure time alone gives neither a detection limit nor a distance.

## Which instrument can answer which question?

| Location and mission | Observable | Best use here |
|---|---|---|
| Sun–Earth L2 · [Roman WFI](https://archive.stsci.edu/missions-and-data/roman) | Wide-field infrared imaging and slitless spectra | Find repeated fields and test crowding with individual images. |
| L2 · [Webb](https://science.nasa.gov/mission/webb/science-overview/science-explainers/webbs-scientific-instruments/) | NIRCam and MIRI imaging, NIRSpec spectra, NIRISS imaging and slitless spectroscopy | Compare structure by wavelength or examine spectral features. Verify actual field overlap, resolution and bandpass first. |
| Former L2 survey · [Gaia](https://www.esa.int/media/esa-s-gaia-spacecraft-leaves-for-retirement-orbit) | Positions, motions, brightness and spectra for available sources | Predict reference-star positions. Crowded or infrared-only neighbours may be absent. Gaia has retired from observing. |
| Sun–Earth L1 · [DSCOVR](https://science.nasa.gov/mission/dscovr/) | Local solar-wind plasma and magnetic field | Track what passes the spacecraft. Compare UTC, coordinate frames and propagation delays. |
| L1 · [NOAA SOLAR-1](https://www.nesdis.noaa.gov/our-satellites/future-programs/swfo/solar-1-instruments) | CCOR-2 images the solar corona, MAG measures the magnetic field and SWiPS samples solar wind | Compare outward-moving solar structure with later local measurements. A common timestamp alone cannot establish causation. |

## Try Gaia and Webb next

Use the [Gaia archive tutorials](https://gea.esac.esa.int/archive/documentation/GDR4/Gaia_archive/chap_archive/sec_cu9arch_tutorials/) for a cone search around the common field. Save the exact query, release and source IDs. Read the [source columns](https://gea.esac.esa.int/archive/documentation/GDR4/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html), including ref_epoch, position, proper motion and uncertainty. Propagate suitable stars to each Roman date, carry uncertainties forward, flag missing motion and retain ambiguous matches. Compare isolated references before searching dense regions. A Gaia non-match cannot by itself establish a new object.

For [Webb weekly schedules](https://www.stsci.edu/jwst/science-execution/observing-schedules), select a programme and record target, instrument, mode and planned duration. Confirm execution and product access at MAST. To ask which fields get repeated attention, count distinct executed visits and programmes over a declared interval and common sky footprint. Count filters, exposures and total integration separately. A long time series from one team can dominate a raw exposure count.
