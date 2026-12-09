"""Bounded Roman commissioning evidence intake, separate from readiness and science processing."""
from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import shutil
import sys
from datetime import datetime, timezone
from urllib.parse import urlsplit

import requests

PROGRAM = 1061
FILTER = "GRISM"  # MAST archive identifier for the G150 optical element
OBSERVATION_DATES = ("2026-10-26", "2026-10-27")
MISSION = "roman_wfi"
RUN_LIMIT = 5_000_000_000
VAULT_LIMIT = 100_000_000_000
METADATA_LIMIT = 20_000_000
GALLERY = "https://science.nasa.gov/asset/roman/abell-3128/"
PREVIEW = "https://assets.science.nasa.gov/dynamicimage/assets/science/missions/rst/releases/2026/12/STScI-01M8YEM6DKGDVYNZAXYC0F3DBX.jpg?fit=clip&h=867&w=1280"
RETRIEVE = "https://mast.stsci.edu/search/roman_wfi/api/v0.1/retrieve_product"
QUERY = dict(program=PROGRAM, optical_element=FILTER, limit=10,
             select_cols=["fileSetName", "detector", "productLevel", "dataset_category",
                          "optical_element", "program", "exposure_start_time", "instrument_name"])
VAULT_NAME = "NVCPP_Roman_Collector_v1"


def utc():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def digests(path):
    sha, md5 = hashlib.sha256(), hashlib.md5(usedforsecurity=False)
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(block)
            md5.update(block)
    return sha.hexdigest(), md5.hexdigest()


def safe_name(name):
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,180}", name) or name in {".", ".."}:
        raise ValueError("unsafe product filename")
    return name


def eligible_dataset(row):
    """Validate returned identity, category and observation date locally."""
    if (str(row.get("program")) != str(PROGRAM)
            or str(row.get("optical_element", "")).upper() != FILTER
            or str(row.get("instrument_name", "")).upper() != "WFI"
            or row.get("dataset_category") != "detector"
            or str(row.get("exposure_start_time", ""))[:10] not in OBSERVATION_DATES):
        return None
    dataset = safe_name(row.get("fileSetName"))
    if dataset.startswith("r01061") and dataset.endswith("_grism"):
        return dataset
    return None


def exact_pair(products, dataset, budget):
    """Select only a public science L1/L2 pair with the same exposure/detector stem."""
    candidates = {}
    for row in products:
        if not isinstance(row, dict):
            continue
        name = row.get("filename")
        if not isinstance(name, str):
            continue
        if (row.get("access") != "PUBLIC" or row.get("dataset") != dataset
                or str(row.get("filters", "")).upper() != FILTER
                or str(row.get("instrument_name", "")).upper() != "WFI"
                or row.get("type") != "science"):
            continue
        safe_name(name)
        for suffix, level in (("_uncal.asdf", "1"), ("_cal.asdf", "2")):
            if not name.endswith(suffix) or str(row.get("category")) != level:
                continue
            stem = name[:-len(suffix)]
            if stem != dataset or not name.startswith("r01061"):
                continue
            try:
                size = int(row["size"])
            except (KeyError, TypeError, ValueError):
                continue
            if size <= 0 or size > budget:
                continue
            uri = row.get("uri")
            if uri not in (dataset + "/" + name, "mast:ROMAN/product/" + name, name):
                continue
            group = candidates.setdefault(stem, {})
            if level in group and group[level] != row:
                raise ValueError("ambiguous product versions in a single listing")
            group[level] = row
    for stem in sorted(candidates):
        group = candidates[stem]
        if set(group) == {"1", "2"} and sum(int(r["size"]) for r in group.values()) <= budget:
            return [group["1"], group["2"]]
    return []


def capture_responses(responses, label, stage, records):
    """Save actual decoded HTTP response bodies, not a regenerated table."""
    if isinstance(responses, requests.Response):
        responses = [responses]
    combined = []
    for i, response in enumerate(responses):
        raw = response.content
        if len(raw) > METADATA_LIMIT:
            raise ValueError("metadata response too large")
        path = stage / f"{label}_{i}.json"
        path.write_bytes(raw)
        sha, _ = digests(path)
        url = urlsplit(response.url)
        records.append(dict(name=path.name, sha256=sha, size=len(raw),
                            http_status=response.status_code,
                            endpoint=f"{url.scheme}://{url.netloc}{url.path}",
                            retrieved_utc=utc()))
        response.raise_for_status()
        obj = json.loads(raw)
        if not isinstance(obj, dict):
            raise ValueError("unexpected MAST response root")
        combined.append(obj)
    return combined


class Budget:
    def __init__(self, limit):
        self.limit = limit
        self.used = 0

    @property
    def remaining(self):
        return self.limit - self.used

    def consume(self, n):
        self.used += n
        if self.used > self.limit:
            raise ValueError("run byte ceiling exceeded")


