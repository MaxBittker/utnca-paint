"""
uNCA Training Script — runs locally or on Modal.

Usage:
  Local:  python train.py --target path/to/img.jpg --rule-index 5
  Modal:  modal run train.py --target https://url/to/img.jpg --rule-index 5
"""

import argparse
import os
from functools import partial

import numpy as np
import torch
import torch.nn.functional as F

from ca import CA, seed, to_glsl, CHN
from data import load_target, download_texture_pack, imread, to_nchw
from losses import create_ot_loss


def get_device():
    if torch.cuda.is_available():
        return torch.device("cuda")
    elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def train_rule(config, device):
    """
    Core training loop. Returns (trained CA model, GLSL code string).

    config keys:
      target_url, rule_index, num_iters, lr, output_dir,
      texture_pack (bool), pool_size, batch_size
    """
    target_url = config["target_url"]
    rule_index = config["rule_index"]
    num_iters = config.get("num_iters", 2500)
    lr = config.get("lr", 1e-3)
    output_dir = config.get("output_dir", "output")
    pool_size = config.get("pool_size", 256)
    batch_size = config.get("batch_size", 4)

    os.makedirs(output_dir, exist_ok=True)

    if device.type == "cuda":
        torch.backends.cudnn.benchmark = True

    # Load target
    print(f"Loading target: {target_url}")
    img_np, img_t = load_target(target_url, device=device)
    print(f"Target shape: {img_np.shape}")

    # Create model
    ca = CA(device=device).to(device)
    print(f"Param count: {sum(p.numel() for p in ca.parameters())}")

    opt = torch.optim.Adam(ca.parameters(), lr)
    lr_sched = torch.optim.lr_scheduler.MultiStepLR(opt, [1000, 4000], 0.3)

    # Create OT loss once
    texture_loss_f = create_ot_loss(img_t)

    # Pool
    pool = seed(pool_size, device=device)

    loss_log = []
    best_long_loss = float("inf")
    best_long_step = 0
    best_code = None

    for i in range(num_iters):
        batch_idx = np.random.choice(len(pool), batch_size, replace=False)
        x = pool[batch_idx]

        if i % 8 == 0:
            x[:1] = seed(1, device=device)

        step_n = np.random.randint(32, 128)

        torch.autograd.set_grad_enabled(True)
        for _ in range(step_n):
            x, dx = ca(x)
            x.register_hook(partial(F.normalize, dim=[1, 2, 3]))

        loss = texture_loss_f(ca.to_rgb(x))
        reg = (x - x.clamp(-1.0, 1.0)).square().sum()
        total_loss = loss + reg
        total_loss.backward()

        with torch.no_grad():
            for p in ca.parameters():
                p.grad /= p.grad.norm() + 1e-8
            opt.step()
            opt.zero_grad()
            lr_sched.step()
            pool[batch_idx] = x

            loss_log.append(loss.item())

            if i % 10 == 0:
                print(
                    f"\rstep: {len(loss_log)}"
                    f"  loss: {loss.item():.4f}"
                    f"  lr: {lr_sched.get_last_lr()[0]:.2e}",
                    end="",
                    flush=True,
                )

            if i % 64 == 0 and i > 0:
                # Evaluate long-term behaviour
                x_eval = seed(1, device=device)
                for _ in range(3000):
                    x_eval, _ = ca(x_eval)
                long_loss = texture_loss_f(ca.to_rgb(x_eval.clamp(-1, 1)))
                if long_loss < best_long_loss and len(loss_log) - best_long_step > 50:
                    best_long_loss = long_loss.item()
                    best_long_step = len(loss_log)
                    best_code = to_glsl(ca, rule_index)
                    # Save checkpoint
                    ckpt_path = os.path.join(
                        output_dir, f"ca_rule{rule_index}_{len(loss_log):05d}.pt"
                    )
                    torch.save(ca.state_dict(), ckpt_path)
                    print(f"\n[best] step={best_long_step} long_loss={best_long_loss:.4f} -> {ckpt_path}")

    print()

    # Final export
    if best_code is None:
        best_code = to_glsl(ca, rule_index)

    glsl_path = os.path.join(output_dir, f"rule{rule_index}.glsl")
    with open(glsl_path, "w") as f:
        f.write(best_code)
    print(f"GLSL saved to {glsl_path}")

    # Save final state
    final_path = os.path.join(output_dir, f"ca_rule{rule_index}_final.pt")
    torch.save(ca.state_dict(), final_path)
    print(f"Final model saved to {final_path}")

    return ca, best_code


