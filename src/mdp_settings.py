"""Match the Lennard-Jones cut-off treatment of liquid.mdp to the force-field family."""
import re


def lj_modifier(itp_path):
    """'Force-switch' for CHARMM-type topologies, 'Potential-shift' for others (AMBER/GAFF, OPLS, ...).

    The family is read from [ defaults ]: CHARMM uses combination rule 2 with unscaled 1-4 interactions.
    Returns None if the file has no [ defaults ] section.
    """
    section = ""
    with open(itp_path, "r", encoding="utf-8") as handle:
        for line in handle:
            heading = re.match(r"^\s*\[\s*([^\]]+?)\s*\]", line)
            if heading:
                section = heading.group(1)
                continue
            fields = line.split(";")[0].split()
            if section == "defaults" and len(fields) >= 2 and not fields[0].startswith("#"):
                fudge = [float(value) for value in fields[3:5]]
                charmm = fields[1] == "2" and len(fudge) == 2 and all(abs(value - 1.0) < 1e-4 for value in fudge)
                return "Force-switch" if charmm else "Potential-shift"
    return None


def write_liquid_mdp(template_path, itp_path, output_path):
    """Copy the liquid .mdp template with the matching vdw-modifier; return the modifier used."""
    with open(template_path, "r", encoding="utf-8") as handle:
        text = handle.read()
    modifier = lj_modifier(itp_path)
    if modifier:
        text = re.sub(r"(?m)^(vdw-modifier\s*=\s*)[A-Za-z-]+", lambda match: match.group(1) + modifier, text)
    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return modifier
