from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import plot_data  # noqa: E402


DENSITY = """\
#==========================================================================================#
#|                            ligand_liquid Density (kg m^-3)                             |#
#|  Temperature  Pressure  Reference  Calculated +- Stdev     Delta    Weight    Term     |#
#==========================================================================================#
      298.15      1.0 atm   776.690      766.342 +- 0.336   -10.348   1.00000   1.76012
--------------------------------------------------------------------------------------------
#==========================================================================================#
#|                  ligand_liquid Enthalpy of Vaporization (kJ mol^-1)                    |#
#|  Temperature  Pressure  Reference  Calculated +- Stdev     Delta    Weight    Term     |#
#==========================================================================================#
      298.15      1.0 atm    33.225       33.566 +- 0.182     0.341   1.00000   1.28992
--------------------------------------------------------------------------------------------
"""

DIELECTRIC = """\
#==========================================================================================#
#|                           ligand_liquid Dielectric Constant                            |#
#|  Temperature  Pressure  Reference  Calculated +- Stdev     Delta    Weight    Term     |#
#==========================================================================================#
      298.15      1.0 atm    35.950       30.871 +- 1.066    -5.079   1.00000   7.96075
--------------------------------------------------------------------------------------------
#=================================================================#
#|  Dielectric Constant objective function:  7.961, Derivative:  |#
#=================================================================#
"""

PROPERTIES = """\
#====================================================================#
#|            ligand_liquid Condensed Phase Properties:             |#
#|   Property Name                Residual x Weight = Contribution  |#
#====================================================================#
Density                            1.76012    1.000    1.76012e+00
Enthalpy of Vaporization           1.28992    1.000    1.28992e+00
{dielectric}Total                                                  {total}
----------------------------------------------------------------------
#====================================================================#
#|                   Objective Function Breakdown                   |#
#|   Target Name              Residual  x  Weight  =  Contribution  |#
#====================================================================#
ligand_liquid                 {liquid}      1.000      {liquid_c}
Regularization                 4.59338      1.000      4.59338e+00
Total                                                  2.20086e+01
----------------------------------------------------------------------

  Step       |k|        |dk|       |grad|       -=X2=-     Delta(X2)    StepQual
     0   2.143e+00   0.000e+00   1.008e+02   2.20086e+01   0.000e+00      0.000
"""

START = "You may tail -f /work/lj.tmp/ligand_liquid/iter_0000/298.15K-1.0atm/npt.out in another terminal window\n"


def _read(path):
    lines = [line.split() for line in Path(path).read_text(encoding="utf-8").splitlines()]
    return lines[0], lines[2:]


def test_dielectric_constant_is_recorded(tmp_path):
    log = START + DENSITY + DIELECTRIC + PROPERTIES.format(
        dielectric="Dielectric Constant                7.96075    1.000    7.96075e+00 \n",
        total="1.10108e+01", liquid="11.01079", liquid_c="1.10108e+01")
    handler = plot_data.LJOutputHandler(str(tmp_path))

    score_path = handler.parse_and_save(log)

    folder = tmp_path / "lj.tmp" / "ligand_liquid" / "iter_0000"
    assert Path(score_path) == folder / "score-0000.data"
    header, rows = _read(folder / "density-hvap-0000.data")
    assert header == ["Iter", "Dens_Ref", "Dens_Calc", "Dens_Delta", "Hvap_Ref", "Hvap_Calc", "Hvap_Delta",
                      "Eps_Ref", "Eps_Calc", "Eps_Delta"]
    assert rows == [["0", "776.690", "766.342", "-10.348", "33.225", "33.566", "0.341", "35.950", "30.871", "-5.079"]]
    header, rows = _read(folder / "score-0000.data")
    assert header == ["Iter", "Dens_Obj", "Hvap_Obj", "LiqLiq", "Reg", "Total", "Grad", "Eps_Obj"]
    assert [float(value) for value in rows[0][1:]] == pytest.approx(
        [1.76012, 1.28992, 11.01079, 4.59338, 22.0086, 100.8, 7.96075], rel=1e-4)


def test_files_keep_the_old_columns_without_a_dielectric_target(tmp_path):
    log = START + DENSITY + PROPERTIES.format(dielectric="", total="3.05004e+00", liquid="3.05004",
                                              liquid_c="3.05004e+00")
    handler = plot_data.LJOutputHandler(str(tmp_path))

    handler.parse_and_save(log)

    folder = tmp_path / "lj.tmp" / "ligand_liquid" / "iter_0000"
    text = (folder / "density-hvap-0000.data").read_text(encoding="utf-8").splitlines()
    assert text[0].split() == ["Iter", "Dens_Ref", "Dens_Calc", "Dens_Delta", "Hvap_Ref", "Hvap_Calc", "Hvap_Delta"]
    assert text[2] == "0      776.690      766.342      -10.348    33.225       33.566       0.341     "
    header, rows = _read(folder / "score-0000.data")
    assert header == ["Iter", "Dens_Obj", "Hvap_Obj", "LiqLiq", "Reg", "Total", "Grad"]