def fetch_bytes(url, path, budget, *, expected=None, cap=None, magic=b"", params=None):
    """Stream into quarantine staging; reject partial, oversized or wrong-format bytes."""
    maximum = min(budget.remaining, cap or budget.remaining)
    if maximum <= 0 or (expected is not None and not 0 < expected <= maximum):
        raise ValueError("product exceeds remaining byte budget")
    partial = path.with_suffix(path.suffix + ".partial")
    n = 0
    with requests.get(url, params=params, stream=True, timeout=(20, 90),
                      headers={"Accept-Encoding": "identity", "User-Agent": "NVCPP-Roman-Collector/1"},
                      allow_redirects=True) as response:
        response.raise_for_status()
        if response.status_code != 200 or response.headers.get("Content-Encoding", "identity").lower() != "identity":
            raise ValueError("not a complete identity-encoded HTTP response")
        final = urlsplit(response.url)
        if final.scheme != "https":
            raise ValueError("non-HTTPS product redirect")
        declared = response.headers.get("Content-Length")
        if declared is not None and (int(declared) > maximum or
                                     (expected is not None and int(declared) != expected)):
            raise ValueError("unexpected Content-Length")
        with partial.open("xb") as f:
            for block in response.iter_content(chunk_size=1024 * 1024):
                if not block:
                    continue
                budget.consume(len(block))
                n += len(block)
                if n > maximum:
                    raise ValueError("product exceeded declared cap")
                f.write(block)
        if n == 0 or (expected is not None and n != expected) or (declared is not None and n != int(declared)):
            raise ValueError("incomplete response length")
        with partial.open("rb") as f:
            if f.read(len(magic)) != magic:
                raise ValueError("file signature mismatch")
        if path.exists():
            raise FileExistsError("staging file collision")
        partial.rename(path)
        sha, md5 = digests(path)
        return dict(filename=path.name, size_bytes=n, sha256=sha, md5=md5,
                    source_url=url, final_host=final.hostname,
                    http_status=response.status_code, retrieved_utc=utc(),
                    content_type=response.headers.get("Content-Type", ""),
                    etag=response.headers.get("ETag"), last_modified=response.headers.get("Last-Modified"))


class LocalVault:
    def __init__(self, root):
        self.root = root
        root.mkdir(parents=True, exist_ok=True)

    def store(self, path):
        sha, md5 = digests(path)
        name = sha + "--" + safe_name(path.name)
        dest = self.root / name
        size = path.stat().st_size
        if dest.exists():
            if dest.stat().st_size != size or digests(dest) != (sha, md5):
                raise ValueError("local immutable object collision")
            return "ALREADY_PRESERVED"
        used = sum(p.stat().st_size for p in self.root.iterdir() if p.is_file())
        if used + size > VAULT_LIMIT:
            raise ValueError("vault byte ceiling exceeded")
        with path.open("rb") as src, dest.open("xb") as out:
            shutil.copyfileobj(src, out, 1024 * 1024)
        if dest.stat().st_size != size or digests(dest) != (sha, md5):
            raise ValueError("local vault verification failed")
        return "PRESERVED"


def roman_drive_bundle(env):
    """Accept one encrypted GitHub secret containing JSON; encode only in memory."""
    from pipelines.drive_preflight import DrivePreflightError, credential_shape
    raw = env.get("NVCPP_ROMAN_AUTH_JSON", "")
    if not raw.strip():
        return env.get("NVCPP_GOOGLE_AUTH_B64", "")
    try:
        info = json.loads(raw)
        if not isinstance(info, dict) or info.get("type") != "authorized_user":
            raise ValueError("expected authorized_user")
        encoded = base64.b64encode(raw.encode("utf-8")).decode("ascii")
        credential_shape(encoded)
    except (ValueError, DrivePreflightError):
        raise DrivePreflightError("Roman JSON credential bundle is invalid") from None
    return encoded


def drive_parent_details(raw):
    """Report only identifier shape and a short digest, not the configured value."""
    parent = raw.strip()
    valid = bool(re.fullmatch(r"[A-Za-z0-9_-]+", parent))
    return {
        "length": len(parent),
        "whitespace_removed": parent != raw,
        "valid_id_shape": valid,
        "sha256_prefix": hashlib.sha256(parent.encode("utf-8")).hexdigest()[:12] if valid else None,
    }


