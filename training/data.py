import io
import os
import zipfile

import numpy as np
import PIL.Image
import PIL.ImageOps
import requests
import torch

TEXTURES_URL = "https://github.com/google-research/self-organising-systems/raw/master/assets/muNCA/textures.zip"


def imread(url, max_size=None, fixed_size=None, mode=None):
    """Load an image from a URL or file path, returning a float32 numpy array."""
    if url.startswith(("http:", "https:")):
        headers = {
            "User-Agent": "uNCA-train/1.0 (https://github.com; training script)"
        }
        r = requests.get(url, headers=headers)
        r.raise_for_status()
        f = io.BytesIO(r.content)
    else:
        f = url
    img = PIL.Image.open(f)
    if max_size is not None:
        img.thumbnail((max_size, max_size), PIL.Image.LANCZOS)
    if fixed_size is not None:
        img = PIL.ImageOps.fit(img, (fixed_size, fixed_size), PIL.Image.LANCZOS)
    if mode is not None:
        img = img.convert(mode)
        img = PIL.ImageOps.equalize(img)
    img = np.float32(img) / 255.0
    return img


def to_nchw(img, device=None):
    """Convert HWC numpy/tensor to NCHW tensor."""
    img = torch.as_tensor(img)
    if len(img.shape) == 3:
        img = img[None, ...]
    img = img.permute(0, 3, 1, 2)
    if device is not None:
        img = img.to(device)
    return img


def load_target(url_or_path, device=None, size=128):
    """Load a target image as grayscale, return (numpy HWC, torch NCHW)."""
    img_np = imread(url_or_path, max_size=size, fixed_size=size, mode="L")
    img_np = img_np.reshape(size, size, 1)
    img_t = to_nchw(img_np, device=device)
    return img_np, img_t


def load_all_targets(device=None, size=128):
    """Load all textures from the texture pack, returning list of (numpy, tensor) pairs."""
    textures = download_texture_pack()
    targets = []
    for tex_path in textures:
        img_np, img_t = load_target(tex_path, device=device, size=size)
        targets.append((img_np, img_t))
    return targets


def load_species_targets(texture_indices, device=None, size=128):
    """Load specific textures by index, returning list of (numpy, tensor) pairs."""
    textures = download_texture_pack()
    targets = []
    for idx in texture_indices:
        img_np, img_t = load_target(textures[idx], device=device, size=size)
        targets.append((img_np, img_t))
    return targets


def download_texture_pack(dest_dir="textures", url=TEXTURES_URL):
    """Download and extract the texture pack. Returns list of image paths."""
    if os.path.isdir(dest_dir) and os.listdir(dest_dir):
        # Already downloaded
        pass
    else:
        print(f"Downloading texture pack from {url}...")
        r = requests.get(url)
        r.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
            zf.extractall(dest_dir)
        print(f"Extracted to {dest_dir}/")

    textures = []
    for dirpath, _, filenames in os.walk(dest_dir):
        for fn in sorted(filenames):
            if fn.lower().endswith((".jpg", ".jpeg", ".png", ".bmp")):
                textures.append(os.path.join(dirpath, fn))
    return textures
