"""Mark Lennard-Jones (and optionally charge) parameters in a GROMACS .itp for ForceBalance.

Default use appends "; PARM 5 6" style markers to the selected atom types.  Two
optional features are written with ForceBalance EVAL expressions:

* link_scaling: all selected types share one sigma scale factor and one epsilon
  scale factor.  The type of the first listed atom is the free (reference) one.
* charge refinement: atoms of one group share one charge, and the "balancing"
  atoms are computed so that the total molecular charge stays unchanged.
"""
import os
import re

PARTICLE_TYPES = ("A", "D", "V", "S")


def _section_of(line):
    match = re.match(r"^\s*\[\s*([^\]]+?)\s*\]", line)
    return match.group(1) if match else None


def _fields(line):
    return line.split(";")[0].split()


def _parse_ids(text):
    """Atom IDs in the order typed, without repeats."""
    ids = []
    for item in re.split(r"[;,\s]+", text or ""):
        if item and item not in ids:
            ids.append(item)
    return ids


def parse_charge_groups(text):
    """'1; 2 3 4; 5' -> [['1'], ['2', '3', '4'], ['5']]"""
    groups = []
    for chunk in (text or "").split(";"):
        members = [item for item in re.split(r"[,\s]+", chunk.strip()) if item]
        if members:
            groups.append(members)
    return groups


def has_charge_markers(itp_path):
    """True if any line of the [ atoms ] section is marked as a charge parameter."""
    section = None
    with open(itp_path, "r", encoding="utf-8") as handle:
        for line in handle:
            section = _section_of(line) or section
            if section == "atoms" and re.search(r";.*\b(PARM|PRM|EVAL)\b", line) and _fields(line):
                return True
    return False


def _read_topology(lines):
    """Return atom-type rows, atom rows and the molecule name."""
    section = None
    types, atoms, molecules = {}, {}, []
    for number, line in enumerate(lines):
        found = _section_of(line)
        if found:
            section = found
            continue
        fields = _fields(line)
        if not fields or fields[0].startswith("#"):
            continue
        if section == "atomtypes":
            ptype = next((i for i in range(2, len(fields) - 2) if fields[i] in PARTICLE_TYPES), None)
            if ptype is not None:
                types[fields[0]] = {"line": number, "sigma_field": ptype + 1, "epsilon_field": ptype + 2,
                                    "sigma": fields[ptype + 1], "epsilon": fields[ptype + 2]}
        elif section == "moleculetype":
            molecules.append(fields[0])
        elif section == "atoms" and len(fields) >= 7:
            atoms[fields[0]] = {"line": number, "type": fields[1], "charge": float(fields[6])}
    return types, atoms, molecules


def _type_markers(types, sigma_types, epsilon_types, link_scaling):
    """Marker text for every selected atom type."""
    parm = {}
    evaluated = {}
    for selected, key, label in ((sigma_types, "sigma", "VDWS"), (epsilon_types, "epsilon", "VDWT")):
        if not selected:
            continue
        reference = selected[0]
        for name in selected:
            field = types[name]["%s_field" % key]
            if link_scaling and name != reference:
                if float(types[reference][key]) == 0.0:
                    raise ValueError("Cannot scale from atom type %s: its %s is zero. "
                                     "List an atom of another type first." % (reference, key))
                expression = 'PRM["%s:%s"]*%s/%s' % (label, reference, types[name][key], types[reference][key])
                evaluated.setdefault(name, []).append("%d %s" % (field, expression))
            else:
                parm.setdefault(name, []).append(str(field))
    markers = {}
    for name in set(parm) | set(evaluated):
        words = []
        if name in parm:
            words.append("PARM " + " ".join(parm[name]))
        if name in evaluated:
            words.append("EVAL " + " ".join(evaluated[name]))
        markers[name] = " ; " + " ".join(words)
    return markers


