"""Auto-update fragment.glsl (and optionally paint.js) with trained rules."""

import os
import re


def inject_rule(shader_path, rule_code, rule_index):
    """
    Inject a rule function into the fragment shader.

    - If an uncommented `vec4 ruleN(...)` already exists, replace it.
    - Otherwise, insert before `hash43`.
    - Uncomment the dispatch line `ds = ruleN(s, p)` if commented out.
    """
    with open(shader_path, "r") as f:
        lines = f.readlines()

    func_name = f"rule{rule_index}"
    func_pattern = re.compile(rf"^vec4\s+{func_name}\s*\(")
    hash43_pattern = re.compile(r"^vec4\s+hash43\s*\(")
    dispatch_pattern = re.compile(
        rf"^\s*//\s*ds\s*=\s*{func_name}\s*\(\s*s\s*,\s*p\s*\)\s*;"
    )
    dispatch_active_pattern = re.compile(
        rf"^\s*ds\s*=\s*{func_name}\s*\(\s*s\s*,\s*p\s*\)\s*;"
    )

    # Find existing uncommented rule function
    func_start = None
    func_end = None
    for i, line in enumerate(lines):
        if func_pattern.match(line):
            func_start = i
            # Find the closing brace
            brace_count = 0
            for j in range(i, len(lines)):
                brace_count += lines[j].count("{") - lines[j].count("}")
                if brace_count == 0 and "{" in "".join(lines[i : j + 1]):
                    func_end = j
                    break
            break

    rule_lines = [l + "\n" for l in rule_code.split("\n")]

    if func_start is not None and func_end is not None:
        # Replace existing function
        lines[func_start : func_end + 1] = rule_lines
    else:
        # Insert before hash43
        insert_at = None
        for i, line in enumerate(lines):
            if hash43_pattern.match(line):
                insert_at = i
                break
        if insert_at is not None:
            lines[insert_at:insert_at] = rule_lines + ["\n"]
        else:
            # Fallback: append before main()
            for i, line in enumerate(lines):
                if line.strip().startswith("void main()"):
                    insert_at = i
                    break
            if insert_at is not None:
                lines[insert_at:insert_at] = rule_lines + ["\n"]
            else:
                raise ValueError("Could not find insertion point in shader")

    # Uncomment dispatch line if commented out
    for i, line in enumerate(lines):
        if dispatch_pattern.match(line):
            # Uncomment: remove leading // but keep indentation
            lines[i] = re.sub(r"//\s*", "", line, count=1)
            break

    with open(shader_path, "w") as f:
        f.writelines(lines)

    print(f"Injected {func_name} into {shader_path}")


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