def drive_failure_code(exc):
    """Expose only fixed diagnostic labels, never credential material or provider error text."""
    from pipelines.drive_preflight import DrivePreflightError
    if not isinstance(exc, DrivePreflightError):
        return "DRIVE_SETUP_FAILED"
    message = str(exc).lower()
    for fragment, code in (
        ("nvcpp_google_auth_b64 is not configured", "OAUTH_BUNDLE_MISSING"),
        ("invalid_client", "OAUTH_INVALID_CLIENT"),
        ("invalid_grant", "OAUTH_INVALID_GRANT"),
        ("lacks the drive scope", "DRIVE_SCOPE_OR_PERMISSION"),
        ("not identify a folder", "DRIVE_FOLDER_NOT_VISIBLE"),
        ("cannot add child", "DRIVE_FOLDER_NOT_WRITABLE"),
        ("destination is in trash", "DRIVE_FOLDER_TRASHED"),
        ("destination is not a folder", "DRIVE_DESTINATION_NOT_FOLDER"),
        ("parent_folder_id is not configured", "DRIVE_FOLDER_ID_MISSING"),
        ("base64", "OAUTH_BUNDLE_INVALID"),
        ("roman json credential bundle is invalid", "OAUTH_BUNDLE_INVALID"),
    ):
        if fragment in message:
            return code
    return "DRIVE_PREFLIGHT_FAILED"


class DriveVault:
    def __init__(self):
        from pipelines.drive_preflight import preflight_drive_access
        from pipelines.drive_vault import drive_service, find_children, create_folder, FOLDER_MIME
        encoded = roman_drive_bundle(os.environ)
        parent = os.environ.get("NVCPP_DRIVE_PARENT_FOLDER_ID", "").strip()
        preflight_drive_access(encoded_credentials=encoded, parent_folder_id=parent)
        self.service, _ = drive_service(encoded)
        existing = find_children(self.service, parent, VAULT_NAME)
        if len(existing) > 1 or (existing and existing[0]["mimeType"] != FOLDER_MIME):
            raise ValueError("ambiguous collector vault folder")
        self.folder = (existing[0] if existing else create_folder(self.service, parent, VAULT_NAME))["id"]
        self.objects = {}
        token = None
        while True:
            result = self.service.files().list(
                q=f"'{self.folder}' in parents and trashed = false",
                fields="nextPageToken,files(id,name,size,md5Checksum,appProperties)",
                pageSize=1000, pageToken=token, supportsAllDrives=True,
                includeItemsFromAllDrives=True).execute()
            for item in result.get("files", []):
                if item["name"] in self.objects or "size" not in item:
                    raise ValueError("ambiguous or unexpected collector vault contents")
                self.objects[item["name"]] = item
            token = result.get("nextPageToken")
            if not token:
                break

    def store(self, path):
        from googleapiclient.http import MediaFileUpload
        sha, md5 = digests(path)
        name = sha + "--" + safe_name(path.name)
        size = path.stat().st_size

        def verify(item):
            if (int(item.get("size", -1)) != size or item.get("md5Checksum") != md5
                    or item.get("appProperties", {}).get("nvcpp_sha256") != sha):
                raise ValueError("Drive immutable object verification failed")

        if name in self.objects:
            verify(self.objects[name])
            return "ALREADY_PRESERVED"
        if sum(int(item["size"]) for item in self.objects.values()) + size > VAULT_LIMIT:
            raise ValueError("vault byte ceiling exceeded")
        result = self.service.files().create(
            body={"name": name, "parents": [self.folder], "appProperties": {"nvcpp_sha256": sha}},
            media_body=MediaFileUpload(str(path), mimetype="application/octet-stream",
                                       resumable=True, chunksize=8 * 1024 * 1024),
            fields="id,name,size,md5Checksum,appProperties", supportsAllDrives=True).execute()
        verify(result)
        self.objects[name] = result
        return "PRESERVED"


