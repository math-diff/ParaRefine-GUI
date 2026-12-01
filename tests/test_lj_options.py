from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import esp_target  # noqa: E402
import generate_data_csv  # noqa: E402
import generate_esp  # noqa: E402
import generate_fb_lj_in  # noqa: E402
import process_lj_itp  # noqa: E402


ITP = """[ defaults ]
1 2 yes 0.5 0.8333

[ atomtypes ]
; name at.num mass charge ptype sigma epsilon
c3  6 12.01 0.0 A 0.33977095 0.4510352
hc  1  1.008 0.0 A 0.2600177 0.0870272
c1  6 12.01 0.0 A 0.34789595 0.6677664
n1  7 14.01 0.0 A 0.32735182 0.4594032

[ moleculetype ]
ACN 3

[ atoms ]
 1 c3 1 ACN C1  1 -0.04500000 12.01 ; qtot -0.045
 2 hc 1 ACN H11 2 0.07070000 1.008
 3 hc 1 ACN H12 3 0.07070000 1.008
 4 hc 1 ACN H13 4 0.07070000 1.008
 5 c1 1 ACN C2  5 0.29790000 12.01
 6 n1 1 ACN N3  6 -0.46500000 14.01

[ bonds ]
 1 5 1 0.14656 238136.5
"""


@pytest.fixture
def itp(tmp_path):
    path = tmp_path / "ligand.itp"
    path.write_text(ITP, encoding="utf-8")
    return path


def lines_of(path, start):
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line.split() and line.split()[0] == start]


def test_default_marking_is_unchanged(itp, tmp_path):
    out = tmp_path / "ligand_lj.itp"
    ok, _ = process_lj_itp.save_lj_itp(str(itp), str(out), "1;5", "1")
    assert ok
    expected = ITP.replace("0.33977095 0.4510352\n", "0.33977095 0.4510352 ; PARM 5 6\n") \
                  .replace("0.34789595 0.6677664\n", "0.34789595 0.6677664 ; PARM 5\n")
    assert out.read_text(encoding="utf-8") == expected
    assert not process_lj_itp.has_charge_markers(str(out))


def test_linked_scaling_uses_first_listed_atom_and_puts_it_first(itp, tmp_path):
    out = tmp_path / "ligand_lj.itp"
    ok, message = process_lj_itp.save_lj_itp(str(itp), str(out), "5;1;6", "5;1;6", link_scaling=True)
    assert ok, message
    text = out.read_text(encoding="utf-8")
    assert text.index("\nc1 ") < text.index("\nc3 ") < text.index("\nn1 ")
    assert lines_of(out, "c1")[0].endswith("; PARM 5 6")
    c3 = lines_of(out, "c3")[0]
    assert c3.endswith('; EVAL 5 PRM["VDWS:c1"]*0.33977095/0.34789595 6 PRM["VDWT:c1"]*0.4510352/0.6677664')
    assert "PARM" not in lines_of(out, "hc")[0] and "EVAL" not in lines_of(out, "hc")[0]


def test_charge_groups_keep_total_charge(itp, tmp_path):
    out = tmp_path / "ligand_lj.itp"
    ok, message = process_lj_itp.save_lj_itp(str(itp), str(out), "", "", refine_charges=True,
                                             charge_groups_str="1; 2 3 4; 5", balance_str="6")
    assert ok, message
    atoms = {line.split()[0]: line for line in out.read_text(encoding="utf-8").splitlines()
             if line.split()[:1] and line.split()[0].isdigit() and "ACN" in line}
    assert atoms["1"].endswith("; PARM 6") and atoms["2"].endswith("; PARM 6") and atoms["5"].endswith("; PARM 6")
    assert atoms["3"].endswith('; EVAL 6 PRM["COUL:ACN-2"]')
    assert atoms["6"].endswith('; EVAL 6 -PRM["COUL:ACN-1"]-3*PRM["COUL:ACN-2"]-PRM["COUL:ACN-5"]')
    charges = [float(atoms[str(i)].split()[6]) for i in range(1, 7)]
    assert sum(charges) == pytest.approx(0.0, abs=1e-9)
    assert process_lj_itp.has_charge_markers(str(out))


def test_balance_expression_with_fixed_atoms_reproduces_charge(itp, tmp_path):
    out = tmp_path / "ligand_lj.itp"
    ok, message = process_lj_itp.save_lj_itp(str(itp), str(out), "", "", refine_charges=True,
                                             charge_groups_str="2,3", balance_str="5")
    assert ok, message
    line = [l for l in out.read_text(encoding="utf-8").splitlines() if " C2 " in l][0]
    expression = line.split("EVAL 6 ")[1]
    assert eval(expression, {"PRM": {"COUL:ACN-2": 0.0707}}) == pytest.approx(0.2979, abs=1e-9)


@pytest.mark.parametrize("groups, balance, phrase", [
    ("1; 2 3 4", "", "balancing"),
    ("1; 1 2", "6", "more than once"),
    ("1; 9", "6", "not found"),
    ("2 3 4; 5", "1", "after the first atom"),
])
def test_charge_input_errors(itp, tmp_path, groups, balance, phrase):
    ok, message = process_lj_itp.save_lj_itp(str(itp), str(tmp_path / "out.itp"), "", "", refine_charges=True,
                                             charge_groups_str=groups, balance_str=balance)
    assert not ok
    assert phrase in message


