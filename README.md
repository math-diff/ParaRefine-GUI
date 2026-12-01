# ParaRefine-GUI

ParaRefine-GUI is a PyQt5-based graphical user interface for automated computational chemistry workflows, including force field parameterization, dihedral scanning, and liquid property (Lennard-Jones) optimization. 

**Note:** This project includes a **modified version of ForceBalance** (`forcebalance-modify`) to support custom parameterization features required by this GUI.

Changes relative to ForceBalance 1.9.6:
- `OptGeoTarget_GMX`: optimized-geometry target evaluated with GROMACS.
- Gas-phase (non-periodic) molecular dynamics uses Langevin dynamics (`integrator = sd`), because a single molecule is not ergodic with a global velocity-rescaling thermostat.
- The enthalpy of vaporization is computed from potential energies, $\Delta H_\mathrm{vap} = \langle U_\mathrm{gas}\rangle - \langle U_\mathrm{liq} + PV\rangle / N + RT$.
- GROMACS 2020 and later (which removed the group cut-off scheme): non-periodic calculations (torsion energies, geometry optimization, vibrations, electrostatic potential and gas phase) place the molecule in a large periodic box with the Verlet scheme and unshifted cut-offs of at least 5 nm, and liquid simulations couple temperature and pressure every 10 steps. GROMACS 2019 and earlier run with the original settings.

After updating `forcebalance-modify`, reinstall it (Step 3) so that the changes take effect.

## Prior widths

*Setting > ForceBalance Global Setting > Priors (optional)* sets the prior widths for all modules. Empty fields keep the ForceBalance defaults. *PDIHSB* / *PDIHSK* apply to the refined periodic dihedral terms of every periodicity; when charges are refined and *COUL* is empty, 0.05 e is used. (Earlier versions did not pass these fields to ForceBalance.)

## Run results and input checks

- A ForceBalance run is reported as converged, not converged (for example at the step limit) or failed, based on its closing message; ForceBalance itself exits with code 0 even after an error.
- *Bonds & Angles*: a file given under *user vdata* replaces the Psi4 frequencies (ForceBalance `vdata.txt` format, same atom order).
- *Lennard-Jones*: `vdw-modifier` in `liquid.mdp` follows the force field of the topology: `Force-switch` for CHARMM-type `[ defaults ]` (combination rule 2, 1-4 factors 1.0), otherwise `Potential-shift`.
- Open-shell molecules get an unrestricted Psi4 reference (`uhf` or `uks`).

## Default simulation lengths (Lennard-Jones tab)

Liquid: 200 ps equilibration and 4 ns production (1 fs time step); gas: 2,000,000 production steps of 0.5 fs, after 100,000 equilibration steps. `temp/template.fb_lj` stores coordinates every 1 ps (liquid) and 0.5 ps (gas); lower `liquid_interval` there when testing with very short runs.

## Optional refinement settings

**Lennard-Jones tab** (all off by default):
- *Scale these types by a common factor*: one sigma and one epsilon scale factor for the selected atom types; the type of the first listed atom is the free parameter.
- *Refine charges*: atoms of one group share a charge (e.g. `1; 2 3 4; 5`), the balancing atoms keep the total charge unchanged, and an electrostatic-potential (ESP) target restrains the charges. *Compute ESP* runs Psi4 on the coordinate file with the selected method (HF or a density functional; default HF/6-31G(d)) and basis set; any ForceBalance `qdata.txt` with `ESPXYZ`/`ESPVAL` in the topology atom order can be used instead. With ESP data, `normalize_weights` is set to 0.
- *Dielectric Constant*: adds the static dielectric constant as a liquid target (its denominator is in *Setting > Denom Setting*).
- For noisy liquid targets, use `criteria = 2` in the ForceBalance global settings: with 1, the optimizer can stop at the first rejected step.

**Dihedral tab** (all off by default): fit force constants only (phases fixed), add periodicities, and down-weight high-energy conformations (kcal/mol above the QM minimum).

## 📁 Project Structure
- `src/`: Contains the main GUI code and templates.
- `forcebalance-modify/`: The customized ForceBalance source code (with C-extensions).

## ⚠️ Prerequisites

Before running the GUI, you must have the following external computational tools installed:
- [Psi4](https://psicode.org/)
- [GROMACS](https://www.gromacs.org/): the ForceBalance calculations were tested with 2019.6, 2021.7, 2022.5, 2024.4 and 2025.2. Force fields with virtual sites have not been tested with 2020 or later.
- [OpenBabel](https://openbabel.org/)
- [Packmol](https://m3g.github.io/packmol/)
- [TorsionDrive](https://github.com/lpwgroup/torsiondrive)

## 🛠️ Installation Guide

We strongly recommend using `conda` to set up the environment, as the modified ForceBalance requires C/C++ compilers to build its extensions.

### Step 1: Clone the repository
```bash
git clone https://github.com/math-diff/ParaRefine-GUI.git
cd ParaRefine-GUI
```

### Step 2: Create Conda Environment & Install Dependencies
Create an environment and install the required external tools **and compilers**:

```bash
conda create -n pararefine python=3.10
conda activate pararefine

# Install compilers and external tools
conda install -c conda-forge compilers
conda install -c conda-forge psi4 gromacs=2025.2 openbabel packmol torsiondrive simple-dftd3 dftd3-python
```

### Step 3: Compile and Install the Modified ForceBalance
Because this repository contains a custom version of ForceBalance, you must build and install it locally:

```bash
cd forcebalance-modify
pip install .
cd ..
```

### Step 4: Install GUI Python Libraries
Install the required Python packages for the interface:

```bash
pip install -r requirements.txt
```

## 🚀 How to Run

Navigate to the `src` directory and run the main script:

```bash
conda activate pararefine
cd src
python main.py
```