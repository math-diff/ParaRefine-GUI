import sys
import os
import re
from PyQt5.QtWidgets import QApplication, QMainWindow, QFileDialog, QMessageBox, QProgressDialog
from gui import MyMainWindow, Psi4SettingDialog, FbSettingDialog, VibAnimateDialog, PackmolViewDialog
from PyQt5.QtCore import QProcess, Qt, QUrl
import expand_gromacs_includes
import split_topol, process_fb_itp, process_user_params
import shutil, update_coord
import generate_psi4_dat, psi4out_convert_vdata
from generate_fb_vib_in import generate_fb_vib
import anifrq_all, generate_vib_html
import glob
import remove_vib_modes
import json
from select_dih import generate_dihedral_html
from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEngineSettings
from PyQt5.QtWebChannel import QWebChannel
from PyQt5.QtCore import QObject, pyqtSlot, pyqtSignal, Qt
from PyQt5.QtWidgets import QMessageBox, QMainWindow
import process_lj_itp
import generate_packmolinp, generate_data_csv
from PyQt5 import QtCore
from generate_fb_lj_in import save_fb_lj_in, priors_block, esp_target_block
import esp_target
import fb_priors
import mdp_settings
class lj_logic:
    def select_coordinate_file_3(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Coordinate File",
            "./",
            "Coordinate File (*.pdb)"
        )
        if file_path:
            self.coordinate_file_Edit_3.setText(file_path)
    def select_topology_file_3(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Topology File",
            "./",
            "Topology File (*.top);;All Files (*)"
        )
        if file_path:
            self.lineEdit_topology_file_3.setText(file_path)
    def select_project_folder_3(self):
        folder_path = QFileDialog.getExistingDirectory(self, "Select Working Directory", "./")
        if folder_path:
            self.lineEdit_project_folder_3.setText(folder_path)
    def create_new_directory_3(self):
        base_path = self.lineEdit_project_folder_3.text().strip()
        folder_name = self.lineEdit_project_name_3.text().strip()
        if not base_path or not folder_name:
            QMessageBox.warning(self, "Warning", "Please ensure 'Project Name' and 'Project Folder' are filled in.")
            return
        project_full_path = os.path.join(base_path, folder_name)
        forcefield_path = os.path.join(project_full_path, "forcefield")
        targets_path = os.path.join(project_full_path, "targets")
        ligand_liquid_path = os.path.join(targets_path, "ligand_liquid")
        try:
            os.makedirs(forcefield_path, exist_ok=True)
            os.makedirs(targets_path, exist_ok=True)
            os.makedirs(ligand_liquid_path, exist_ok=True)
            msg = (f"Created successfully\n\n"
                   f"Directory: {project_full_path}\n"
                   f"Subfolders: forcefield/, targets/, ligand_liquid/")
            QMessageBox.information(self, "Success", msg)
            print(f"Created: {forcefield_path}")
            print(f"Created: {targets_path}")
            print(f"Created: {ligand_liquid_path}")
        except Exception as e:
            QMessageBox.critical(self, "Fail", f"Failed to create directory:\n{str(e)}")
    def execute_expansion_3(self):
        input_path = self.lineEdit_topology_file_3.text().strip()
        if not input_path:
            QMessageBox.warning(self, "Warning", "Please select a Topology file first.")
            return
        project_base = self.lineEdit_project_folder_3.text().strip()
        project_name = self.lineEdit_project_name_3.text().strip()
        target_dir = os.path.join(project_base, project_name, "forcefield")
        output_path = os.path.join(target_dir, "ligand.itp")
        success, message = expand_gromacs_includes.run_expansion(input_path, output_path)
        if success:
            print(f"Log: {message}")
        else:
            QMessageBox.critical(self, "Error", message)
        return success
    def run_extract_system_section_3(self):
        project_base = self.lineEdit_project_folder_3.text().strip()
        project_name = self.lineEdit_project_name_3.text().strip()
        source_dir = os.path.join(project_base, project_name, "forcefield")
        input_file = os.path.join(source_dir, "ligand.itp")
        target_dir = os.path.join(project_base, project_name, "targets", "ligand_liquid")
        output_file = os.path.join(target_dir, "gas.top")
        split_topol.extract_system_section(input_file, output_file)
    def run_process_input_topol_3(self):
        step1_success = self.execute_expansion_3()
        if not step1_success:
            return
        self.run_extract_system_section_3()
    def pdb_convert_gas_gro(self):
        import subprocess
        input_pdb_file = self.coordinate_file_Edit_3.text().strip()
        project_base = self.lineEdit_project_folder_3.text().strip()
        project_name = self.lineEdit_project_name_3.text().strip()
        target_dir = os.path.join(project_base, project_name, "targets", "ligand_liquid")
        if not os.path.exists(target_dir):
            try:
                os.makedirs(target_dir, exist_ok=True)
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to create directory:\n{str(e)}")
                return
        target_path = os.path.join(target_dir, "gas.gro")
        target_copy_name = "gas.pdb"
        target_copy_path = os.path.join(target_dir, target_copy_name)
        if not input_pdb_file or not os.path.exists(input_pdb_file):
            QMessageBox.warning(self, "Error", f"Source file does not exist or is not selected:\n{input_pdb_file}")
            return
        cmd = ["obabel", input_pdb_file, "-O", target_path]
        try:
            process = subprocess.run(cmd, capture_output=True, text=True)
            if process.returncode == 0:
                try:
                    shutil.copy(input_pdb_file, target_copy_path)
                except Exception as copy_error:
                    QMessageBox.warning(self, "Warning", f"Gro conversion successful, but failed to copy PDB file:\n{str(copy_error)}")
                    return
                print(f"Successfully converted {input_pdb_file} to {target_path}")
                QMessageBox.information(self, "message", f"Success")
            else:
                error_msg = process.stderr
                print(f"Obabel Error: {error_msg}")
                QMessageBox.critical(self, "Conversion Failed", f"Obabel command failed:\n{error_msg}")
        except FileNotFoundError:
            QMessageBox.critical(self, "Error", "Could not find 'obabel' command.\nPlease ensure OpenBabel is installed and added to system PATH.")
        except Exception as e:
            QMessageBox.critical(self, "Execution Error", f"Failed to run conversion:\n{str(e)}")
    def run_process_lj_itp(self):
        project_base = self.lineEdit_project_folder_3.text().strip()
        project_name = self.lineEdit_project_name_3.text().strip()
        input_itp = os.path.join(project_base, project_name, "forcefield", "ligand.itp")
        output_itp = os.path.join(project_base, project_name, "forcefield", "ligand_lj.itp")
        sigma_input = self.lineEdit_sigma.text().strip()
        epsilon_input = self.lineEdit_epsilon.text().strip()
        refine = self.groupBox_charge.isChecked()
        if not os.path.exists(input_itp):
            QMessageBox.warning(self, "Error", f"Input file not found:\n{input_itp}\nPlease run expansion first.")
            return
        if not sigma_input and not epsilon_input and not refine:
            QMessageBox.information(self, "Info", "No atom IDs provided in Sigma or Epsilon fields.")
            return
        success, msg = process_lj_itp.save_lj_itp(
            input_itp, output_itp, sigma_input, epsilon_input,
            link_scaling=self.checkBox_link_lj.isChecked(), refine_charges=refine,
            charge_groups_str=self.lineEdit_charge_groups.text().strip(),
            balance_str=self.lineEdit_charge_balance.text().strip())
        if success:
            QMessageBox.information(self, "Success", f"Generated {output_itp}\n{msg}")
        else:
            QMessageBox.critical(self, "Error", f"Failed to generate output:\n{msg}")
    def run_generate_packmolinp_gmx(self):
        import subprocess
        import re
        project_base = self.lineEdit_project_folder_3.text().strip()
        project_name = self.lineEdit_project_name_3.text().strip()
        pdb_file = self.coordinate_file_Edit_3.text().strip()
        density_str = self.lineEdit_density.text().strip()
        match = re.search(r"\([^,]+,[^,]+,([^,)]+)\)", density_str)
        if match:
            processed_density = match.group(1).strip()
        else:
            processed_density = density_str
        if not project_base or not project_name:
            QMessageBox.warning(self, "Warning", "Please select Project Folder and Name first.")
            return
        if not pdb_file or not os.path.exists(pdb_file):
            QMessageBox.warning(self, "Warning", "Please select a valid Coordinate (PDB) file.")
            return
        if not density_str:
            QMessageBox.warning(self, "Warning", "Please enter a Density value (kg/m3).")
            return
        target_dir = os.path.join(project_base, project_name, "targets", "ligand_liquid")
        os.makedirs(target_dir, exist_ok=True)
        inp_file = os.path.join(target_dir, "liquid.inp")
        liquid_pdb = os.path.join(target_dir, "liquid.pdb")
        liquid_gro = os.path.join(target_dir, "liquid.gro")
        gas_top = os.path.join(target_dir, "gas.top")
        liquid_top = os.path.join(target_dir, "liquid.top")
        current_dir = os.getcwd()
        template_file = os.path.join(current_dir, "temp", "template.packmol")
        success, msg = generate_packmolinp.generate_packmol_input(
            pdb_file, processed_density, template_file, inp_file
        )
        if not success:
            QMessageBox.critical(self, "Error", f"Failed to generate Packmol input:\n{msg}")
            return
        try:
            num_molecules = re.search(r"Molecules:\s*(\d+)", msg).group(1)
        except Exception:
            QMessageBox.critical(self, "Error", "Could not parse molecule count from generator.")
            return
        print("Running Packmol...")
        try:
            with open(inp_file, 'r') as f_in:
                proc = subprocess.run(["packmol"], stdin=f_in, cwd=target_dir, capture_output=True, text=True)
            if proc.returncode != 0:
                QMessageBox.critical(self, "Packmol Error", f"Packmol failed:\n{proc.stderr}")
                return
            if not os.path.exists(liquid_pdb):
                QMessageBox.critical(self, "Error", "Packmol ran but 'liquid.pdb' was not found.")
                return
        except Exception as e:
            QMessageBox.critical(self, "Error", f"An error occurred running Packmol:\n{str(e)}")
            return
        print("Running GMX editconf...")
        try:
            cmd_gmx = ["gmx", "editconf", "-f", "liquid.pdb", "-o", "liquid.gro", "-box", "3"]
            proc_gmx = subprocess.run(cmd_gmx, cwd=target_dir, capture_output=True, text=True)
            if proc_gmx.returncode != 0:
                QMessageBox.critical(self, "GMX Error", f"GMX editconf failed:\n{proc_gmx.stderr}")
                return
        except Exception as e:
            QMessageBox.critical(self, "Error", f"An error occurred running GMX:\n{str(e)}")
            return
        if os.path.exists(gas_top):
            try:
                with open(gas_top, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                new_lines = []
                in_molecules_section = False
                for line in lines:
                    stripped = line.strip()
                    if stripped.startswith("[") and "molecules" in stripped.lower():
                        in_molecules_section = True
                        new_lines.append(line)
                        continue
                    if in_molecules_section and stripped and not stripped.startswith(";"):
                        if stripped.startswith("["):
                            in_molecules_section = False
                            new_lines.append(line)
                        else:
                            parts = stripped.split()
                            if len(parts) >= 2:
                                parts[1] = str(num_molecules)
                                new_lines.append(f"{parts[0]:<15} {parts[1]}\n")
                            else:
                                new_lines.append(line)
                    else:
                        new_lines.append(line)
                with open(liquid_top, 'w', encoding='utf-8') as f:
                    f.writelines(new_lines)
                print(f"Successfully generated {liquid_top} with {num_molecules} molecules.")
            except Exception as e:
                QMessageBox.warning(self, "Topology Error", f"Failed to update molecules in topology:\n{str(e)}")
        else:
            QMessageBox.warning(self, "Warning", f"gas.top not found at {gas_top}, skipping liquid.top generation.")
        self.display_liquid_pdb(liquid_pdb)
    def display_liquid_pdb(self, pdb_path):
        if not os.path.exists(pdb_path):
            return
        try:
            with open(pdb_path, 'r') as f:
                pdb_content = f.read()
            pdb_content_js = pdb_content.replace('\n', '\\n').replace('\r', '')
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
              <meta charset="utf-8">
              <script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
              <script src="https://3dmol.org/build/3Dmol-min.js"></script>
              <style>
                html, body {{ margin: 0; padding: 0; height: 100%; overflow: hidden; }}
                #container {{ width: 100%; height: 100%; }}
              </style>
            </head>
            <body>
              <div id="container"></div>
              <script>
                $(function() {{
                  let element = $("#container");
                  let viewer = $3Dmol.createViewer(element, {{ backgroundColor: "white" }});
                  let pdbData = `{pdb_content_js}`;
                  viewer.addModel(pdbData, "pdb");
                  viewer.setStyle({{}}, {{stick: {{radius: 0.15}}, sphere: {{scale: 0.15}}}});
                  viewer.zoomTo();
                  viewer.render();
                }});
              </script>
            </body>
            </html>
            """
            html_path = os.path.abspath(pdb_path.replace(".pdb", "_view.html"))
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            self.packmol_popup = PackmolViewDialog(self)
            url = QtCore.QUrl.fromLocalFile(html_path)
            self.packmol_popup.webEngineView.setUrl(url)
            self.packmol_popup.show()
            print(f"Visualization pop-up loaded: {html_path}")
        except Exception as e:
            print(f"Failed to generate visualization: {e}")
            QMessageBox.warning(self, "Visualization Error", f"Could not display PDB:\n{str(e)}")
    def run_generate_data_csv(self):
        project_base = self.lineEdit_project_folder_3.text().strip()
        project_name = self.lineEdit_project_name_3.text().strip()
        if not project_base or not project_name:
            QMessageBox.warning(self, "Warning", "Please ensure Project Folder and Name are filled.")
            return
        target_dir = os.path.join(project_base, project_name, "targets", "ligand_liquid")
        os.makedirs(target_dir, exist_ok=True)
        output_file = os.path.join(target_dir, "data.csv")
        current_dir = os.getcwd()
        template_file = os.path.join(current_dir, "temp", "template.data.csv")
        density_str = self.lineEdit_density.text().strip()
        hvap_str = self.lineEdit_enthalpy_of_vaporization.text().strip()
        r_denom = getattr(self, "denom_rho", "7.8")
        h_denom = getattr(self, "denom_hvap", "0.3")
        if not density_str:
            QMessageBox.warning(self, "Warning", "Density input is empty.")
            return
        success, msg = generate_data_csv.save_data_csv(
            density_str,
            hvap_str,
            template_file,
            output_file,
            rho_denom=r_denom,
            hvap_denom=h_denom,
            eps0_input=self.lineEdit_dielectric.text().strip(),
            eps0_denom=getattr(self, "denom_eps0", "")
        )
        if success:
            print(f"Generated {output_file}")
        else:
            QMessageBox.critical(self, "Error", f"Failed to generate data.csv:\n{msg}")
        return success
    def run_generate_fb_lj_in(self):
        project_base = self.lineEdit_project_folder_3.text().strip()
        project_name = self.lineEdit_project_name_3.text().strip()
        if not project_base or not project_name:
            QMessageBox.warning(self, "Warning", "Please ensure Project Folder and Name are filled.")
            return False, None
        project_full_path = os.path.join(project_base, project_name)
        output_path = os.path.join(project_full_path, "lj.in")
        fb_params = {
            "criteria": getattr(self, "fb_criteria", "1.0"),
            "forcefield": "ligand_lj.itp",
            "penalty_type": getattr(self, "fb_penalty_type", "L2"),
            "normalize_weights": getattr(self, "fb_normalize_weights", "0"),
            "maxstep": getattr(self, "fb_maxstep", "100"),
            "convergence_step": getattr(self, "fb_convergence_step", "0.01"),
            "convergence_objective": getattr(self, "fb_convergence_objective", "0.01"),
            "convergence_gradient": getattr(self, "fb_convergence_gradient", "0.01"),
            "trust0": getattr(self, "fb_trust0", "0.1"),
            "mintrust": getattr(self, "fb_mintrust", "0.05"),
            "adaptive_damping": getattr(self, "fb_adaptive_damping", "1.0"),
            "adaptive_factor": getattr(self, "fb_adaptive_factor", "1.2"),
            "eig_lowerbound": getattr(self, "fb_eig_lowerbound", "0.01"),
            "penalty_additive": getattr(self, "fb_penalty_additive", "1.0"),
            "weight": self.lineEdit_weight_3.text().strip() or "1.0",
            "liquid_eq_steps": self.lineEdit_liquid_eq_steps.text().strip() or "200000",
            "liquid_md_steps": self.lineEdit_liquid_md_steps.text().strip() or "4000000",
            "liquid_timestep": self.lineEdit_liquid_timestep.text().strip() or "1",
            "gas_md_steps": self.lineEdit_gas_md_steps.text().strip() or "2000000",
            "gas_timestep": self.lineEdit_gas_timestep.text().strip() or "0.5",
            "w_rho": self.lineEdit_w_rho.text().strip() or "1.0",
            "w_hvap": self.lineEdit_w_hvap.text().strip() or "1.0",
            "md_threads": self.lineEdit_md_threads.text().strip() or "1"
        }
        try:
            optional = self.collect_lj_options(project_full_path)
            if optional is None:
                return False, None
            fb_params.update(optional)
            save_fb_lj_in(output_path, **fb_params)
            print(f"ForceBalance LJ config generated: {output_path}")
            return True, project_full_path
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to generate LJ config:\n{str(e)}")
            return False, None
    def collect_lj_options(self, project_full_path):
        """Optional ForceBalance settings; returns None if the run should not start."""
        refine = self.groupBox_charge.isChecked()
        itp = os.path.join(project_full_path, "forcefield", "ligand_lj.itp")
        marked = os.path.exists(itp) and process_lj_itp.has_charge_markers(itp)
        if refine and not marked:
            QMessageBox.critical(self, "Error", "Charge refinement is on, but ligand_lj.itp has no charge "
                                 "parameters. Please process the parameters again.")
            return None
        if marked and not refine:
            answer = QMessageBox.question(self, "Charges", "ligand_lj.itp marks charges as parameters, but charge "
                                          "refinement is off. Run anyway?")
            if answer != QMessageBox.Yes:
                return None
        options = {
            "error_tolerance": self.lineEdit_error_tolerance.text().strip() or "1",
            "finite_difference_h": self.lineEdit_fd_h.text().strip() or "0.001",
        }
        if not self.lineEdit_enthalpy_of_vaporization.text().strip():
            options["w_hvap"] = "0"
            print("No enthalpy of vaporization entered; w_hvap is set to 0.")
        priors = fb_priors.priors_for(self.fb_priors, ("VDWS", "VDWT"))
        if self.lineEdit_dielectric.text().strip():
            options["eps0_line"] = "w_eps0  %s\n" % (self.lineEdit_w_eps0.text().strip() or "1.0")
        if refine:
            priors["COUL"] = self.fb_priors.get("COUL") or "0.05"
            if not self.fb_priors.get("COUL"):
                print("No COUL prior in the ForceBalance global settings; 0.05 e is used for the charges.")
            # Neutrality is built into the charge expressions.
            options["constrain_charge"] = "0"
            esp_file = self.lineEdit_esp_file.text().strip()
            if esp_file:
                values = esp_target.prepare_esp_target(
                    esp_file, itp, os.path.join(project_full_path, "targets", "ligand_liquid", "gas.top"),
                    os.path.join(project_full_path, "targets", "ligand_esp"))
                scale = float(self.lineEdit_esp_scale.text().strip() or "0.001")
                weight = esp_target.esp_weight(values, scale)
                options["esp_target"] = esp_target_block("ligand_esp", weight)
                # Normalizing the target weights would change their balance against the priors.
                options["normalize_weights"] = "0"
                print(f"ESP target: {len(values)} points, weight {weight:.3f}; normalize_weights set to 0")
            else:
                answer = QMessageBox.question(self, "No ESP data", "Without ESP data the charges are restrained "
                                              "only by their priors. Continue?")
                if answer != QMessageBox.Yes:
                    return None
        options["priors_block"] = priors_block(priors)
        if str(getattr(self, "fb_criteria", "1")).strip() in ("1", "1.0"):
            print("Note: with criteria = 1, ForceBalance can stop at the first rejected step of a noisy liquid fit. "
                  "Consider criteria = 2 in the ForceBalance global settings.")
        return options

    def select_esp_file_3(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select ESP data", "./", "ForceBalance qdata (*.txt);;All Files (*)")
        if file_path:
            self.lineEdit_esp_file.setText(file_path)

    def run_compute_esp_3(self):
        project_base = self.lineEdit_project_folder_3.text().strip()
        project_name = self.lineEdit_project_name_3.text().strip()
        pdb_file = self.coordinate_file_Edit_3.text().strip()
        if not project_base or not project_name:
            QMessageBox.warning(self, "Warning", "Please ensure Project Folder and Name are filled.")
            return
        if not pdb_file or not os.path.exists(pdb_file):
            QMessageBox.warning(self, "Warning", "Please select a valid Coordinate (PDB) file.")
            return
        if hasattr(self, "esp_process") and self.esp_process.state() != QProcess.NotRunning:
            QMessageBox.warning(self, "Warning", "An ESP calculation is already running.")
            return
        out_dir = os.path.abspath(os.path.join(project_base, project_name, "esp_qm"))
        os.makedirs(out_dir, exist_ok=True)
        self.esp_output_file = os.path.join(out_dir, "qdata.txt")
        if os.path.exists(self.esp_output_file):
            os.remove(self.esp_output_file)
        arguments = [os.path.join(os.path.abspath(os.getcwd()), "generate_esp.py"),
                     "--pdb", os.path.abspath(pdb_file), "--out", out_dir,
                     "--method", self.comboBox_esp_method.currentText(),
                     "--basis", self.comboBox_esp_basis.currentText(),
                     "--charge", self.lineEdit_esp_charge.text().strip() or "0",
                     "--multiplicity", self.lineEdit_esp_multiplicity.text().strip() or "1",
                     "--threads", str(self.psi4_cpu), "--memory", str(self.psi4_memory)]
        self.esp_log = ""
        self.esp_process = QProcess(self)
        self.esp_process.setWorkingDirectory(out_dir)
        self.esp_process.setProcessChannelMode(QProcess.MergedChannels)
        self.esp_process.readyReadStandardOutput.connect(self.on_esp_output_3)
        self.esp_process.finished.connect(self.on_esp_finished_3)
        self.esp_progress = QProgressDialog("Computing the electrostatic potential with Psi4...", "Cancel", 0, 0, self)
        self.esp_progress.setWindowTitle("ESP Status")
        self.esp_progress.setWindowModality(Qt.WindowModal)
        self.esp_progress.canceled.connect(self.esp_process.kill)
        self.esp_progress.show()
        self.esp_process.start(sys.executable, arguments)

    def on_esp_output_3(self):
        text = self.esp_process.readAllStandardOutput().data().decode('utf-8', errors='ignore')
        if text:
            print(text.strip())
            self.esp_log += text

    def on_esp_finished_3(self, exit_code, exit_status):
        self.esp_progress.canceled.disconnect()
        self.esp_progress.close()
        if exit_status == QProcess.NormalExit and exit_code == 0 and os.path.exists(self.esp_output_file):
            self.lineEdit_esp_file.setText(self.esp_output_file)
            QMessageBox.information(self, "Success", f"ESP data written:\n{self.esp_output_file}")
        else:
            QMessageBox.critical(self, "Error", "The ESP calculation failed:\n" + self.esp_log[-1500:])

    def run_full_workflow_3(self):
        if self.run_generate_data_csv() is False:
            return
        success, working_dir = self.run_generate_fb_lj_in()
        if success:
            try:
                current_dir = os.getcwd()
                temp_dir = os.path.join(current_dir, "temp")
                target_liquid_dir = os.path.join(working_dir, "targets", "ligand_liquid")
                os.makedirs(target_liquid_dir, exist_ok=True)
                for mdp_file in ["gas.mdp", "liquid.mdp"]:
                    source_path = os.path.join(temp_dir, mdp_file)
                    destination_path = os.path.join(target_liquid_dir, mdp_file)
                    if os.path.exists(source_path):
                        if mdp_file == "liquid.mdp":
                            modifier = mdp_settings.write_liquid_mdp(
                                source_path, os.path.join(working_dir, "forcefield", "ligand_lj.itp"),
                                destination_path)
                            print(f"liquid.mdp: vdw-modifier = {modifier or 'as in the template'}")
                        else:
                            shutil.copy(source_path, destination_path)
                        print(f"Copied {mdp_file} to {target_liquid_dir}")
                    else:
                        print(f"Warning: Source file {source_path} not found.")
            except Exception as e:
                QMessageBox.warning(self, "Copy Error", f"Failed to copy mdp files: {str(e)}")
            self.run_forcebalance_exec_lj(working_dir)
    def run_forcebalance_exec_lj(self, working_dir):
        self.fb_log_cache_lj = ""
        from plot_data import LJOutputHandler
        self.lj_handler = LJOutputHandler(working_dir)
        self.fb_process_lj.setWorkingDirectory(working_dir)
        self.fb_process_lj.start("ForceBalance.py", ["lj.in"])
        self.progress_dialog = QProgressDialog("Running FB Liquid Optimization...", "Cancel", 0, 0, self)
        self.progress_dialog.setWindowTitle("LJ Optimization Status")
        self.progress_dialog.setWindowModality(Qt.WindowModal)
        self.progress_dialog.canceled.connect(self.fb_process_lj.kill)
        self.progress_dialog.show()
    def on_fb_lj_output(self):
        data = self.fb_process_lj.readAllStandardOutput().data().decode('utf-8', errors='ignore')
        stderr = self.fb_process_lj.readAllStandardError().data().decode('utf-8', errors='ignore')
        full_output = data + stderr
        if full_output:
            print(full_output.strip())
            self.fb_log_cache_lj += full_output
            if hasattr(self, 'lj_handler'):
                trigger_keywords = ["Iteration", "Total", "Total Gradient", "Calculation Finished", "Objective function rises"]
                if any(kw in full_output for kw in trigger_keywords):
                    self.lj_handler.parse_and_save(self.fb_log_cache_lj)
                    print('#------------lj_handler--process----')
    def on_fb_finished_lj(self, exit_code, exit_status):
        self.on_fb_lj_output()
        if hasattr(self, 'progress_dialog') and self.progress_dialog:
            self.progress_dialog.close()
        self.report_forcebalance("LJ optimization", exit_code, exit_status, self.fb_log_cache_lj)
