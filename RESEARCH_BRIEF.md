# uNCA Paint — Research Brief

## Current Project State

### What we have
**uNCA Paint** is a WebGL paint app where users draw with different "texture brushes" — each brush runs a distinct micro Neural Cellular Automaton (μNCA) rule in real-time in a fragment shader. The user paints regions on a canvas, and each region self-organizes into a unique texture pattern driven by its assigned NCA rule.

The app currently ships ~19 trained rules (rule0–rule18), each producing a different monochrome texture (bubbly, chequered, woven, etc.). The rules run entirely in GLSL — each is a single `vec4` function with 68 learned parameters (4 mat4 multiplies + bias).

### Architecture

**The μNCA model** (from the Alexander Mordvintsev et al. paper) is extremely minimal:
- **4 channels** per cell (state vector is `vec4`)
- **Fixed filters**: 2× Laplacian + 1× Sobel-X + 1× Sobel-Y (3×3, not learned)
- **One learned 1×1 convolution**: takes `[state, filtered, abs(state), abs(filtered)]` (16 channels) → 4 channels + bias = **68 parameters total**
- **Circular boundary** conditions (wrapping)
- **Update**: `state += delta` (Euler integration, stochastic update rate during training)

This is small enough to run per-pixel in a fragment shader at 60fps.

**Training** uses an Optimal Transport (OT) texture loss via `geomloss.SamplesLoss`. Multi-scale unsharp-masked patches are extracted from the NCA output and the target texture, then compared with the Sinkhorn divergence. A pool of 256 states is maintained; random rollouts of 32–128 steps are performed per training iteration. Long-term stability is checked every 64 steps by running 3000 steps from a random seed.

**The training pipeline** (just built) lives in `training/` and can run locally (CPU/MPS) or on Modal (GPU). After training, the 68 parameters are exported as a GLSL function and auto-injected into `src/fragment.glsl`.

### What the rules look like in GLSL
```glsl
vec4 rule6(vec4 s, vec4 p) {
    return 1e-03 * (vec4(-18,-28,-23,0) +
        mat4(-44,-94,-25,7,...) * s +
        mat4(3,32,20,-28,...) * p +
        mat4(-54,102,10,-20,...) * abs(s) +
        mat4(-25,-6,4,-20,...) * abs(p));
}
```

The shader computes the Laplacian/Sobel perception `p` from the 3×3 neighborhood, then dispatches to the appropriate rule based on which "paint color" is at each pixel.

### Current limitations
- Each rule produces a **single static texture**. There's no dynamics beyond convergence to the target pattern.
- Rules are **monochrome** (1-channel visual output, though internally 4 channels).
- Training is **per-rule**: each rule is trained independently on one target image.
- No **interaction between rules** — regions with different rules don't influence each other beyond boundary effects.
- The model is extremely constrained (68 params) which limits expressiveness.

---

## Research Directions to Explore

### 1. Controllable / Multi-behavior NCA

The current system trains one rule per texture. A more powerful approach would be a **single NCA that can produce multiple behaviors conditioned on a control signal**. This could mean:
- A "species" channel or one-hot encoding that tells the NCA which behavior to exhibit
- Continuous control parameters that interpolate between behaviors
- Conditioning on local signals (like a "gene" painted by the user)

This connects to the paint app directly — instead of hard-switching between 19 separate rule functions, a single conditional NCA could smoothly transition or have its behavior modulated.

**Key questions**: Can you condition a μNCA on a discrete or continuous control signal while keeping it small enough for real-time GLSL? What's the minimum parameter count for multi-behavior NCAs?

### 2. Artificial Life / Emergent Dynamics

Instead of training toward static textures, train NCAs that exhibit **dynamic, lifelike behaviors**: movement, growth, reproduction, competition, predator-prey dynamics, energy transfer, death/decay.

This is distinct from Lenia (continuous GoL) in that we want **learnable** rules with **optimizable** objectives, not hand-designed ones. Possible reward signals:
- **Diversity maintenance**: penalize extinction (all cells same state) and stasis
- **Spatial complexity over time**: mutual information between temporal snapshots
- **Population dynamics**: track "species" counts and reward oscillation/coexistence
- **Self-replication metrics**: detect and reward pattern copying
- **Open-endedness proxies**: novelty search, MAP-Elites over behavioral descriptors

**Key question**: What loss functions or evolutionary strategies produce NCAs with emergent, non-trivial long-term dynamics rather than convergence to fixed points or limit cycles?

### 3. Falling Sand / Physics-like NCA

