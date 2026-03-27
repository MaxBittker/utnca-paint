import torch
import torch.nn as nn
import torch.nn.functional as F

CHN = 4  # 68-param config: 2 lap + 1 sobel_x + 1 sobel_x.T


def make_filters(device=None):
    """Create the fixed convolution filters (lap, sobel_x, sobel_x.T)."""
    sobel_x = torch.tensor([[-1.0, 0.0, 1.0], [-2.0, 0.0, 2.0], [-1.0, 0.0, 1.0]])
    lap = torch.tensor([[1.0, 2.0, 1.0], [2.0, -12, 2.0], [1.0, 2.0, 1.0]])
    filters = torch.stack([lap, lap, sobel_x, sobel_x.T])[:, None]
    if device is not None:
        filters = filters.to(device)
    return filters


class CA(nn.Module):
    def __init__(self, device=None):
        super().__init__()
        self.register_buffer("filters", make_filters(device))
        self.w = nn.Parameter(torch.randn(CHN, 4 * CHN + 1, 1, 1) * 1e-3)

    def to_rgb(self, x):
        return x[..., :1, :, :] + 0.5

    def forward(self, x, update_rate=1.0):
        y = F.pad(x, [1, 1, 1, 1], "circular")
        y = F.conv2d(y, self.filters, groups=y.shape[1])
        y = torch.cat([x, y], 1)
        y = torch.cat([y, y.abs()], 1)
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
    """Export a trained 68-param CA as a GLSL vec4 rule function."""
    assert len(ca.filters) == CHN == 4, "GLSL export only supports 4-filter (68-param) config"
    S = 1000.0
    w = (ca.w[:, :, 0, 0] * S).round()
    mat4_fmt = "mat4(%s)" % ("%d," * 16)[:-1]
    ws = [
        "%.0e" % (1 / S),
        "vec4(%d,%d,%d,%d)" % tuple(w[:, -1].int().tolist()),
    ] + [mat4_fmt % tuple(P.ravel().int().tolist()) for P in w.T[:-1].reshape(4, 4, 4)]
    code = """vec4 rule%d(vec4 s, vec4 p)
{
    return %s * (%s +
        %s * s +
        %s * p +
        %s * abs(s) +
        %s * abs(p));
}""" % (rule_index, *ws)
    return code
