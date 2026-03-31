import math

import torch
import torch.nn as nn
import torch.nn.functional as F

CHN = 8  # state channels (split across two RGBA textures)
CTRL_CH = 1  # control channel index (green of first texture)
N_SPECIES = 8
SPECIES_TEXTURES = [9, 7, 6, 3, 27, 31, 19, 14]  # texture indices for each species
N_FILTERS = 6  # perception filters per channel
CTRL_FREQS = [1, 2, 4, 8]  # fourier frequencies for control encoding
N_CTRL_FEAT = 2 * len(CTRL_FREQS)  # sin + cos per frequency = 8


def make_filters(device=None):
    """Create the fixed convolution filter bank (6 diverse 3x3 filters)."""
    lap_w = torch.tensor([[1.0, 2.0, 1.0], [2.0, -12.0, 2.0], [1.0, 2.0, 1.0]])
    sobel_x = torch.tensor([[-1.0, 0.0, 1.0], [-2.0, 0.0, 2.0], [-1.0, 0.0, 1.0]])
    sobel_y = torch.tensor([[-1.0, -2.0, -1.0], [0.0, 0.0, 0.0], [1.0, 2.0, 1.0]])
    diag_a = torch.tensor([[0.0, 1.0, 2.0], [-1.0, 0.0, 1.0], [-2.0, -1.0, 0.0]])
    diag_b = torch.tensor([[-2.0, -1.0, 0.0], [-1.0, 0.0, 1.0], [0.0, 1.0, 2.0]])
    lap_s = torch.tensor([[0.0, 1.0, 0.0], [1.0, -4.0, 1.0], [0.0, 1.0, 0.0]])
    filters = torch.stack([lap_w, sobel_x, sobel_y, diag_a, diag_b, lap_s])[:, None]
    if device is not None:
        filters = filters.to(device)
    return filters


class CA(nn.Module):
    def __init__(self, device=None):
        super().__init__()
        self.register_buffer("filters", make_filters(device))
        # Input layout: [base(56), abs(56), ctrl*base(56), fourier(8), bias(1)]
        # base = CHN + N_FILTERS*CHN = 8+48 = 56
        # Total: 56 + 56 + 56 + 8 + 1 = 177
        perc_chn = N_FILTERS * CHN
        base_chn = CHN + perc_chn  # 56
        in_chn = 3 * base_chn + N_CTRL_FEAT  # 176
        self.w = nn.Parameter(torch.randn(CHN, in_chn + 1, 1, 1) * 1e-3)
        # Mask to zero out control channel delta
        ctrl_mask = torch.ones(1, CHN, 1, 1)
        ctrl_mask[0, CTRL_CH, 0, 0] = 0.0
        self.register_buffer("ctrl_mask", ctrl_mask)

    def to_rgb(self, x):
        return x[..., :1, :, :] + 0.5

    def _ctrl_fourier(self, x):
        """Compute fourier features of the control channel."""
        ctrl = x[:, CTRL_CH : CTRL_CH + 1]  # [B, 1, H, W]
        feats = []
        for f in CTRL_FREQS:
            feats.append(torch.sin(f * math.pi * ctrl))
            feats.append(torch.cos(f * math.pi * ctrl))
        return torch.cat(feats, dim=1)  # [B, N_CTRL_FEAT, H, W]

    @staticmethod
    def _quantize_ste(w, scale=1000.0):
        """Quantize weights with straight-through estimator for gradients."""
        w_q = (w * scale).round() / scale
        return w + (w_q - w).detach()  # forward: quantized, backward: full precision

    def forward(self, x, update_rate=1.0):
        # Pad once, then expand for multi-filter grouped conv
        x_padded = F.pad(x, [1, 1, 1, 1], "circular")
        x_expanded = x_padded.repeat(1, N_FILTERS, 1, 1)
        filters = self.filters.repeat_interleave(CHN, dim=0)
        y = F.conv2d(x_expanded, filters, groups=N_FILTERS * CHN)
        y_base = torch.cat([x, y], 1)  # [B, 56, H, W]
        ctrl = x[:, CTRL_CH : CTRL_CH + 1]  # [B, 1, H, W]
        # base + abs + ctrl-modulated + fourier = species-dependent spatial dynamics
        y = torch.cat([y_base, y_base.abs(), y_base * ctrl, self._ctrl_fourier(x)], 1)
        # Use quantized weights (straight-through estimator) to match GLSL precision
        w_q = self._quantize_ste(self.w)
        w, b = w_q[:, :-1], w_q[:, -1, 0, 0]
        y = F.conv2d(y, w, b)
        # Zero out control channel delta — NCA cannot modify control channel
        y = y * self.ctrl_mask
        if update_rate < 1.0:
            y = y * (torch.rand_like(y) + update_rate).floor()
        result = x + y
        result = result.clamp(-3.0, 3.0)  # match GLSL per-step clamp
        return result, y


