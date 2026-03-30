import torch
import torch.nn as nn
import torch.nn.functional as F

CHN = 4  # state channels (fits in one RGBA texture)
N_FILTERS = 6  # perception filters per channel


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
        # Input dim: 2 * (CHN + N_FILTERS * CHN) + 1 bias = 2*(4+24)+1 = 57
        perc_chn = N_FILTERS * CHN
        in_chn = 2 * (CHN + perc_chn)
        self.w = nn.Parameter(torch.randn(CHN, in_chn + 1, 1, 1) * 1e-3)

    def to_rgb(self, x):
        return x[..., :1, :, :] + 0.5

    def forward(self, x, update_rate=1.0):
        # Pad once, then expand for multi-filter grouped conv
        x_padded = F.pad(x, [1, 1, 1, 1], "circular")
        x_expanded = x_padded.repeat(1, N_FILTERS, 1, 1)
        filters = self.filters.repeat_interleave(CHN, dim=0)
        y = F.conv2d(x_expanded, filters, groups=N_FILTERS * CHN)
        y = torch.cat([x, y], 1)  # [B, CHN + N_FILTERS*CHN, H, W]
        y = torch.cat([y, y.abs()], 1)  # double with abs
        w, b = self.w[:, :-1], self.w[:, -1, 0, 0]
        y = F.conv2d(y, w, b)
        if update_rate < 1.0:
            y = y * (torch.rand_like(y) + update_rate).floor()
        return x + y, y


def seed(n, device=None, sz=128):
    """Create random initial states."""
    s = torch.rand(n, CHN, sz, sz) - 0.5
    if device is not None:
        s = s.to(device)
    return s


def to_glsl(ca, rule_index):
    """Export a trained CA as a GLSL rule function (228-param, 6-filter config)."""
    S = 1000.0
    w = (ca.w[:, :, 0, 0] * S).round()  # [CHN, in_chn+1]
    mat4_fmt = "mat4(%s)" % ("%d," * 16)[:-1]

    bias_str = "vec4(%d,%d,%d,%d)" % tuple(w[:, -1].int().tolist())
    scale_str = "%.0e" % (1 / S)
    blocks = w[:, :-1].T.reshape(14, 4, 4)
    mat_strs = [mat4_fmt % tuple(P.ravel().int().tolist()) for P in blocks]

    names = [
        "s", "p0", "p1", "p2", "p3", "p4", "p5",
        "abs(s)", "abs(p0)", "abs(p1)", "abs(p2)", "abs(p3)", "abs(p4)", "abs(p5)",
    ]
    terms = [f"        {m} * {n}" for m, n in zip(mat_strs, names)]
    body = " +\n".join(terms)

    code = (
        f"vec4 rule{rule_index}(vec4 s, vec4 p0, vec4 p1, vec4 p2, vec4 p3, vec4 p4, vec4 p5)\n"
        "{\n"
        f"    return {scale_str} * ({bias_str} +\n"
        f"{body});\n"
        "}"
    )
    return code
