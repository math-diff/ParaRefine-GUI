import os, re
from PyQt5.QtWidgets import QFileDialog, QMessageBox
import plot_score, plot_grad, plot_rmsd
import plot_vib, plot_dih_energy
import plot_den_hvap
import plot_style


class AnalyzeLogic:
    """Analyze tab: plots the data files the GUI writes during fits, in the style of the paper figures.

    Every figure is saved next to its data as PNG and PDF. Vibration mode and Density & Hvap accept several files
    (separated by ';'): the vibration panels are stacked with a shared scale (for example the first and the last
    iteration), and the liquid runs are overlaid in one figure. An EnergyCompare.txt from a dihedral project is
    drawn as a 2D energy map or a 1D profile, depending on the number of scanned dihedrals.
    """

    def _select_file(self, line_edit, file_filter):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select File", "./", file_filter)
        if file_path:
            line_edit.setText(file_path)

    def _select_files(self, line_edit, title, file_filter):
        file_paths, _ = QFileDialog.getOpenFileNames(self, title, "./", file_filter)
        if file_paths:
            line_edit.setText(";".join(file_paths))

    def select_analyze_score_file(self):
        self._select_file(self.lineEdit_Score, "data Files (*.data);;All Files (*)")

    def select_analyze_grad_file(self):
        self._select_file(self.lineEdit_Grad, "data Files (*.data);;All Files (*)")

    def select_analyze_rmsd_file(self):
        self._select_file(self.lineEdit_rmsd, "data Files (*.data);;All Files (*)")

    def select_analyze_vib_mode_file(self):
        self._select_files(self.lineEdit_vibration_mode,
                           "Select one or more vib-NNNN.data files (e.g. the first and the last iteration)",
                           "data Files (*.data);;All Files (*)")

    def select_analyze_energy_diff_file(self):
        self._select_file(self.lineEdit_energy_difference, "txt Files (*.txt);;All Files (*)")

    def select_analyze_density_hvap_file(self):
        self._select_files(self.lineEdit_density_hvap,
                           "Select one density-hvap-NNNN.data file per run (several runs are overlaid)",
                           "data Files (*.data);;All Files (*)")

    @staticmethod
    def _existing(paths):
        missing = [path for path in paths if not os.path.exists(path)]
        return [path for path in paths if os.path.exists(path)], missing

    def run_plot(self):
        score_path = self.lineEdit_Score.text().strip()
        grad_path = self.lineEdit_Grad.text().strip()
        rmsd_path = self.lineEdit_rmsd.text().strip()
        vib_paths = plot_style.split_paths(self.lineEdit_vibration_mode.text())
        energy_diff_path = self.lineEdit_energy_difference.text().strip()
        density_hvap_paths = plot_style.split_paths(self.lineEdit_density_hvap.text())
        if not any([score_path, grad_path, rmsd_path, vib_paths, energy_diff_path, density_hvap_paths]):
            QMessageBox.warning(self, "Warning", "Please select at least one file path.")
            return
        if score_path and os.path.exists(score_path):
            try:
                print(f"Plotting Score: {score_path}")
                plot_score.plot_and_save(score_path)
            except Exception as e:
                QMessageBox.critical(self, "Score Plot Error", str(e))
        if grad_path and os.path.exists(grad_path):
            try:
                print(f"Plotting Grad: {grad_path}")
                plot_grad.plot_gradient(grad_path)
            except Exception as e:
                QMessageBox.critical(self, "Grad Plot Error", str(e))
        if rmsd_path and os.path.exists(rmsd_path):
            try:
                save_path = os.path.join(os.path.dirname(rmsd_path), 'bond_angle_rmsd.png')
                print(f"Plotting RMSD: {rmsd_path}")
                plot_rmsd.plot_molecular_data(rmsd_path, output_filename=save_path)
            except Exception as e:
                QMessageBox.critical(self, "RMSD Plot Error", f"Failed to plot RMSD:\n{str(e)}")
        if vib_paths:
            paths, missing = self._existing(vib_paths)
            if missing:
                QMessageBox.warning(self, "Vib Plot", "File(s) not found:\n" + "\n".join(missing))
            if paths:
                try:
                    numbers = [re.search(r'(\d+)', os.path.basename(path)) for path in paths]
                    if all(numbers):
                        indices = sorted({match.group(1) for match in numbers}, key=int)
                        save_name = "vib-difference-" + "-".join(indices) + ".png"
                    else:
                        save_name = "vib-difference.png"
                    save_path = os.path.join(os.path.dirname(paths[-1]), save_name)
                    print(f"Plotting Vibration: {'; '.join(paths)}")
                    plot_vib.plot_difference_bar(paths, save_path)
                except Exception as e:
                    QMessageBox.critical(self, "Vib Plot Error", f"Failed to plot Vibration:\n{str(e)}")
        if energy_diff_path and os.path.exists(energy_diff_path):
            try:
                save_path = os.path.join(os.path.dirname(energy_diff_path), 'dih_energy.png')
                print(f"Plotting Energy Difference: {energy_diff_path}")
                plot_dih_energy.plot_energy(energy_diff_path, save_path)
            except Exception as e:
                QMessageBox.critical(self, "Energy Plot Error", f"Failed to plot Energy Difference:\n{str(e)}")
        if density_hvap_paths:
            paths, missing = self._existing(density_hvap_paths)
            if missing:
                QMessageBox.warning(self, "Density Plot", "File(s) not found:\n" + "\n".join(missing))
            if paths:
                try:
                    name = 'liquid_properties.png' if len(paths) > 1 else 'density_hvap.png'
                    save_path = os.path.join(os.path.dirname(paths[0]), name)
                    print(f"Plotting Density & Hvap: {'; '.join(paths)}")
                    plot_den_hvap.plot_data(paths, output_filename=save_path)
                except Exception as e:
                    QMessageBox.critical(self, "Density Plot Error", f"Failed to plot Density & Hvap:\n{str(e)}")