def seed(n, device=None, sz=128, species_id=0):
    """Create random initial states with control channel set for given species."""
    s = torch.rand(n, CHN, sz, sz) - 0.5
    # Centered encoding: map species_id to [-0.97, 0.97] so abs() creates V-shape
    s[:, CTRL_CH] = (2.0 * species_id + 1.0 - N_SPECIES) / N_SPECIES
    if device is not None:
        s = s.to(device)
    return s


def to_glsl(ca):
    """Export a trained CA as a GLSL nca_rule function with ctrl modulation."""
    S = 1000.0
    w = (ca.w[:, :, 0, 0] * S).round()  # [CHN, in_chn+1]
    mat4_fmt = "mat4(%s)" % ("%d," * 16)[:-1]
    scale_str = "%.0e" % (1 / S)

    n_tex = CHN // 4  # number of RGBA textures
    tex_labels = ["lo", "hi"] if n_tex == 2 else ["lo", "mid", "hi"][:n_tex]

    # Split weights into per-texture output groups
    w_parts = [w[i * 4 : (i + 1) * 4] for i in range(n_tex)]
    bias_strs = [
        "vec4(%d,%d,%d,%d)" % tuple(wp[:, -1].int().tolist()) for wp in w_parts
    ]
    in_chn = w.shape[1] - 1
    n_blocks = in_chn // 4
    blocks_per_part = [
        wp[:, :-1].T.reshape(n_blocks, 4, 4) for wp in w_parts
    ]
    mat_strs_per_part = [
        [mat4_fmt % tuple(P.ravel().int().tolist()) for P in blocks]
        for blocks in blocks_per_part
    ]

    # Input names: base + abs + ctrl-modulated + fourier
    base_names = []
    for prefix in ["s"] + [f"p{i}" for i in range(N_FILTERS)]:
        for lbl in tex_labels:
            base_names.append(f"{prefix}_{lbl}")
    mod_names = [f"m_{n}" for n in base_names]
    names = base_names + [f"abs({n})" for n in base_names] + mod_names + ["cf_a", "cf_b"]

    # Build per-output terms
    bodies = []
    for part_idx in range(n_tex):
        terms = [f"        {m} * {n}" for m, n in zip(mat_strs_per_part[part_idx], names)]
        bodies.append(" +\n".join(terms))

    mod_lines = "\n".join(f"    vec4 m_{n} = {n} * ctrl;" for n in base_names)

    # Fourier features: interleaved sin/cos matching Python order
    # Python: [sin(f0), cos(f0), sin(f1), cos(f1), sin(f2), cos(f2), sin(f3), cos(f3)]
    pi = "3.14159"
    cf_a_args = ", ".join(
        f"{func}(ctrl * {CTRL_FREQS[i]}.0 * {pi})"
        for i in range(2) for func in ["sin", "cos"]
    )
    cf_b_args = ", ".join(
        f"{func}(ctrl * {CTRL_FREQS[i]}.0 * {pi})"
        for i in range(2, 4) for func in ["sin", "cos"]
    )

    # Build function signature
    base_params = ", ".join(f"vec4 {n}" for n in base_names)
    out_params = ", ".join(f"out vec4 d_{lbl}" for lbl in tex_labels)

    # Build output assignments
    out_lines = "\n".join(
        f"    d_{lbl} = {scale_str} * ({bias_strs[i]} +\n{bodies[i]});"
        for i, lbl in enumerate(tex_labels)
    )

    code = (
        "// NCA_RULE_START\n"
        f"void nca_rule({base_params},\n"
        f"              {out_params})\n"
        "{\n"
        "    float ctrl = s_lo.g;\n"
        f"    vec4 cf_a = vec4({cf_a_args});\n"
        f"    vec4 cf_b = vec4({cf_b_args});\n"
        f"{mod_lines}\n"
        f"{out_lines}\n"
        "}\n"
        "// NCA_RULE_END"
    )
    return code
