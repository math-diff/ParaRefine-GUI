import os


def _parse_points(text):
    """'(298.15,1,776.69);(308.15,1,765.4)' -> [[T, P, value], ...]"""
    points = []
    if text:
        for item in text.strip().split(';'):
            vals = item.replace('(', '').replace(')', '').split(',')
            if len(vals) == 3:
                points.append([v.strip() for v in vals])
    return points


def save_data_csv(density_input, hvap_input, template_path, output_path, rho_denom="7.8", hvap_denom="0.3",
                  eps0_input="", eps0_denom=""):
    try:
        densities = _parse_points(density_input)
        hvaps = {(t, p): value for t, p, value in _parse_points(hvap_input)}
        dielectrics = {(t, p): value for t, p, value in _parse_points(eps0_input)}
        if eps0_input.strip() and not dielectrics:
            return False, "Dielectric constant must be entered as (T,P,value)"
        if hvap_input and hvap_input.strip() and not hvaps:
            return False, "Enthalpy of vaporization must be entered as (T,P,value)"
        points = {(t, p) for t, p, _ in densities}
        for label, given in (("enthalpy of vaporization", hvaps), ("dielectric constant", dielectrics)):
            unmatched = set(given) - points
            if unmatched:
                return False, "No density point at the T,P of the %s: %s" % (label, sorted(unmatched))
        if not os.path.exists(template_path):
            return False, f"Template not found: {template_path}"
        with open(template_path, 'r', encoding='utf-8') as f:
            template_content = f.read()
        parts = template_content.split("# data")
        if len(parts) < 2:
            return False, "Invalid template format: '# data' section not found"
        header_section = parts[0] + "# data\n"
        data_line_template = parts[1].strip()
        header_section = header_section.replace("{rho_denom}", str(rho_denom)).replace("{hvap_denom}", str(hvap_denom))
        if dielectrics:
            if not str(eps0_denom).strip():
                # Default scale: 5 % of the first experimental value.
                eps0_denom = "%.2g" % (0.05 * float(next(iter(dielectrics.values()))))
            header_section = header_section.replace("#header define", "global,eps0_denom,%s\n#header define" % eps0_denom)
            header_section = header_section.replace(",mbar", ",eps0,eps0_wt,mbar")
            data_line_template = data_line_template.replace(",FALSE", ",{eps0},{eps0_wt},FALSE")
        final_data_lines = []
        for d in densities:
            t_val, p_val, rho_val = d
            key = (t_val, p_val)
            line = data_line_template.replace("{temp}", t_val) \
                                     .replace("{pressure}", p_val) \
                                     .replace("{rho}", rho_val) \
                                     .replace("{hvap}", hvaps.get(key, "0.0")) \
                                     .replace("{hvap_wt}", "1.0" if key in hvaps or not hvaps else "0.0") \
                                     .replace("{eps0}", dielectrics.get(key, "0.0")) \
                                     .replace("{eps0_wt}", "1.0" if key in dielectrics else "0.0")
            final_data_lines.append(line)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(header_section)
            f.write("\n".join(final_data_lines))
            f.write("\n")
        return True, "Success"
    except Exception as e:
        return False, str(e)