def main_local():
    parser = argparse.ArgumentParser(description="Train uNCA rules locally")
    parser.add_argument("--target", required=True, help="URL or path to target image")
    parser.add_argument("--texture-pack", action="store_true", help="Train on full texture pack")
    parser.add_argument("--rule-index", type=int, default=0, help="Rule index for GLSL export")
    parser.add_argument("--num-iters", type=int, default=2500, help="Training iterations")
    parser.add_argument("--lr", type=float, default=1e-3, help="Learning rate")
    parser.add_argument("--output-dir", default="output", help="Output directory")
    parser.add_argument("--update-shader", action=argparse.BooleanOptionalAction, default=True, help="Auto-update fragment.glsl")
    parser.add_argument("--shader-path", default=os.path.join(os.path.dirname(__file__), "..", "src", "fragment.glsl"), help="Path to fragment.glsl")
    parser.add_argument("--paint-js-path", default=os.path.join(os.path.dirname(__file__), "..", "src", "paint.js"), help="Path to paint.js")
    args = parser.parse_args()

    device = get_device()
    print(f"Using device: {device}")

    if args.texture_pack:
        textures = download_texture_pack()
        for idx, tex_path in enumerate(textures):
            rule_idx = args.rule_index + idx
            print(f"\n{'='*60}")
            print(f"Training rule {rule_idx} from {tex_path}")
            print(f"{'='*60}")
            config = {
                "target_url": tex_path,
                "rule_index": rule_idx,
                "num_iters": args.num_iters,
                "lr": args.lr,
                "output_dir": args.output_dir,
            }
            ca, code = train_rule(config, device)
            if args.update_shader:
                from glsl_inject import inject_rule, update_paint_js
                inject_rule(args.shader_path, code, rule_idx)
                update_paint_js(args.paint_js_path, rule_idx)
    else:
        config = {
            "target_url": args.target,
            "rule_index": args.rule_index,
            "num_iters": args.num_iters,
            "lr": args.lr,
            "output_dir": args.output_dir,
        }
        ca, code = train_rule(config, device)
        if args.update_shader:
            from glsl_inject import inject_rule, update_paint_js
            inject_rule(args.shader_path, code, args.rule_index)
            update_paint_js(args.paint_js_path, args.rule_index)


# ---------------------------------------------------------------------------
# Modal section
# ---------------------------------------------------------------------------
try:
    import modal

    app = modal.App("unca-train")
    image = (
        modal.Image.debian_slim(python_version="3.11")
        .pip_install(
            "torch>=2.0",
            "torchvision>=0.15",
            "numpy",
            "Pillow",
            "requests",
            "einops",
            "geomloss",
            "pykeops",
        )
        .add_local_file("ca.py", "/root/ca.py")
        .add_local_file("losses.py", "/root/losses.py")
        .add_local_file("data.py", "/root/data.py")
        .add_local_file("glsl_inject.py", "/root/glsl_inject.py")
    )
    vol = modal.Volume.from_name("unca-training-data", create_if_missing=True)

    @app.function(gpu="A10G", image=image, volumes={"/data": vol}, timeout=3600)
    def train_on_modal(config_dict):
        import sys
        sys.path.insert(0, "/root")
        from ca import CA, seed, to_glsl
        from data import load_target
        from losses import create_ot_loss

        device = torch.device("cuda")
        config_dict["output_dir"] = "/data/output"
        ca, code = train_rule(config_dict, device)
        vol.commit()
        return code

    @app.local_entrypoint()
    def modal_main(
        target: str = "https://www.robots.ox.ac.uk/~vgg/data/dtd/thumbs/bubbly/bubbly_0101.jpg",
        rule_index: int = 0,
        num_iters: int = 2500,
        lr: float = 1e-3,
        update_shader: bool = True,
        shader_path: str = os.path.join(os.path.dirname(__file__), "..", "src", "fragment.glsl"),
        paint_js_path: str = os.path.join(os.path.dirname(__file__), "..", "src", "paint.js"),
    ):
        config = {
            "target_url": target,
            "rule_index": rule_index,
            "num_iters": num_iters,
            "lr": lr,
        }
        code = train_on_modal.remote(config)
        print("\nGLSL output:")
        print(code)

        # Save locally
        os.makedirs("output", exist_ok=True)
        glsl_path = f"output/rule{rule_index}.glsl"
        with open(glsl_path, "w") as f:
            f.write(code)
        print(f"Saved to {glsl_path}")

        if update_shader:
            from glsl_inject import inject_rule, update_paint_js
            inject_rule(shader_path, code, rule_index)
            update_paint_js(paint_js_path, rule_index)

except ImportError:
    # Modal not installed — local-only mode
    pass


if __name__ == "__main__":
    main_local()
