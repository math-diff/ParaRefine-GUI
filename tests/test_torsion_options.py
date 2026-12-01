from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import process_dih_itp  # noqa: E402


ITP = """[ moleculetype ]
MOL 3

[ dihedrals ]
;  ai  aj  ak  al funct phase k mult
    6   7  10  11     1  180.0  100.0  2 ; PARM 5 6
    8   7  10  11     1  180.0  1.0  2
    7  10  11  12     1  180.0  200.6  1 ; PARM 5 6
"""
SELECTED = "6 7 10 11;7 10 11 12"


@pytest.fixture
def itp(tmp_path):
    path = tmp_path / "ligand_dih.itp"
    path.write_text(ITP, encoding="utf-8")
    return path


def test_fix_phase_and_periodicities_keep_values(itp):
    ok, message, types = process_dih_itp.apply_torsion_options(str(itp), SELECTED, True, [1, 2, 3])
    assert ok, message
    rows = [line.split() for line in itp.read_text(encoding="utf-8").splitlines() if line.strip()[:1].isdigit()]
    selected = [r for r in rows if "PARM" in r]
    assert len(selected) == 6
    assert all(r[r.index("PARM") + 1:] == ["6"] for r in selected)
    original = [r for r in selected if "gui-added" not in r]
    assert [r[6] for r in original] == ["100.0", "200.6"]
    added = [(tuple(r[:4]), r[4], float(r[5]), float(r[6]), r[7]) for r in selected if "gui-added" in r]
    assert sorted(added) == sorted([
        (("6", "7", "10", "11"), "9", 0.0, 0.0, "1"), (("6", "7", "10", "11"), "9", 0.0, 0.0, "3"),
        (("7", "10", "11", "12"), "9", 0.0, 0.0, "2"), (("7", "10", "11", "12"), "9", 0.0, 0.0, "3")])
    assert types == ["PDIHMULS1K", "PDIHMULS2K", "PDIHMULS3K", "PDIHS1K", "PDIHS2K"]
    assert "8   7  10  11     1  180.0  1.0  2\n" in itp.read_text(encoding="utf-8")


def test_options_are_idempotent_and_reversible(itp):
    process_dih_itp.apply_torsion_options(str(itp), SELECTED, True, [1, 2, 3])
    first = itp.read_text(encoding="utf-8")
    process_dih_itp.apply_torsion_options(str(itp), SELECTED, True, [1, 2, 3])
    assert itp.read_text(encoding="utf-8") == first
    ok, message, types = process_dih_itp.apply_torsion_options(str(itp), SELECTED, False, [])
    assert ok, message
    assert itp.read_text(encoding="utf-8").split() == ITP.split()
    assert not process_dih_itp.has_option_tags(str(itp))
    assert types == ["PDIHS1K", "PDIHS2K"]


def test_reversed_atom_order_and_missing_torsion(itp):
    ok, _, _ = process_dih_itp.apply_torsion_options(str(itp), "11 10 7 6", True, [])
    assert ok
    ok, message, _ = process_dih_itp.apply_torsion_options(str(itp), "1 2 3 4", True, [])
    assert not ok and "1 2 3 4" in message


def test_parse_periodicities():
    assert process_dih_itp.parse_periodicities("3, 1 2 2") == [1, 2, 3]
    assert process_dih_itp.parse_periodicities("") == []
    with pytest.raises(ValueError):
        process_dih_itp.parse_periodicities("0")
