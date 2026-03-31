"""Auto-update fragment.glsl (and optionally paint.js) with trained model."""

import os
import re


def inject_model(shader_path, rule_code):
    """
    Inject the nca_rule function into the fragment shader.

    Replaces everything between // NCA_RULE_START and // NCA_RULE_END markers
    (inclusive) with the new rule_code.
    """
    with open(shader_path, "r") as f:
        content = f.read()

    start_marker = "// NCA_RULE_START"
    end_marker = "// NCA_RULE_END"

    start_idx = content.find(start_marker)
    end_idx = content.find(end_marker)

    if start_idx == -1 or end_idx == -1:
        raise ValueError(f"Could not find NCA_RULE markers in {shader_path}")

    # Replace everything between markers (inclusive)
    end_idx += len(end_marker)
    new_content = content[:start_idx] + rule_code + content[end_idx:]

    with open(shader_path, "w") as f:
        f.write(new_content)

    print(f"Injected nca_rule into {shader_path}")


def update_paint_js(paint_js_path, rule_index):
    """Update `const ruleN = X` in paint.js if needed."""
    if not os.path.exists(paint_js_path):
        print(f"Warning: {paint_js_path} not found, skipping paint.js update")
        return

    with open(paint_js_path, "r") as f:
        content = f.read()

    match = re.search(r"const\s+ruleN\s*=\s*(\d+)", content)
    if match:
        current_max = int(match.group(1))
        if rule_index >= current_max:
            new_max = rule_index + 1
            content = re.sub(
                r"const\s+ruleN\s*=\s*\d+",
                f"const ruleN = {new_max}",
                content,
            )
            with open(paint_js_path, "w") as f:
                f.write(content)
            print(f"Updated ruleN to {new_max} in {paint_js_path}")
    else:
        print(f"Warning: could not find 'const ruleN' in {paint_js_path}")