def run(stage, vault_mode, local_root=None):
    stage.mkdir(parents=True, exist_ok=False)
    report = {"collector_version": "1.0.4-pilot", "started_utc": utc(),
              "query": QUERY, "mission": MISSION, "run_byte_limit": RUN_LIMIT,
              "vault_byte_limit": VAULT_LIMIT, "metadata_responses": [], "products": [],
              "errors": [], "storage": [], "status": "INCOMPLETE",
              "python": sys.version.split()[0], "package_versions": {},
              "interpretation": "Public product intake and format signature only; no science processing.",
              "image_credit": "NASA, Caltech/IPAC, STScI; image processing Robert Hurt, Alyssa Pagan, Joseph DePasquale, Dario Fadda, Vihang Mehta, Maxime Rizzo",
              "image_source_page": GALLERY}
    budget = Budget(RUN_LIMIT)
    vault = None
    acquired = []
    try:
        for package in ("astroquery", "astropy", "requests", "google-api-python-client"):
            try:
                report["package_versions"][package] = importlib.metadata.version(package)
            except importlib.metadata.PackageNotFoundError:
                report["package_versions"][package] = None
        if vault_mode == "drive":
            report["drive_parent"] = drive_parent_details(os.environ.get("NVCPP_DRIVE_PARENT_FOLDER_ID", ""))
            try:
                vault = DriveVault()
            except Exception as exc:
                report["drive_diagnostic"] = drive_failure_code(exc)
                raise
        else:
            vault = LocalVault(local_root)
        try:
            img = fetch_bytes(PREVIEW, stage / "abell3128_nasa_preview.jpg",
                              budget, cap=10_000_000, magic=b"\xff\xd8\xff")
            img["source_class"] = "NASA_PUBLIC_RELEASE_PREVIEW"
            report["products"].append(img)
            acquired.append(stage / img["filename"])
        except Exception as exc:
            report["errors"].append({"step": "NASA_preview", "error_type": type(exc).__name__})
        from astroquery.mast import MastMissions
        missions = MastMissions(mission=MISSION)
        responses = capture_responses(missions.query_criteria_async(**QUERY), "mast_query", stage,
                                      report["metadata_responses"])
        datasets = []
        for response in responses:
            rows = response.get("results")
            if not isinstance(rows, list):
                raise ValueError("unexpected MAST result schema")
            for row in rows:
                dataset = eligible_dataset(row)
                if dataset:
                    datasets.append(dataset)
        report["returned_metadata_rows"] = sum(len(response["results"]) for response in responses)
        report["candidate_datasets"] = sorted(set(datasets))
        selected = []
        for i, dataset in enumerate(report["candidate_datasets"][:5]):
            responses = capture_responses(missions.get_product_list_async(dataset, batch_size=1),
                                          f"mast_products_{i}", stage, report["metadata_responses"])
            rows = []
            for response in responses:
                products = response.get("products")
                if not isinstance(products, list):
                    raise ValueError("unexpected MAST product schema")
                for item in products:
                    rows.extend(item if isinstance(item, list) else [item])
            selected = exact_pair(rows, dataset, budget.remaining)
            if selected:
                report["selected_dataset"] = dataset
                break
        if not selected:
            report["errors"].append({"step": "pair_selection", "error_type": "NO_BOUNDED_PUBLIC_PAIR"})
        for row in selected:
            try:
                item = fetch_bytes(RETRIEVE, stage / row["filename"], budget,
                                   expected=int(row["size"]), magic=b"#ASDF",
                                   params={"product_name": row["uri"]})
                item["source_class"] = "MAST_PUBLIC_ROMAN_WFI_PRODUCT"
                item["product_metadata"] = {k: row.get(k) for k in (
                    "uri", "dataset", "filename", "category", "size", "access", "filters",
                    "calibration_software_version", "crds_context_used", "crds_software_version")}
                report["products"].append(item)
                acquired.append(stage / item["filename"])
            except Exception as exc:
                report["errors"].append({"step": row["filename"], "error_type": type(exc).__name__})
    except Exception as exc:
        # Do not emit signed URLs, credentials, request headers, or exception text.
        report["errors"].append({"step": "intake", "error_type": type(exc).__name__})
    finally:
        # Preserve captured responses and verified complete files before publishing the run index.
        if vault is not None:
            for path in sorted(stage.glob("mast_*.json")) + acquired:
                try:
                    state = vault.store(path)
                    report["storage"].append({"filename": path.name, "status": state})
                except Exception as exc:
                    report["errors"].append({"step": "vault:" + path.name, "error_type": type(exc).__name__})
        report["product_transfer_bytes"] = budget.used
        report["finished_utc"] = utc()
        science_files = [p for p in report["products"] if p["source_class"] == "MAST_PUBLIC_ROMAN_WFI_PRODUCT"]
        report["status"] = "PAIR_PRESERVED" if len(science_files) == 2 and not report["errors"] else "INCOMPLETE"
        manifest = stage / "roman_collector_manifest.json"
        write_json(manifest, report)
        if vault is not None:
            try:
                vault.store(manifest)
            except Exception as exc:
                report["errors"].append({"step": "vault:manifest", "error_type": type(exc).__name__})
                report["status"] = "INCOMPLETE"
                write_json(manifest, report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--vault", choices=("drive", "local"), required=True)
    parser.add_argument("--local-root", type=Path)
    args = parser.parse_args()
    if args.vault == "local" and args.local_root is None:
        parser.error("--local-root is required with --vault local")
    report = run(args.stage, args.vault, args.local_root)
    print(json.dumps({"status": report["status"], "product_transfer_bytes": report["product_transfer_bytes"],
                      "errors": report["errors"], "drive_diagnostic": report.get("drive_diagnostic"),
                      "drive_parent": report.get("drive_parent")}, indent=2))
    return 0 if report["status"] == "PAIR_PRESERVED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