def test_data_csv_without_dielectric_matches_previous_format(tmp_path):
    out = tmp_path / "data.csv"
    ok, message = generate_data_csv.save_data_csv("(298.15,1,776.69)", "(298.15,1,33.225)",
                                                  str(ROOT / "src/temp/template.data.csv"), str(out))
    assert ok, message
    assert out.read_text(encoding="utf-8").splitlines()[-2:] == [
        "# data", "298.15,1 atm,776.69,1.0,33.225,1.0,FALSE"]


def test_data_csv_with_dielectric_and_missing_hvap(tmp_path):
    out = tmp_path / "data.csv"
    ok, message = generate_data_csv.save_data_csv(
        "(298.15,1,776.69);(308.15,1,765.4)", "(298.15,1,33.225)", str(ROOT / "src/temp/template.data.csv"),
        str(out), eps0_input="(298.15,1,35.95)")
    assert ok, message
    text = out.read_text(encoding="utf-8").splitlines()
    assert "global,eps0_denom,1.8" in text
    assert "t,p,rho,rho_wt,hvap,hvap_wt,eps0,eps0_wt,mbar" in text
    assert text[-2] == "298.15,1 atm,776.69,1.0,33.225,1.0,35.95,1.0,FALSE"
    assert text[-1] == "308.15,1 atm,765.4,1.0,0.0,0.0,0.0,0.0,FALSE"


def test_data_csv_without_any_hvap_keeps_a_usable_column(tmp_path):
    out = tmp_path / "data.csv"
    ok, message = generate_data_csv.save_data_csv("(298.15,1,776.69)", "", str(ROOT / "src/temp/template.data.csv"),
                                                  str(out))
    assert ok, message
    # all-zero weights would stop ForceBalance; the term is disabled with w_hvap = 0 instead
    assert out.read_text(encoding="utf-8").splitlines()[-1] == "298.15,1 atm,776.69,1.0,0.0,1.0,FALSE"


@pytest.mark.parametrize("hvap", ["(300,1,33)", "33.2"])
def test_data_csv_rejects_unusable_hvap(tmp_path, hvap):
    ok, message = generate_data_csv.save_data_csv("(298.15,1,776.69)", hvap, str(ROOT / "src/temp/template.data.csv"),
                                                  str(tmp_path / "data.csv"))
    assert not ok and "T,P" in message


def test_data_csv_rejects_unmatched_dielectric(tmp_path):
    ok, message = generate_data_csv.save_data_csv("(298.15,1,776.69)", "", str(ROOT / "src/temp/template.data.csv"),
                                                  str(tmp_path / "data.csv"), eps0_input="(300,1,35)")
    assert not ok and "dielectric" in message


def test_priors_and_esp_blocks():
    assert generate_fb_lj_in.priors_block({}) == ""
    assert generate_fb_lj_in.priors_block({"VDWS": "0.012", "COUL": "0.05"}) == \
        "priors\n   VDWS : 0.012\n   COUL : 0.05\n/priors\n"
    with pytest.raises(ValueError):
        generate_fb_lj_in.priors_block({"COUL": "0"})
    block = generate_fb_lj_in.esp_target_block("ligand_esp", 456.427216)
    for text in ("type AbInitio_GMX", "resp_a 0", "weight 456.427216", "coords esp.gro"):
        assert text in block


def test_esp_weight_scales_forcebalance_residual():
    values = np.array([0.01, 0.03, -0.02, 0.04])
    errors = np.array([0.001, -0.002, 0.001, 0.0])
    residual = np.mean(errors ** 2) / np.var(values)  # ForceBalance's normalized ESP residual
    assert esp_target.esp_weight(values, 0.001) * residual == pytest.approx(np.mean(errors ** 2) / 1e-6)


def test_prepare_esp_target(itp, tmp_path):
    coords = np.arange(18, dtype=float).reshape(6, 3)
    points = np.ones((4, 3))
    generate_esp.write_qdata(str(tmp_path / "q.txt"), coords, points, np.array([0.1, 0.2, 0.3, 0.4]))
    top = tmp_path / "gas.top"
    top.write_text("[ system ]\nACN\n[ molecules ]\nACN 1\n", encoding="utf-8")
    values = esp_target.prepare_esp_target(str(tmp_path / "q.txt"), str(itp), str(top), str(tmp_path / "target"))
    assert values == pytest.approx([0.1, 0.2, 0.3, 0.4])
    gro = (tmp_path / "target/esp.gro").read_text(encoding="utf-8").splitlines()
    assert gro[1].strip() == "6"
    assert gro[3].split()[1] == "H11" and float(gro[3].split()[-1]) == pytest.approx(0.5)
    assert (tmp_path / "target/topol.top").exists() and (tmp_path / "target/qdata.txt").exists()


def test_esp_refuses_methods_without_their_own_density(tmp_path):
    for method in ("mp2", "CCSD(T)"):
        with pytest.raises(ValueError):
            generate_esp.compute("molecule.pdb", str(tmp_path / "out"), method, "6-31g(d)", 0, 1)
    assert not (tmp_path / "out").exists()


def test_surface_points_lie_outside_scaled_spheres():
    coords = np.array([[0.0, 0.0, 0.0], [1.1, 0.0, 0.0]])
    points = generate_esp.surface_points(["C", "N"], coords)
    distances = np.linalg.norm(points[:, None, :] - coords[None, :, :], axis=2)
    radii = np.array([1.70, 1.55])
    assert len(points) > 50
    assert np.all(distances / radii >= 1.4 - 1e-6)
