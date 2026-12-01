from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import fb_priors  # noqa: E402
import generate_fb_lj_in  # noqa: E402
import generate_fb_vib_in  # noqa: E402


ITP = """[ bonds ]
 1 2 1 0.1 1000 ; PARM 3 4

[ dihedrals ]
    6   7  10  11     1  180.0  2.0  2 ; gui-fixed-phase PARM 6
    6   7  10  11     9    0.0  0.0  3 ; gui-added PARM 6
    7  10  11  12     1  180.0  1.0  1 ; PARM 5 6
    8  10  11  12     1  180.0  1.0  2
"""


def settings(**values):
    return dict({name: "" for name in fb_priors.FIELDS}, **values)


def test_only_filled_fields_are_written():
    assert fb_priors.priors_for(settings(), ("BONDSB", "BONDSK")) == {}
    assert fb_priors.priors_for(settings(BONDSK="100000", VDWS="0.01"), ("BONDSB", "BONDSK")) == {"BONDSK": "100000"}


def test_dihedral_fields_expand_to_refined_terms(tmp_path):
    itp = tmp_path / "ligand_dih.itp"
    itp.write_text(ITP, encoding="utf-8")
    assert fb_priors.marked_dihedral_types(str(itp)) == (["PDIHS1B"], ["PDIHMULS3K", "PDIHS1K", "PDIHS2K"])
    priors = fb_priors.priors_for(settings(PDIHSK="1000"), itp_path=str(itp))
    assert priors == {"PDIHMULS3K": "1000", "PDIHS1K": "1000", "PDIHS2K": "1000"}
    assert fb_priors.priors_for(settings(PDIHSB="30"), itp_path=str(itp)) == {"PDIHS1B": "30"}
    assert fb_priors.priors_for(settings(PDIHSK="1000"), itp_path=str(tmp_path / "missing.itp")) == {}


def test_vibration_input_gets_the_priors(tmp_path):
    params = dict.fromkeys(("criteria", "forcefield", "penalty_type", "normalize_weights", "maxstep",
                            "convergence_step", "convergence_objective", "convergence_gradient", "trust0", "mintrust",
                            "adaptive_damping", "adaptive_factor", "eig_lowerbound", "penalty_additive", "weight",
                            "reassign_modes", "wavenumber_tol"), "1")
    out = tmp_path / "vib.in"
    generate_fb_vib_in.generate_fb_vib(str(out), **params)
    assert "priors" not in out.read_text(encoding="utf-8")
    block = generate_fb_lj_in.priors_block({"BONDSK": "100000"})
    generate_fb_vib_in.generate_fb_vib(str(out), priors_block=block, **params)
    assert "priors\n   BONDSK : 100000\n/priors\n$end" in out.read_text(encoding="utf-8")
