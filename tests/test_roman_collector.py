from pathlib import Path

import pytest

from observatory.roman.collector import Budget, LocalVault, exact_pair, safe_name

DATASET = "r0106101001001001001_0001_wfi01_g150"


def product(level, size=100, access="PUBLIC"):
    name = DATASET + ("_uncal.asdf" if level == 1 else "_cal.asdf")
    return dict(filename=name, access=access, dataset=DATASET, filters="G150",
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
