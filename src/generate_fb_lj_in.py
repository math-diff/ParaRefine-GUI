import os

# Values used when an optional setting is not given (fixed-charge refinement).
DEFAULTS = {
    "constrain_charge": "1",
    "error_tolerance": "1",
    "finite_difference_h": "0.001",
    "priors_block": "",
    "eps0_line": "",
    "esp_target": "",
}


def priors_block(priors):
    """Format ForceBalance prior widths, e.g. {'VDWS': '0.012', 'COUL': '0.05'}."""
    if not priors:
        return ""
    for key, value in priors.items():
        if float(value) <= 0:
            raise ValueError("The prior width of %s must be positive" % key)
    return "priors\n" + "".join("   %s : %s\n" % item for item in priors.items()) + "/priors\n"


def esp_target_block(name, weight):
    """Electrostatic-potential target using ForceBalance's ESP residual without the RESP hyperbola."""
    return ("\n#########electrostatic potential\n$target\nname %s\ntype AbInitio_GMX\ncoords esp.gro\nshots 1\n"
            "energy 0\nforce 0\nresp 1\nw_energy 0\nw_force 0\nw_resp 1\nresp_a 0\nweight %.6f\n"
            "writelevel 1\n$end\n" % (name, weight))


def save_fb_lj_in(output_path, **params):
    template_path = os.path.join(os.getcwd(), "temp", "template.fb_lj")
    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Template file not found: {template_path}")
    with open(template_path, 'r', encoding='utf-8') as f:
        template_content = f.read()
    try:
        final_content = template_content.format(**dict(DEFAULTS, **params))
    except KeyError as e:
        raise KeyError(f"Missing parameter for template placeholder: {str(e)}")
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(final_content)
