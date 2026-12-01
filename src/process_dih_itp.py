import os
def save_dihedrals_to_itp(itp_path, dihedral_string, output_path=None):
    if not os.path.exists(itp_path):
        return False, f"Source file not found: {itp_path}"
    if not dihedral_string or not dihedral_string.strip():
        return False, "Dihedral string is empty"
    if output_path is None:
        output_path = itp_path
    target_dihedrals = []
    raw_groups = dihedral_string.split(';')
    for group in raw_groups:
        atoms = group.strip().split()
        if len(atoms) == 4:
            target_dihedrals.append(atoms)
    if not target_dihedrals:
        return False, "No valid dihedrals parsed from input"
    try:
        with open(itp_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except Exception as e:
        return False, f"Read error: {str(e)}"
    new_lines = []
    is_dihedral_section = False
    modified_count = 0
    for line in lines:
        clean_line = line.strip()
        if clean_line.startswith('[') and clean_line.endswith(']'):
            section_name = clean_line[1:-1].strip().lower()
            is_dihedral_section = (section_name == 'dihedrals')
            new_lines.append(line)
            continue
        if is_dihedral_section and clean_line and not clean_line.startswith(';'):
            parts = clean_line.split()
            if len(parts) >= 4:
                file_atoms = parts[:4]
                is_match = False
                for target in target_dihedrals:
                    if file_atoms == target or file_atoms == target[::-1]:
                        is_match = True
                        break
                if is_match:
                    if "; PARM 5 6" not in line:
                        line = line.rstrip('\n') + " ; PARM 5 6\n"
                        modified_count += 1
        new_lines.append(line)
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.writelines(new_lines)
    except Exception as e:
        return False, f"Write error: {str(e)}"
    return True, f"Successfully created {output_path} (Modified {modified_count} lines)"


PERIODIC_TYPES = {"1": "PDIHS", "4": "PIMPDIHS", "9": "PDIHMULS"}


def _targets(dihedral_string):
    groups = [group.split() for group in (dihedral_string or "").split(';')]
    return [group for group in groups if len(group) == 4]


def parse_periodicities(text):
    """'1 2 3' or '1,2,3' -> [1, 2, 3]"""
    values = []
    for item in (text or "").replace(',', ' ').replace(';', ' ').split():
        if not item.isdigit() or int(item) < 1 or int(item) > 6:
            raise ValueError("Periodicities must be integers from 1 to 6")
        if int(item) not in values:
            values.append(int(item))
    return sorted(values)


def _marked_line(body, words):
    return "%s ; %s\n" % (body.rstrip(), words)


def apply_torsion_options(itp_path, dihedral_string, fix_phase=False, periodicities=()):
    """Adjust the marked torsions of an .itp in place, keeping the numbers already in the file.

    fix_phase      refine only the force constants (PARM 6) instead of phase and force constant.
    periodicities  periodic terms every selected torsion should have; missing ones are appended
                   as function type 9 with zero force constant.
    Lines changed or added here are tagged, so that switching an option off undoes it.
    Returns (success, message, parameter types of the refined force constants).
    """
    targets = _targets(dihedral_string)
    if not targets:
        return False, "No valid dihedrals parsed from input", []
    if not os.path.exists(itp_path):
        return False, f"Source file not found: {itp_path}", []
    with open(itp_path, 'r', encoding='utf-8') as handle:
        lines = handle.readlines()

    def torsion_of(atoms):
        for index, target in enumerate(targets):
            if atoms == target or atoms == target[::-1]:
                return index
        return None

    section = ""
    found = {}  # torsion -> line numbers
    for number, line in enumerate(lines):
        clean = line.strip()
        if clean.startswith('['):
            section = clean.strip('[] ').split(']')[0].strip().lower()
            continue
        fields = line.split(';')[0].split()
        if section == 'dihedrals' and len(fields) >= 8 and fields[4] in PERIODIC_TYPES:
            torsion = torsion_of(fields[:4])
            if torsion is not None:
                found.setdefault(torsion, []).append(number)
    missing = [" ".join(targets[i]) for i in range(len(targets)) if i not in found]
    if missing:
        return False, "No periodic dihedral line with parameters for: " + "; ".join(missing), []

    new_lines = list(lines)
    removed, additions, refined_types = set(), {}, []
    for torsion, numbers in found.items():
        torsion_marked = any(("PARM" in lines[n]) for n in numbers)
        multiplicities = set()
        proper = []
        for number in numbers:
            body, _, comment = lines[number].rstrip('\n').partition(';')
            fields = body.split()
            multiplicity = int(float(fields[7]))
            added = "gui-added" in comment
            if added and multiplicity not in periodicities:
                removed.add(number)
                continue
            if fields[4] in ("1", "9"):
                multiplicities.add(multiplicity)
                proper.append(number)
            if added:
                words = "gui-added PARM %s" % ("6" if fix_phase else "5 6")
            elif "gui-fixed-phase" in comment and not fix_phase:
                words = "PARM 5 6"
            elif "PARM 5 6" in comment and fix_phase:
                words = "gui-fixed-phase PARM 6"
            elif not torsion_marked:
                words = "gui-fixed-phase PARM 6" if fix_phase else "PARM 5 6"
            else:
                words = None  # leave other markers as they are
            if words is not None:
                new_lines[number] = _marked_line(body, words)
            marker = new_lines[number].partition(';')[2].split()
            if "PARM" in marker and "6" in marker[marker.index("PARM") + 1:]:
                refined_types.append(PERIODIC_TYPES[fields[4]] + str(multiplicity) + "K")
        wanted = [n for n in periodicities if n not in multiplicities]
        if wanted:
            if not proper:
                return False, "Periodic terms can only be added to proper dihedrals: %s" % " ".join(targets[torsion]), []
            atoms = lines[proper[-1]].split()[:4]
            for multiplicity in wanted:
                body = "%7s%7s%7s%7s      9      0.00      0.00000      %d" % (tuple(atoms) + (multiplicity,))
                additions.setdefault(max(numbers), []).append(
                    _marked_line(body, "gui-added PARM %s" % ("6" if fix_phase else "5 6")))
                refined_types.append("PDIHMULS%dK" % multiplicity)

    output = []
    for number, line in enumerate(new_lines):
        if number not in removed:
            output.append(line if line.endswith('\n') or number == len(new_lines) - 1 else line + '\n')
        if number in additions:
            if output and not output[-1].endswith('\n'):
                output[-1] += '\n'
            output.extend(additions[number])
    if output != lines:
        with open(itp_path, 'w', encoding='utf-8') as handle:
            handle.writelines(output)
    refined_types = sorted(set(refined_types))
    added_count = sum(len(items) for items in additions.values())
    return True, "Torsion options applied (%d term(s) added, %d removed)" % (added_count, len(removed)), refined_types


def has_option_tags(itp_path):
    if not os.path.exists(itp_path):
        return False
    with open(itp_path, 'r', encoding='utf-8') as handle:
        text = handle.read()
    return "gui-added" in text or "gui-fixed-phase" in text