Train an NCA to approximate falling-sand-game physics: gravity, fluid flow, solid stacking, element interactions. This could use **Sandspiel** (https://sandspiel.club, a falling sand game by this project's author) as a reference simulator or reward signal.

Possible approaches:
- **Imitation learning**: run Sandspiel's actual element simulation, record state transitions, train an NCA to predict next states
- **Differentiable physics proxy**: use the Sandspiel Rust/WASM simulator as a non-differentiable oracle and train via evolution or REINFORCE
- **Multi-element NCA**: each cell has a material type + continuous state; the NCA learns update rules that produce gravity, flow, reactions
- **Reward shaping from Sandspiel**: initialize random element configurations in Sandspiel, run the real sim for N steps, and train the NCA to match the resulting distributions

The interesting challenge is that falling sand rules are **heterogeneous** (different materials behave differently) and involve **long-range transport** (sand falling, water flowing) that's hard for local 3×3 kernels. Multi-step rollouts and larger perception fields may be needed.

**Key questions**: Can a small NCA learn convincing gravity and fluid dynamics? How do you handle discrete material types in a differentiable NCA? Can you train against a non-differentiable reference simulator?

### 4. Scaling up the μNCA

The current 68-param model is intentionally tiny. What happens with more capacity?
- **More filters**: the notebook has commented-out configs for 150, 264, 588 params
- **Multiple layers**: stack two 1×1 convs with a nonlinearity
- **Larger kernels**: 5×5 perception instead of 3×3
- **More channels**: 8 or 16 instead of 4

The constraint is real-time GLSL execution. Modern GPUs can handle significantly more than 68 params per pixel per frame. What's the sweet spot for expressiveness vs. framerate at 1080p?

### 5. Color and Multi-channel Output

Current rules are monochrome. Extensions:
- **RGB output**: 3-channel visual + N hidden channels
- **Palette-conditioned**: NCA outputs intensity, color comes from a user-selected palette
- **Material properties**: output channels encode not just color but physical properties (density, viscosity, reactivity) that feed back into the update rule

### 6. Inter-rule Interaction and Ecology

Currently each painted region runs its rule independently. What if:
- Rules could **influence each other** at boundaries (reaction-diffusion between "species")
- A **predator-prey** dynamic emerged between different painted rules
- Users could paint **catalysts** or **barriers** that modify NCA behavior locally
- Rules could **evolve** during runtime based on their local success/failure

### 7. Training Methodology

Beyond the current OT texture loss:
- **Video targets**: train NCA to match temporal dynamics, not just static textures
- **Adversarial training**: discriminator judges whether NCA output looks "alive" or "natural"
- **Quality-diversity** (MAP-Elites): evolve a diverse repertoire of NCA rules across behavioral dimensions
- **Self-play / co-evolution**: multiple NCA populations competing for space on a shared grid
- **Curriculum learning**: start with simple targets (uniform, stripes) and progressively increase complexity
- **Differentiable rendering**: if targeting specific visual effects, render the NCA state through a learned or fixed rendering pipeline and backprop through it

---

## Key References to Start From

- **μNCA (Mordvintsev et al.)** — the base paper for this project's architecture
- **Growing Neural Cellular Automata** (Mordvintsev et al. 2020) — the foundational NCA texture/morphogenesis work
- **Lenia** (Chan 2020) — continuous cellular automata with lifelike dynamics
- **DALL-E / CLIP-guided NCA** — using vision-language models as NCA loss functions
- **Neural Game of Life** — learning GoL-like rules from data
- **Flow Lenia** — mass-conserving extension of Lenia with particle-like behavior
- **Sandspiel** (https://sandspiel.club) — the falling sand game to potentially use as a reference simulator
- **Particle Lenia** — Lenia reformulated as interacting particles
- **Self-classifying MNIST digits** (Randazzo et al.) — NCA that learns to self-organize into specific patterns based on local context
- **Variational NCA** — NCA with latent variables for controllable generation
- **Open-ended evolution** literature (Novelty Search, MAP-Elites, POET)
- **Differentiable physics simulators** (DiffTaichi, Brax) — for physics-matching training

## What We Want From Research Agents

1. **Survey recent work (2023–2026)** on training NCAs for dynamic/interactive behaviors (not just static texture synthesis)
2. **Find examples** of NCAs or learned CAs exhibiting artificial-life properties (movement, growth, reproduction, death)
3. **Identify loss functions and training strategies** that produce open-ended or non-converging NCA dynamics
4. **Look for work on conditional/controllable NCAs** — single models that exhibit different behaviors based on input signals
5. **Find any work connecting NCAs to falling-sand-game-style physics** or heterogeneous multi-material simulation
6. **Assess feasibility** of running more complex NCA architectures in real-time GLSL (what parameter counts are practical at 60fps/1080p on consumer GPUs?)
7. **Look for creative/art applications** of trained NCAs — what are people actually making with these?
