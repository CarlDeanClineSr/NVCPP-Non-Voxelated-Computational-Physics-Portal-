# Roman public-product collector — pilot

This is a separate evidence acquisition path. The six-hour readiness schedule, synthetic fixtures, L1 telemetry, frozen holdouts and Drive publisher remain unchanged. Collector-only source and test edits no longer trigger a separate live readiness run on push.

## First run

1. Merge the reviewed PR after required checks pass.
2. In Actions, select **NVCPP Roman Product Collector (pilot)**, then **Run workflow** on main.
3. The Roman workflow requires NVCPP_DRIVE_PARENT_FOLDER_ID and one bundled credential: NVCPP_ROMAN_AUTH_JSON (preferred when present) or the existing NVCPP_GOOGLE_AUTH_B64. The no-write preflight must pass before acquisition. Follow [Drive vault setup](DRIVE_VAULT_SETUP.md) and [Drive preflight](DRIVE_PREFLIGHT.md); the legacy split-secret workflow format is prohibited by the repository security scan. Do not enter credentials in the workflow form or notebook.
4. Look for the run's **roman-collector-index** artifact. PAIR_PRESERVED indicates one public L1/L2 pair and the NASA preview passed the stated byte and storage checks. INCOMPLETE means inspect the errors. GitHub failure retains the staged evidence in a temporary 7-day quarantine artifact where available.
5. In the configured Drive parent, look for NVCPP_Roman_Collector_v1. The folder contains checksum-prefixed objects and dated manifest content. No sharing permissions are changed.

## Browser-only Roman credential setup

Create the repository Actions secret `NVCPP_ROMAN_AUTH_JSON` and enter a single JSON object directly in the Secret field (replace the placeholders privately in that field):

```json
{
  "type": "authorized_user",
  "client_id": "YOUR_CLIENT_ID",
  "client_secret": "YOUR_CLIENT_SECRET",
  "refresh_token": "YOUR_REFRESH_TOKEN"
}
```

Use the refresh token issued to that exact OAuth client, not the short-lived access token. The JSON is a single encrypted repository secret, not a repository file. Never paste actual credentials in chat, issues, PRs, source, logs or notebooks. The collector encodes the bundle in memory and passes it to the existing no-write preflight. No manual Base64 encoding is necessary. The JSON option takes precedence if both secrets are present; invalid JSON fails closed. The existing split-secret prohibition remains unchanged.

## December 9 archive diagnostic

Colab confirmed program 1061 and COM return metadata, G150 returns no rows, and GRISM returns detector rows. WFI01 dataset r0106101001001001001_0001_wfi01_grism has public L1 and L2 products listed at 410464677 and 212475371 bytes, respectively, with calibration software 1.2.0 and CRDS roman_0104.pmap. Those initial results were metadata observations. The subsequent manual GitHub run #6 (48430316433) completed on December 9, 2026 at 23:26:58 UTC with PAIR_PRESERVED, eight offline tests passed, 623175593 product bytes transferred and no errors. The Drive manifest and both science files were independently checked through Drive metadata; SHA-256 and MD5 matched the earlier Colab acquisition. The ASDF arrays have not been opened or scientifically processed. The original run index remains at https://github.com/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/actions/runs/48430316433.

## Drive folder troubleshooting

The Roman collector strips leading and trailing whitespace from the configured parent folder ID before preflight and creation. The run summary records the normalized identifier length, character-shape check, whether whitespace was removed, and a short SHA-256 fingerprint (only for identifier-shaped values). It never prints the configured identifier or credentials. A folder-not-visible error after correct normalization still requires verification of the authorized Google account and destination. No fallback destination is selected automatically.

## Boundaries

- Roman WFI mission-specific MAST search, program 1061, optical element GRISM (G150), first ten returned rows only; require detector identity and October 26–27 UTC locally, inspect at most five datasets. At most one matching public _uncal.asdf / _cal.asdf pair from the same dataset, plus one NASA 1280-pixel release JPEG preview. No full-size mosaic download yet.
- Product transfer limit 5 GB per execution (decimal); individual response cap, exact catalog byte counts and ASDF signature checked. Metadata API responses separately capped at 20 MB per response after retrieval. Dedicated vault limit 100 GB. A signature check is not full ASDF schema validation.
- Preserve exact response bodies for the bounded archive search and product lists; store product bytes unchanged. SHA-256 content-addressed filenames distinguish changed versions. Drive storage checks file size and provider-returned MD5 plus the SHA-256 app property; not a fresh remote SHA-256 recomputation.
- Same bytes under the same original filename are not stored twice. Repeated product downloads can occur: prompt products can be revised in place, so a metadata-only equality check is not proof of unchanged bytes. This pilot is not a rotating program-wide collector.
- The pilot is manual-dispatch only. A daily schedule will require a separate reviewed change after rotating selection and storage/transfer bounds are verified. The previous opt-in variable alone cannot enable a schedule. Runs remain serialized on GitHub. Do not run Colab and Actions against the same vault simultaneously.
- Public index currently consists of this document and per-run manifest artifacts (90 days). No heavy science files are committed to Git, no private Drive links are published, no automatic commits or permission changes. A durable public index should be deliberately published after verified acquisitions.
- Exact product access, schema and credential success are not assumed. The collector does not open the ASDF model or run calibration. If a query or storage action fails, inspect the error type and preserved responses before retrying. Drive initialization failures also record a fixed drive_diagnostic code (such as OAUTH_INVALID_GRANT); no credentials or raw provider error text are written. The standalone Drive preflight and hourly workflows still use NVCPP_GOOGLE_AUTH_B64; the Roman JSON option is isolated to the Roman workflow.

## Optional Colab pilot (instead of Actions)

Mount Drive in Colab, clone the merged repository to /content/nvcpp, install astroquery==0.4.12 and requests in a clean runtime, then run from the repository:

    python -m observatory.roman.collector --stage /content/roman_pilot_001 --vault local --local-root /content/drive/MyDrive/NVCPP_Roman_Collector_Colab

Use a new stage path for each attempt; use the same dedicated local vault for content-addressed preservation. Keep the Colab pilot separate from the Actions vault.

## Sources

- NASA image, credit and observation record: https://science.nasa.gov/asset/roman/abell-3128/
- MAST Roman archive APIs: https://outerspace.stsci.edu/spaces/Roman/pages/473858402/APIs
- Official Astroquery tutorial: https://spacetelescope.github.io/mast_notebooks/notebooks/Roman/MAST_metadata_search/MAST_metadata_search.html
- Commissioning data products: https://roman-docs.stsci.edu/roman-news-hub/roman-commissioning-datasets