def _charge_edits(atoms, molecule, groups, balance):
    """New charge and marker for every atom taking part in the charge fit."""
    if not groups:
        raise ValueError("Enter at least one charge group.")
    if not balance:
        raise ValueError("Enter the balancing atom(s) that keep the total charge unchanged.")
    listed = [atom for group in groups for atom in group] + balance
    unknown = [atom for atom in listed if atom not in atoms]
    if unknown:
        raise ValueError("Atom ID(s) not found in [ atoms ]: %s" % ", ".join(unknown))
    repeated = sorted({atom for atom in listed if listed.count(atom) > 1}, key=int)
    if repeated:
        raise ValueError("Atom ID(s) listed more than once: %s" % ", ".join(repeated))
    leaders = [min(group, key=int) for group in groups]
    first_balance = min(balance, key=int)
    if int(first_balance) < max(int(atom) for atom in leaders):
        raise ValueError("ForceBalance needs every balancing atom to come after the first atom of each charge "
                         "group. Atom %s comes before atom %s; choose a later balancing atom."
                         % (first_balance, max(leaders, key=int)))

    total = sum(entry["charge"] for entry in atoms.values())
    fixed = sum(entry["charge"] for atom, entry in atoms.items() if atom not in listed)
    edits, notes, terms = {}, [], []
    fitted_sum = 0.0
    for group, leader in zip(groups, leaders):
        values = [atoms[atom]["charge"] for atom in group]
        mean = sum(values) / len(values)
        if max(values) - min(values) > 1e-4:
            notes.append("Atoms %s had different charges; their average %.6f is used." % (", ".join(group), mean))
        fitted_sum += mean * len(group)
        name = 'PRM["COUL:%s-%s"]' % (molecule, leader)
        terms.append("-%s%s" % ("%d*" % len(group) if len(group) > 1 else "", name))
        for atom in group:
            marker = "PARM 6" if atom == leader else "EVAL 6 %s" % name
            edits[atom] = (mean, marker)
    rest = total - fixed
    value = (rest - fitted_sum) / len(balance)
    old = [atoms[atom]["charge"] for atom in balance]
    if max(abs(item - value) for item in old) > 1e-4:
        notes.append("Balancing atom(s) %s now start at %.6f." % (", ".join(balance), value))
    expression = ("%.10f" % rest if abs(rest) > 5e-9 else "") + "".join(terms)
    if len(balance) > 1:
        expression = "(%s)/%d" % (expression, len(balance))
    for atom in balance:
        edits[atom] = (value, "EVAL 6 %s" % expression)
    return edits, notes


def _with_charge(line, charge, marker):
    """Replace the charge column, drop the old comment and append the marker."""
    body = line.rstrip("\n").split(";")[0].rstrip()
    column = list(re.finditer(r"\S+", body))[6]
    body = body[:column.start()] + "%.10f" % charge + body[column.end():]
    return "%s ; %s\n" % (body, marker)


def save_lj_itp(itp_file_path, output_file_path, sigma_input_str, epsilon_input_str,
                link_scaling=False, charge_groups_str="", balance_str="", refine_charges=False):
    if not os.path.exists(itp_file_path):
        return False, f"File not found: {itp_file_path}"
    try:
        with open(itp_file_path, 'r', encoding='utf-8') as handle:
            lines = handle.readlines()
        types, atoms, molecules = _read_topology(lines)

        def selected_types(text):
            names = []
            for atom_id in _parse_ids(text):
                if atom_id in atoms:
                    name = atoms[atom_id]["type"]
                    if name in types and name not in names:
                        names.append(name)
            return names

        sigma_types = selected_types(sigma_input_str)
        epsilon_types = selected_types(epsilon_input_str)
        markers = _type_markers(types, sigma_types, epsilon_types, link_scaling)
        new_lines = list(lines)
        for name, marker in markers.items():
            number = types[name]["line"]
            new_lines[number] = new_lines[number].rstrip('\n') + marker + "\n"
        notes = []

        if refine_charges:
            if len(molecules) != 1:
                raise ValueError("Charge refinement needs exactly one [ moleculetype ] in the file.")
            edits, notes = _charge_edits(atoms, molecules[0], parse_charge_groups(charge_groups_str),
                                         _parse_ids(balance_str))
            for atom_id, (charge, marker) in edits.items():
                number = atoms[atom_id]["line"]
                new_lines[number] = _with_charge(lines[number], charge, marker)
        elif not markers:
            return False, "None of the atom IDs matched an atom type, so nothing was marked."

        if link_scaling:
            # ForceBalance can only refer to a parameter defined on an earlier line.
            references = [selected[0] for selected in (sigma_types, epsilon_types) if selected]
            numbers = sorted(types[name]["line"] for name in set(references))
            first = min(entry["line"] for entry in types.values())
            moved = [new_lines[number] for number in numbers]
            for number in reversed(numbers):
                del new_lines[number]
            new_lines[first:first] = moved

        with open(output_file_path, 'w', encoding='utf-8') as handle:
            handle.writelines(new_lines)
        message = f"Successfully created {os.path.basename(output_file_path)}"
        if notes:
            message += "\n" + "\n".join(notes)
        return True, message
    except Exception as e:
        return False, f"Error processing file: {str(e)}"
