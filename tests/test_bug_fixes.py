from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import fb_status  # noqa: E402
import generate_psi4_dat  # noqa: E402
import mdp_settings  # noqa: E402
import remove_vib_modes  # noqa: E402


@pytest.mark.parametrize("code, normal, log, state", [
    (0, True, "#|  Calculation Finished.  |#", fb_status.CONVERGED),
    (0, True, "Convergence Failure\n#|  It is possible to commit no mistakes and still lose.  |#", fb_status.NOT_CONVERGED),
    # ForceBalance returns 0 after a crash
    (0, True, "Traceback (most recent call last):\nZeroDivisionError: Weights sum to zero", fb_status.FAILED),
    (0, True, "", fb_status.FAILED),
    (1, True, "Calculation Finished.", fb_status.FAILED),
    (9, False, "Iteration 3", fb_status.STOPPED),
])
def test_forcebalance_outcome(code, normal, log, state):
    assert fb_status.outcome(code, normal, log)[0] == state


def test_forcebalance_outcome_reports_the_error_line():
    log = "\x1b[1mTraceback (most recent call last):\x1b[0m\n  File x\nFileNotFoundError: No such file: 'lj.in'\n"
    assert fb_status.outcome(0, True, log)[1] == "FileNotFoundError: No such file: 'lj.in'"


VDATA = """#======#
#| comment |#
3
Coordinates and vibrations
 O    0.000    0.000    0.000
 H    0.757    0.586    0.000
 H   -0.757    0.586    0.000

3.0000
   0.1 0.0 0.0
   0.0 0.1 0.0
   0.0 0.0 0.1

1650.0000
   0.2 0.0 0.0
   0.0 0.2 0.0
   0.0 0.0 0.2
"""


def test_removal_never_touches_the_geometry(tmp_path):
    source = tmp_path / "vdata_start.txt"
    source.write_text(VDATA, encoding="utf-8")
    # the range contains the atom count (3) as well as the first frequency
    ok, message = remove_vib_modes.process_removal(str(source), str(tmp_path / "vdata.txt"), "0-100")
    assert ok and "Removed 1 " in message
    result = (tmp_path / "vdata.txt").read_text(encoding="utf-8")
    assert result.startswith(VDATA.split("\n3.0000")[0])
    assert "1650.0000" in result and "\n3.0000" not in result and "0.1 0.0 0.0" not in result


def test_removal_rejects_a_file_without_geometry(tmp_path):
    source = tmp_path / "bad.txt"
    source.write_text("100.0\n 0 0 0\n", encoding="utf-8")
    ok, message = remove_vib_modes.process_removal(str(source), str(tmp_path / "out.txt"), "")
    assert not ok and "Unrecognized" in message


@pytest.mark.parametrize("defaults, modifier", [
    ("1 2 yes 1.0 1.0", "Force-switch"),            # CHARMM
    ("1 2 yes 0.5 0.83333333", "Potential-shift"),  # AMBER / GAFF
    ("1 3 yes 0.5 0.5", "Potential-shift"),         # OPLS
    ("1 1 no 1.0 1.0", "Potential-shift"),          # GROMOS
])
def test_liquid_mdp_follows_the_force_field(tmp_path, defaults, modifier):
    itp = tmp_path / "ligand_lj.itp"
    itp.write_text("[ defaults ]\n; nbfunc comb-rule gen-pairs fudgeLJ fudgeQQ\n%s\n\n[ atomtypes ]\n" % defaults,
                   encoding="utf-8")
    out = tmp_path / "liquid.mdp"
    assert mdp_settings.write_liquid_mdp(str(ROOT / "src/temp/liquid.mdp"), str(itp), str(out)) == modifier
    lines = [line for line in out.read_text(encoding="utf-8").splitlines() if line.startswith("vdw-modifier")]
    assert lines == ["vdw-modifier            = %s" % modifier]


def test_liquid_mdp_unchanged_without_defaults(tmp_path):
    itp = tmp_path / "ligand_lj.itp"
    itp.write_text("[ atomtypes ]\n", encoding="utf-8")
    out = tmp_path / "liquid.mdp"
    assert mdp_settings.write_liquid_mdp(str(ROOT / "src/temp/liquid.mdp"), str(itp), str(out)) is None
    assert out.read_text(encoding="utf-8") == (ROOT / "src/temp/liquid.mdp").read_text(encoding="utf-8")


@pytest.mark.parametrize("template", ["template.psi4", "template.psi4.dih"])
@pytest.mark.parametrize("multiplicity, method, expected", [
    ("1", "b3lyp", None), ("2", "hf", "uhf"), ("3", "ccsd(t)", "uhf"), ("2", "wb97x-d", "uks")])
def test_psi4_reference_for_open_shells(tmp_path, template, multiplicity, method, expected):
    pdb = tmp_path / "m.pdb"
    pdb.write_text("HETATM    1  C   MOL     1       0.000   0.000   0.000  1.00  0.00           C\n", encoding="utf-8")
    ok, message = generate_psi4_dat.create_psi4_file("0", multiplicity, "6-31g(d)", method, "2", "1",
                                                     ROOT / "src/temp" / template, tmp_path / "psi4.dat", pdb)
    assert ok, message
    text = (tmp_path / "psi4.dat").read_text(encoding="utf-8")
    references = [line.split() for line in text.splitlines() if line.split()[:1] == ["reference"]]
    assert references == ([] if expected is None else [["reference", expected]])
    assert "{" not in text.replace("molecule {", "").replace("set {", "")
