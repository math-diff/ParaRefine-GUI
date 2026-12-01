"""Turn the prior widths entered in "Forcebalance Global Setting" into a ForceBalance priors block.

Only filled-in fields are written; ForceBalance uses its default width for the rest.
"""
import os
import re

# Fields of the settings dialog.  PDIHSB / PDIHSK stand for the periodic dihedral terms of every periodicity.
FIELDS = ("BONDSB", "BONDSK", "ANGLESB", "ANGLESK", "PDIHSB", "PDIHSK", "VDWS", "VDWT", "COUL")
# ForceBalance parameter type of a periodic dihedral line, by function type.
DIHEDRAL_TYPES = {"1": "PDIHS", "4": "PIMPDIHS", "9": "PDIHMULS"}


def marked_dihedral_types(itp_path):
    """Parameter types of the refined periodic dihedral terms: (phase types, force-constant types)."""
    phase, constant = set(), set()
    if not itp_path or not os.path.exists(itp_path):
        return [], []
    section = ""
    with open(itp_path, "r", encoding="utf-8") as handle:
        for line in handle:
            heading = re.match(r"^\s*\[\s*([^\]]+?)\s*\]", line)
            if heading:
                section = heading.group(1)
                continue
            body, _, comment = line.partition(";")
            fields = body.split()
            words = comment.split()
            if section != "dihedrals" or len(fields) < 8 or fields[4] not in DIHEDRAL_TYPES:
                continue
            marker = next((i for i, word in enumerate(words) if word in ("PARM", "PRM")), None)
            if marker is None:
                continue
            marked = []
            for word in words[marker + 1:]:
                if not word.isdigit():
                    break
                marked.append(word)
            name = DIHEDRAL_TYPES[fields[4]] + str(int(float(fields[7])))
            if "5" in marked:
                phase.add(name + "B")
            if "6" in marked:
                constant.add(name + "K")
    return sorted(phase), sorted(constant)


def priors_for(settings, names=(), itp_path=None):
    """Priors for one fit.

    settings  {field: text} from the settings dialog; empty fields are skipped.
    names     fields that are written as they are (e.g. 'BONDSK', 'VDWS').
    itp_path  force-field file; the dihedral fields are expanded to the terms refined in it.
    """
    priors = {name: settings[name] for name in names if str(settings.get(name, "")).strip()}
    if itp_path:
        for field, types in zip(("PDIHSB", "PDIHSK"), marked_dihedral_types(itp_path)):
            if str(settings.get(field, "")).strip():
                priors.update({name: settings[field] for name in types})
    return priors
