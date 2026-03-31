"""
uNCA Training Script — multi-species single model.

Usage:
  Local:  python train.py --num-iters 5000
  Modal:  modal run train.py --num-iters 5000
"""

import argparse
import os
from functools import partial

import numpy as np
import torch
import torch.nn.functional as F

from ca import CA, seed, to_glsl, CHN, N_FILTERS, CTRL_CH, N_SPECIES, SPECIES_TEXTURES
from data import load_all_targets, load_species_targets
from losses import create_ot_loss

try:
    import wandb
except ImportError:
    wandb = None


def get_device():
    if torch.cuda.is_available():
        return torch.device("cuda")
    elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def train_multi_species(config, device):
    """
    Train a single CA model on all species. Returns (trained CA model, GLSL code string).

    config keys:
      num_iters, lr, output_dir, pool_size, batch_size, use_wandb
    """
    num_iters = config.get("num_iters", 1500)
    lr = config.get("lr", 1e-3)
    output_dir = config.get("output_dir", "output")
    pool_size = config.get("pool_size", 256)
    batch_size = config.get("batch_size", 4)
    multi_species_batch = config.get("multi_species_batch", False)
    use_wandb = config.get("use_wandb", False) and wandb is not None

    os.makedirs(output_dir, exist_ok=True)

    if device.type == "cuda":
        torch.backends.cudnn.benchmark = True

    # Load species targets
    print(f"Loading targets for species textures {SPECIES_TEXTURES}...")
    targets = load_species_targets(SPECIES_TEXTURES, device=device)
    n_species = len(targets)
    print(f"Loaded {n_species} targets")

    # Create OT loss per species
    loss_fns = []
    for i, (_, img_t) in enumerate(targets):
        loss_fns.append(create_ot_loss(img_t))
        print(f"\rCreated loss for species {i+1}/{n_species}", end="", flush=True)
    print()

    # Create model
    ca = CA(device=device).to(device)
    print(f"Param count: {sum(p.numel() for p in ca.parameters())}")

    if use_wandb:
        wandb.init(
            project="unca-paint",
            config={
                "n_species": n_species,
                "num_iters": num_iters,
                "lr": lr,
                "pool_size": pool_size,
                "batch_size": batch_size,
                "channels": CHN,
                "param_count": sum(p.numel() for p in ca.parameters()),
            },
            name=f"{'msb' if multi_species_batch else 'ssb'}_{n_species}sp_{num_iters}i",
        )
        for i, (img_np, _) in enumerate(targets):
            vis = (img_np * 255).clip(0, 255).astype(np.uint8)
            if vis.ndim == 3 and vis.shape[2] == 1:
                vis = vis[:, :, 0]
            wandb.log({f"targets/species_{i}": wandb.Image(vis)}, step=0)

    opt = torch.optim.Adam(ca.parameters(), lr)
    milestones = [int(num_iters * 0.5), int(num_iters * 0.8)]
    lr_sched = torch.optim.lr_scheduler.MultiStepLR(opt, milestones, 0.3)

    # Per-species state pools
    pools = []
    for species_id in range(n_species):
        pools.append(seed(pool_size, device=device, species_id=species_id))

    loss_log = []
    best_loss = float("inf")
    best_long_loss = float("inf")
    best_long_step = 0
    best_code = None

    for i in range(num_iters):
        step_n = np.random.randint(32, 128)

        if multi_species_batch:
            # One sample per species in each batch
            xs = []
            batch_indices = []
            for sid in range(n_species):
                idx = np.random.choice(len(pools[sid]), 1, replace=False)
                batch_indices.append((sid, idx))
                sample = pools[sid][idx]
                if i % 8 == 0 and sid == i % n_species:
                    sample = seed(1, device=device, species_id=sid)
                xs.append(sample)
            x = torch.cat(xs, dim=0)  # [n_species, CHN, H, W]

            torch.autograd.set_grad_enabled(True)
            for _ in range(step_n):
                x, dx = ca(x)
                x.register_hook(partial(F.normalize, dim=[1, 2, 3]))

            loss = torch.tensor(0.0, device=device)
            for sid in range(n_species):
                loss = loss + loss_fns[sid](
                    ca.to_rgb(x[sid:sid+1])
                )
            loss = loss / n_species
            reg = (x - x.clamp(-1.0, 1.0)).square().sum()
            total_loss = loss + reg
            total_loss.backward()

            with torch.no_grad():
                for p in ca.parameters():
                    p.grad /= p.grad.norm() + 1e-8
                opt.step()
                opt.zero_grad()
                lr_sched.step()
                x = x.clamp(-3.0, 3.0)
                for j, (sid, idx) in enumerate(batch_indices):
                    pools[sid][idx] = x[j:j+1]

                loss_log.append(loss.item())
                best_loss = min(best_loss, loss.item())
                if use_wandb:
                    wandb.log({
                        "train/loss": loss.item(),
                        "train/best_loss": best_loss,
                        "train/reg": reg.item(),
                        "train/lr": lr_sched.get_last_lr()[0],
                        "train/rollout_steps": step_n,
                    }, step=len(loss_log))
        else:
            # Original: random single species per iteration
            species_id = np.random.randint(n_species)
            pool = pools[species_id]
            loss_fn = loss_fns[species_id]

            batch_idx = np.random.choice(len(pool), batch_size, replace=False)
            x = pool[batch_idx]

            if i % 8 == 0:
                x[:1] = seed(1, device=device, species_id=species_id)

            torch.autograd.set_grad_enabled(True)
            for _ in range(step_n):
                x, dx = ca(x)
                x.register_hook(partial(F.normalize, dim=[1, 2, 3]))

            loss = loss_fn(ca.to_rgb(x))
            reg = (x - x.clamp(-1.0, 1.0)).square().sum()
            total_loss = loss + reg
            total_loss.backward()

            with torch.no_grad():
                for p in ca.parameters():
                    p.grad /= p.grad.norm() + 1e-8
                opt.step()
                opt.zero_grad()
                lr_sched.step()
                x = x.clamp(-3.0, 3.0)
                pool[batch_idx] = x
                pools[species_id] = pool

                loss_log.append(loss.item())
                best_loss = min(best_loss, loss.item())
                if use_wandb:
                    wandb.log({
                        "train/loss": loss.item(),
                        "train/best_loss": best_loss,
                        "train/reg": reg.item(),
                        "train/lr": lr_sched.get_last_lr()[0],
                        "train/species": species_id,
                        "train/rollout_steps": step_n,
                    }, step=len(loss_log))

            if i % 10 == 0:
                print(
                    f"\rstep: {len(loss_log)}"
                    f"  species: {species_id}"
                    f"  loss: {loss.item():.4f}"
                    f"  lr: {lr_sched.get_last_lr()[0]:.2e}",
                    end="",
                    flush=True,
                )

            if i % 64 == 0 and i > 0:
                try:
                    with torch.no_grad():
                        # Save checkpoint periodically
                        ckpt_path = os.path.join(
                            output_dir, f"ca_multi_{len(loss_log):05d}.pt"
                        )
                        torch.save(ca.state_dict(), ckpt_path)
                        best_code = to_glsl(ca)
                        print(f"\n[ckpt] step={len(loss_log)} -> {ckpt_path}")

                        if use_wandb:
                            log_data = {}
                            # Generate grid of all species at 500 steps
                            eval_sz = 64
                            grid_imgs = []
                            for sid in range(n_species):
                                x_sp = seed(1, device=device, sz=eval_sz, species_id=sid)
                                for _ in range(500):
                                    x_sp, _ = ca(x_sp)
                                img = (
                                    ca.to_rgb(x_sp.clamp(-1, 1))[0, 0]
                                    .detach().cpu().numpy()
                                )
                                grid_imgs.append(
                                    (img * 255).clip(0, 255).astype(np.uint8)
                                )
                            grid = np.concatenate(grid_imgs, axis=1)
                            log_data["eval/all_species_500steps"] = wandb.Image(grid)

                            batch_sample = (
                                ca.to_rgb(x.clamp(-1, 1))[0, 0]
                                .detach().cpu().numpy()
                            )
                            batch_sample = (
                                (batch_sample * 255).clip(0, 255).astype(np.uint8)
                            )
                            log_data["eval/sample_batch"] = wandb.Image(batch_sample)
                            wandb.log(log_data, step=len(loss_log))
                except (ValueError, RuntimeError) as e:
                    print(f"\n[eval skip] step={len(loss_log)}: {e}")

    print()

    # Final export
    if best_code is None:
        best_code = to_glsl(ca)

    glsl_path = os.path.join(output_dir, "nca_rule.glsl")
    with open(glsl_path, "w") as f:
        f.write(best_code)
    print(f"GLSL saved to {glsl_path}")

    final_path = os.path.join(output_dir, "ca_multi_final.pt")
    torch.save(ca.state_dict(), final_path)
    print(f"Final model saved to {final_path}")

    if use_wandb:
        wandb.summary["best_long_loss"] = best_long_loss
        wandb.summary["best_long_step"] = best_long_step
        wandb.finish()

    return ca, best_code


