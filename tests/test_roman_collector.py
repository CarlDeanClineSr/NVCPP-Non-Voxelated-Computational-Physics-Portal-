from pathlib import Path

import pytest

from observatory.roman.collector import Budget, LocalVault, eligible_dataset, exact_pair, safe_name

DATASET = "r0106101001001001001_0001_wfi01_grism"


def product(level, size=100, access="PUBLIC"):
    name = DATASET + ("_uncal.asdf" if level == 1 else "_cal.asdf")
    return dict(filename=name, access=access, dataset=DATASET, filters="GRISM",
                instrument_name="WFI", type="science", category=str(level),
                size=size, uri=DATASET + "/" + name)


def test_exact_pair():
    assert exact_pair([product(2), product(1)], DATASET, 200) == [product(1), product(2)]
    assert exact_pair([product(1), product(2)], DATASET, 199) == []
    assert exact_pair([product(1), product(2, access="EXCLUSIVE")], DATASET, 200) == []
    assert exact_pair([product(1)], DATASET, 200) == []
    assert exact_pair([product(1), dict(product(2), dataset="different")], DATASET, 200) == []


def test_budget_and_names():
    budget = Budget(10)
    budget.consume(10)
    assert budget.remaining == 0
    with pytest.raises(ValueError):
        budget.consume(1)
    with pytest.raises(ValueError):
        safe_name("../test.asdf")


def test_local_vault_is_create_only(tmp_path: Path):
    source = tmp_path / "test.asdf"
    source.write_bytes(b"#ASDF first version")
    vault = LocalVault(tmp_path / "vault")
    assert vault.store(source) == "PRESERVED"
    assert vault.store(source) == "ALREADY_PRESERVED"
    source.write_bytes(b"#ASDF second version")
    assert vault.store(source) == "PRESERVED"
    assert len(list((tmp_path / "vault").iterdir())) == 2


def test_observed_archive_identifiers():
    row = dict(program=1061, optical_element="GRISM", instrument_name="WFI",
               dataset_category="detector", exposure_start_time="2026-10-26T20:26:38.0670000",
               fileSetName=DATASET)
    assert eligible_dataset(row) == DATASET
    assert eligible_dataset(dict(row, optical_element="G150")) is None
    assert eligible_dataset(dict(row, dataset_category="skycell")) is None
    assert eligible_dataset(dict(row, exposure_start_time="2026-11-01T00:00:00")) is None
    uncal, cal = product(1, 410464677), product(2, 212475371)
    assert exact_pair([uncal, cal], DATASET, 622940048) == [uncal, cal]
    assert exact_pair([uncal, cal], DATASET, 622940047) == []


def test_drive_failure_diagnostics():
    from observatory.roman.collector import drive_failure_code
    from pipelines.drive_preflight import DrivePreflightError
    assert drive_failure_code(DrivePreflightError("NVCPP_GOOGLE_AUTH_B64 is not configured")) == "OAUTH_BUNDLE_MISSING"
    assert drive_failure_code(DrivePreflightError("invalid_grant")) == "OAUTH_INVALID_GRANT"
    assert drive_failure_code(DrivePreflightError("invalid_client")) == "OAUTH_INVALID_CLIENT"
    assert drive_failure_code(RuntimeError("private diagnostic")) == "DRIVE_SETUP_FAILED"


def test_roman_single_json_secret():
    import base64
    import json
    from observatory.roman.collector import roman_drive_bundle, drive_failure_code
    from pipelines.drive_preflight import DrivePreflightError
    info = {"type": "authorized_user", "client_id": "dummy-client",
            "client_secret": "dummy-secret", "refresh_token": "dummy-refresh"}
    raw = json.dumps(info)
    assert json.loads(base64.b64decode(roman_drive_bundle(
        {"NVCPP_ROMAN_AUTH_JSON": raw, "NVCPP_GOOGLE_AUTH_B64": "old"}))) == info
    assert roman_drive_bundle({"NVCPP_GOOGLE_AUTH_B64": "old"}) == "old"
    assert roman_drive_bundle({}) == ""
    for invalid in ("not-json", "[]", json.dumps({"type": "authorized_user"})):
        with pytest.raises(DrivePreflightError) as error:
            roman_drive_bundle({"NVCPP_ROMAN_AUTH_JSON": invalid})
        assert drive_failure_code(error.value) == "OAUTH_BUNDLE_INVALID"
        assert str(error.value) == "Roman JSON credential bundle is invalid"


def test_drive_parent_details():
    import hashlib
    from observatory.roman.collector import drive_parent_details
    result = drive_parent_details("  dummy-folder_ID\n")
    assert result == {"length": 15, "whitespace_removed": True, "valid_id_shape": True,
                      "sha256_prefix": hashlib.sha256(b"dummy-folder_ID").hexdigest()[:12]}
    assert drive_parent_details("dummy-folder_ID")["whitespace_removed"] is False
    assert drive_parent_details("https://example.invalid/folder")["valid_id_shape"] is False
    assert drive_parent_details("")["sha256_prefix"] is None


def test_drive_vault_normalizes_parent_before_preflight(monkeypatch):
    from observatory.roman.collector import DriveVault
    from pipelines import drive_preflight
    from pipelines.drive_preflight import DrivePreflightError
    monkeypatch.setenv("NVCPP_DRIVE_PARENT_FOLDER_ID", " dummy-folder_ID\n")
    monkeypatch.setenv("NVCPP_ROMAN_AUTH_JSON", "")
    monkeypatch.setenv("NVCPP_GOOGLE_AUTH_B64", "dummy")
    seen = []
    def stop_before_network(*, encoded_credentials, parent_folder_id):
        seen.append(parent_folder_id)
        raise DrivePreflightError("test stop")
    monkeypatch.setattr(drive_preflight, "preflight_drive_access", stop_before_network)
    with pytest.raises(DrivePreflightError, match="test stop"):
        DriveVault()
    assert seen == ["dummy-folder_ID"]
