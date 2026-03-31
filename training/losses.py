import torch
import torch.nn.functional as F

try:
    from torchvision.transforms.functional import gaussian_blur
except ImportError:
    from torchvision.transforms.functional_tensor import gaussian_blur


def calc_styles_ot(img, ksize, leveln):
    """Extract multi-scale unsharp-masked patch distributions."""
    levels = []
    for i in range(leveln):
        blured = gaussian_blur(img, [5, 5], [1, 1])
        unsharp = img + (img - blured) * 2.0
        win = F.unfold(unsharp, ksize).permute(0, 2, 1).contiguous()
        levels.append(win)
        if i < leveln - 1:
            img = blured[:, :, ::2, ::2]
    return levels


def subsample(x, n=2048):
    if x.shape[1] > n:
        idx = torch.multinomial(torch.ones(x.shape[1], device=x.device), n)
        x = x[:, idx]
    return x


def create_ot_loss(target_img, ksize=5, leveln=5):
    """Create an OT texture loss function against target_img (NCHW tensor)."""
    from geomloss import SamplesLoss

    opt_f = SamplesLoss(backend="tensorized")
    target_style = calc_styles_ot(target_img, ksize, leveln)

    def loss_f(imgs):
        xs = calc_styles_ot(imgs, ksize, leveln)
        loss = 0.0
        for x, y in zip(xs, target_style):
            x, y = subsample(x, 1024), subsample(y, 1024 * 2)
            y = y.repeat(x.shape[0], 1, 1)
            loss += opt_f(x, y).mean()
        return loss

    return loss_f