def main_local():
    parser = argparse.ArgumentParser(description="Train uNCA multi-species model")
    parser.add_argument(
        "--num-iters", type=int, default=1500, help="Training iterations"
    )
    parser.add_argument("--lr", type=float, default=1e-3, help="Learning rate")
    parser.add_argument("--output-dir", default="output", help="Output directory")
    parser.add_argument(
        "--update-shader",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Auto-update fragment.glsl",
    )
    parser.add_argument(
        "--shader-path",
        default=os.path.join(os.path.dirname(__file__), "..", "src", "fragment.glsl"),
        help="Path to fragment.glsl",
    )
    args = parser.parse_args()

    device = get_device()
    print(f"Using device: {device}")

    config = {
        "num_iters": args.num_iters,
        "lr": args.lr,
        "output_dir": args.output_dir,
    }
    ca, code = train_multi_species(config, device)
    if args.update_shader:
        from glsl_inject import inject_model

        inject_model(args.shader_path, code)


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
            "wandb",
        )
        .add_local_file("ca.py", "/root/ca.py")
        .add_local_file("losses.py", "/root/losses.py")
        .add_local_file("data.py", "/root/data.py")
        .add_local_file("glsl_inject.py", "/root/glsl_inject.py")
    )
    vol = modal.Volume.from_name("unca-training-data", create_if_missing=True)

    @app.function(
        gpu="A100",
        image=image,
        volumes={"/data": vol},
        timeout=3600,
        secrets=[modal.Secret.from_name("wandb-secret")],
    )
    def train_on_modal(config_dict):
        import sys

        sys.path.insert(0, "/root")
        from ca import CA, seed, to_glsl
        from data import load_all_targets
        from losses import create_ot_loss

        device = torch.device("cuda")
        config_dict["output_dir"] = "/data/output"
        ca, code = train_multi_species(config_dict, device)
        vol.commit()
        return code

    @app.local_entrypoint()
    def modal_main(
        num_iters: int = 5000,
        lr: float = 1e-3,
        use_wandb: bool = True,
        multi_species_batch: bool = False,
        update_shader: bool = True,
        shader_path: str = os.path.join(
            os.path.dirname(__file__), "..", "src", "fragment.glsl"
        ),
    ):
        config = {
            "num_iters": num_iters,
            "lr": lr,
            "use_wandb": use_wandb,
            "multi_species_batch": multi_species_batch,
        }
        code = train_on_modal.remote(config)
        print("\nGLSL output:")
        print(code)

        os.makedirs("output", exist_ok=True)
        glsl_path = "output/nca_rule.glsl"
        with open(glsl_path, "w") as f:
            f.write(code)
        print(f"Saved to {glsl_path}")

        if update_shader:
            from glsl_inject import inject_model

            inject_model(shader_path, code)

except ImportError:
    # Modal not installed — local-only mode
    pass


if __name__ == "__main__":
    main_local()
