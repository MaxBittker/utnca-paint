# Reviving uNCA Paint: four years of NCA breakthroughs in seven research fronts

**The NCA field has undergone a transformative expansion since 2022, and nearly every advance directly benefits a real-time μNCA paint tool.** Conditioning a 68-parameter micro NCA on texture identity now appears feasible with as few as **4–32 extra parameters**, thanks to genomic channel and perception-concatenation techniques published in 2024–2025. Multi-agent NCA ecosystems, foundation-model-guided training, mass-conservative dynamics, and NCA-diffusion hybrids have all matured from speculative ideas to working systems. Most critically for uNCA Paint, the performance ceiling for WebGL fragment shader NCAs has been well characterized: **scaling from 68 to ~600 parameters costs almost nothing**, and proven optimization strategies (coarse-grid NCA with learned decoders, stochastic updates, WebGPU migration) extend the practical limit into the thousands of parameters at 60 fps on consumer hardware.

This report synthesizes findings across all seven research areas, identifies the highest-impact directions, and provides concrete architectural recommendations for the project's next phase.

---

## 1. Conditioning a tiny NCA on a control signal is now proven feasible

The central question for uNCA Paint — can a single small NCA produce different textures based on a control signal? — has been answered affirmatively by two independent 2024–2025 papers, though neither operates at the 68-parameter scale.

**Multi-Texture Synthesis via Genomic Signals** (Catrina, Plajer & Băicoianu; arXiv:2407.05991, *Nature Scientific Reports* 2025) is the most directly relevant work. It reserves 1–3 "genomic" channels in the cell's hidden state as persistent binary-encoded texture selectors. With **n_g = 3 genomic channels, a single NCA produces 8 distinct textures**, supports smooth interpolation between them, and enables spatial "grafting" where different textures coexist on the same grid. This approach builds on the same Niklasson et al. texture NCA architecture that μNCA descends from.

**Conditional Morphogenesis NCA (c-NCA)** (arXiv:2512.08360, December 2024) takes a different route: a one-hot class vector is concatenated to the perception field at every timestep as a persistent environmental signal. With only **10,048 parameters**, a single NCA generates all 10 MNIST digit classes and self-repairs from 50% stochastic dropout. The key architectural insight is that NCA weights remain completely fixed — behavioral diversity comes entirely from the broadcast condition vector.

Neither paper has been combined with μNCA-scale models, making this an open and tractable research opportunity. The parameter overhead for conditioning a 68-param μNCA is remarkably small:

- **Perception concatenation** (c-NCA style): appending a 4-dimensional one-hot condition raises the 1×1 conv from 68 to **84 parameters** — a 24% increase enabling 4 texture behaviors
- **Genomic species channel**: adding one persistent channel to cell state yields ~105 parameters and naturally supports spatial mixing, where different brush strokes produce different textures simultaneously on the same canvas
- **FiLM-style bias modulation**: keeping the 68-param base and adding per-texture bias vectors costs just 2×C×K extra parameters — **84 params for 4 textures** with scale-and-bias modulation
- **Additive perturbation** (GoalNCA-lite): storing K perturbation vec4s as GLSL uniforms adds only K×4 parameters with zero architectural change

For a paint app where users select brush textures, the **genomic channel approach** is likely optimal because it enables per-cell conditioning — different spatial regions can simultaneously maintain different textures. The c-NCA perception-concatenation approach is better suited for global mode switching. Both are trivially implementable in a fragment shader as uniform lookups or extra texture channels.

Other relevant conditioning work includes **GoalNCA** (Sudhakaran et al., NeurIPS 2022 workshop), which adds hidden-state perturbation via an MLP encoder for goal-directed morphing, and **DyNCA** (Pajouheshgar et al., CVPR 2023), which demonstrated real-time NCA texture control with motion speed, direction, and brush editing — the closest published system to the uNCA Paint interaction model.

---

## 2. Artificial life dynamics have moved from curiosities to engineered systems

The period 2023–2025 saw NCA artificial life transition from proof-of-concept demonstrations to systems with genuine evolutionary dynamics, reproduction, and ecological complexity.

**Self-replication with heritable mutations** was demonstrated by Lana Sinapayen (arXiv:2305.13043, ALIFE 2023), who trained NCAs to replicate organism patterns and discovered that descendant patterns **spontaneously mutate and drift exponentially** from ancestors — even in deterministic automata. This was the first demonstration of evolutionary dynamics (heritable variation, genetic drift) emerging within NCA, opening a direct path to open-ended evolution.

**Biomaker CA** (Randazzo & Mordvintsev, arXiv:2307.09320, ALIFE 2024) built a complete differentiable biome in JAX where plant-like NCA organisms grow from seeds, absorb nutrients, share resources, reproduce with mutated weights, and die from starvation. The system explicitly draws inspiration from falling-sand games, features configurable physics, and supports both end-to-end meta-evolution and interactive evolution. It remains the most mature NCA ecosystem framework.

**Petri Dish NCA (PD-NCA)** from Sakana AI (October 2025) represents perhaps the most significant advance: multiple independent NCA agents coexist and compete on a shared grid, each with its own neural parameters, and each **continuously updating its weights via gradient descent during the simulation itself**. Attack and defense channels mediate competition through cosine-similarity-based interaction strengths. The system produces emergent cooperation from purely competitive objectives and cyclic rock-paper-scissors dynamics at larger scales.

For training NCAs toward non-convergent, "alive" dynamics rather than static equilibria, several practical approaches have emerged. Xu et al. (ALIFE 2024) discovered that **the ratio between state channels C and hidden MLP width D** is the key architectural lever — large C/D disparity correlates with persistent emergent motion. The **ASAL framework** (Kumar et al., Sakana AI/MIT, arXiv:2412.17799; *Artificial Life* 2025) uses CLIP embeddings to define a temporal novelty score — the average pairwise distance in foundation-model embedding space across timesteps — as a practical "open-endedness" metric. ASAL discovered NCA rules producing dynamics **more open-ended than Conway's Game of Life**. Its follow-up, ASAL++ (arXiv:2509.22447, 2025), adds an LLM (Gemma-3) as an "Evolver Model" that autonomously proposes increasingly complex targets.

Quality-diversity methods have proven effective for NCA exploration. **Leniabreeder** (Faldor & Cully, ALIFE 2024) uses MAP-Elites and AURORA to evolve diverse Lenia patterns with evidence of unbounded diversity. **CMA-MAP-Elites** applied to NCA level generators (Earle et al., GECCO 2022) showed that QD optimization of NCA weight spaces yields better exploration than CPPNs.

The **Lenia family** has expanded substantially. **Flow Lenia** (Plantec et al., ALIFE 2023 Best Paper) added mass conservation via flow fields and, crucially, **parameter localization** — embedding update rule parameters within the flowing matter itself, so different "species" with different rules can coexist. **MaCE** (Papadopoulos & Guichard, arXiv:2507.12306, July 2025) generalized mass conservation as a module attachable to any CA, including standard NCAs. **Particle Lenia** (Mordvintsev et al., 2022) formulated CA as energy-based models with Lennard-Jones-style potentials. Rigorous dynamical-systems analysis of Asymptotic Lenia (Yevenko et al., arXiv:2508.02935, 2025) identified four solution classes — solitons, rotators, periodic patterns, and chaotic patterns — with Kaplan-Yorke dimension as an effective complexity measure.

---

## 3. Neural falling sand remains an open frontier with clear building blocks

No published academic work directly combines NCA with falling-sand-game physics. This gap represents a genuine research opportunity for uNCA Paint — and the building blocks now exist.

The closest system is **Biomaker CA**, which simulates a multi-material environment with discrete cell types (Earth, Air, Agent subtypes, Immovable, Sun) alongside continuous NCA state vectors. It implements gravity-like nutrient flow, energy dissipation, and organism-environment interaction. The authors explicitly reference Sandspiel as inspiration.

The only neural falling-sand implementation is **AISand** by David Hamner (2024, github.com/ruapotato/AISand), which uses supervised behavioral cloning: a traditional falling-sand simulator generates (state_t, state_{t+1}) training pairs, and a 4-layer CNN with **one-hot material encoding** (14 types including sand, water, fire, lava, acid) learns to predict next frames. The system achieves 60 fps at inference but struggles with temporal phenomena — fire doesn't fade properly, and a "waterfall effect" causes tops to fall slower than bottoms.

For handling **discrete material types in a differentiable framework**, three approaches are proven:

- **Gumbel-Softmax** with temperature annealing: soft material mixtures during training, hard argmax at inference. Standard in discrete VAEs and directly applicable to material selection in NCA output
- **DiffLogic CA** (Google Research, arXiv:2506.04912, 2025): uses differentiable logic gate networks to learn fully discrete CA rules (including Conway's Game of Life) via gradient descent, with continuous relaxation during training snapping to pure binary logic at inference
- **Hybrid discrete-continuous** (Biomaker CA style): discrete material type determines which physics rules apply, while continuous state vectors remain differentiable

For **training against a non-differentiable reference simulator**, the options are behavioral cloning (as AISand demonstrates), DAgger-style iterative data collection, training a differentiable proxy simulator, or bypassing gradients entirely via evolutionary optimization (as Biomaker CA's meta-evolution demonstrates).

Richardson et al. (*PLOS Computational Biology*, 2024) showed that NCA can learn complex spatio-temporal dynamics from PDE trajectories, formally proving that the Sobel/Laplacian perception kernels in standard NCA correspond to spatial differential operators and the MLP update to reaction terms. Their framework "encompasses reaction-diffusion systems as well as fluid dynamics." This establishes that the μNCA architecture is theoretically capable of learning physics — the question is whether 68–600 parameters suffice for convincing gravity and fluid behavior.

A practical path for uNCA Paint: train separate small NCAs for each material behavior (sand falling, water flowing, fire rising) using behavioral cloning from a simple reference simulator, then use genomic channels to select which material rule each cell follows. The **block cellular automata** approach used by Noita (2×2 Margolus neighborhoods processed atomically) is worth investigating as an alternative to standard NCA neighborhoods, as it naturally handles the simultaneous-update problem that makes gravity difficult for synchronous CA.

---

## 4. The 68-to-600 parameter range is a performance free zone in WebGL

Real-world benchmarks and analysis confirm that μNCA's current 68-parameter architecture barely scratches the surface of available GPU compute. On a mid-range consumer GPU (RTX 3060-class, ~10 TFLOPS at ~35% shader efficiency), the per-pixel per-frame compute budget at 1080p/60fps is approximately **28,000 FLOPS** — while the 68-param μNCA requires only ~200–300 FLOPS per pixel.

The scaling path is clear and well-characterized:

**68 → 264 parameters (8 channels)** requires 2 RGBA textures and ~1,000 FLOPS/pixel. This is the recommended first scaling step — it delivers a **substantial quality improvement** with negligible performance cost and straightforward WebGL2 implementation using Multiple Render Targets. The additional 4 channels can serve as hidden communication channels, genomic conditioning channels, or material property channels.

**264 → 588 parameters (12 channels, all 3 filter types)** has been proven on Shadertoy (shadertoy.com/view/styGzD) to run smoothly at 60 fps. This variant uses the full Laplacian + Sobel-x + Sobel-y perception and remains well within budget.

**588 → ~2,000 parameters (adding a hidden layer)** is where the architecture transitions from a single linear layer to a genuine 2-layer MLP. A configuration like 12-channel perception → 32 hidden → 12-channel output costs ~5,000–8,000 FLOPS/pixel — feasible on mid-range GPUs but potentially requiring **720p on low-end hardware**.

**Beyond 2,000 parameters**, the **Cells2Pixels approach** (Pajouheshgar et al., arXiv:2506.22899, 2025) is the proven solution: run the NCA on a coarse ~128×128 grid and use a lightweight Local Pattern Producing Network (LPPN) to upsample to arbitrary resolution. This makes even Growing NCA-scale models (8,000+ parameters) trivially fast, as only ~16K cells update per frame instead of 2M. The LPPN adds ~20–30% parameters but operates on the full-resolution output grid as a simple per-pixel function.

Key optimization techniques for pushing the boundary:

- **Stochastic update masks** (fire_rate = 0.5): biologically motivated and reduces effective work, though GPU warp-level execution limits the ALU savings in fragment shaders
- **Half-precision (mediump)**: 2× faster on mobile GPUs with hardware float16 paths; desktop GPUs often promote to highp
- **Reduced update frequency**: updating every 2nd frame doubles viable parameter count at the cost of temporal resolution
- **8-bit parameter quantization**: proven by Mordvintsev to work with arctan compression for preserving precision near zero

**WebGPU** changes the picture significantly: compute shaders with workgroup shared memory eliminate texture-encoding overhead, enable **32+ channel NCAs** without multi-pass rendering, and offer **2–8× performance gains** for matrix operations. Shared memory tiling is particularly powerful for NCA perception — a 16×16 workgroup loads an 18×18 tile of cells into fast local memory, dramatically reducing global memory traffic. Browser support (Chrome 113+ since April 2023) now covers ~65–70% of desktop users, making WebGPU a viable target for 2026.

---

## 5. Multi-channel NCA output has matured from RGB to full material descriptions

The standard approach — first 3 channels as direct RGB, remaining channels as hidden state — remains dominant, but 2024–2025 work has pushed NCA output into multi-property territory.

**MeshNCA** (Pajouheshgar et al., ACM Transactions on Graphics 2024) is the landmark: a 16-channel NCA on 3D mesh vertices simultaneously synthesizes **albedo, surface normals, height, roughness, and ambient occlusion** maps, all trained through a differentiable PBR rendering pipeline. The WebGL implementation runs in real-time on smartphones. This directly demonstrates that NCA can output material property channels beyond color.

**Volumetric NCA (VNCA)** (Wang et al., arXiv:2502.09631, BMVC 2025 Best Poster) extends to 3D: each voxel cell outputs **RGB color channels plus a density modification channel**, rendered through differentiable emission-absorption volume rendering for smoke stylization. Training requires only a single rendered view per epoch due to NCA's local inductive bias ensuring multi-view consistency.

The **Cells2Pixels** LPPN decoder (2025) represents an architectural shift: NCA cell states serve as latent codes, and a shared lightweight MLP decodes them into up to **9 output channels** (RGB + normals + height + AO + roughness) at arbitrary resolution. This decoupling of NCA resolution from output resolution is the single most impactful architectural innovation for real-time applications.

For color diversity at the μNCA scale, the most parameter-efficient strategies are direct RGB as first 3 channels (standard), adding 1–2 hidden channels for communication, and applying a tiny **3×3 color matrix** (9 params) as post-processing for full color-space rotation. The Optimal Transport loss used by μNCA gives better color matching than VGG Gram matrices at small model sizes.

No work specifically conditions NCA on color palettes — this remains an open gap. However, the genomic channel and FiLM conditioning approaches from Section 1 could straightforwardly carry palette parameters instead of texture identity, enabling user-controllable color schemes within the existing μNCA framework.

---

## 6. Multi-rule interaction on shared grids is now a solved architecture problem

The question of how multiple NCA populations interact has received definitive treatment from three complementary systems.

**PD-NCA** provides the most complete mathematical framework: each cell state includes attack channels, defense channels, and hidden state. Pairwise interaction strength between agents i and j is computed as **φ_ij = ⟨a_i, d_j⟩ − ⟨d_i, a_j⟩**, with softmax normalization converting competitive strengths to contribution weights. Each agent proposes updates only where it is alive or adjacent to living territory. The system scales to 15+ agents on 256×256 grids, producing cyclic dynamics, emergent cooperation, and persistent complexity growth. Critically, cooperation emerges from purely competitive objectives — agents given only territorial-expansion loss spontaneously develop mutualistic behaviors.

**Flow Lenia's parameter localization** offers a different paradigm: update rule parameters are embedded within the flowing matter, so different spatial regions inherently carry different rules. At boundaries between species, rule mixing occurs through weighted averaging. This is conceptually elegant for a paint app — each brush stroke could deposit matter carrying its own NCA parameters.

**EngramNCA** (Guichard et al., arXiv:2504.11855, ALIFE 2025) introduces public/private dual-channel architecture: publicly visible states enable inter-organism communication, while private "gene" memory channels encode species identity and morphogenetic programs. A shared NCA update rule produces different behaviors based on cell-internal private state — directly implementable as extra channels in a fragment shader texture.

For uNCA Paint specifically, a practical implementation could combine PD-NCA's competition mechanism (lightweight cosine-similarity interaction) with genomic channels for species identity. When two different NCA textures meet at a brush boundary, their interaction could be governed by a few extra parameters defining how attack/defense channels resolve territorial conflicts — producing organic, living boundaries between painted regions rather than hard edges.

**Neural Particle Automata (NPA)** (arXiv:2601.16096, January 2025) demonstrates that independently trained NCA "species" can be composed in the same simulation post-hoc — particles follow their own learned rules and interact through shared neighborhoods despite never being co-trained. This suggests that uNCA Paint could train texture NCAs independently and compose them at runtime, with emergent boundary behaviors arising from neighborhood overlap.

---

## 7. Training has moved beyond static loss to multi-modal, foundation-model-guided objectives

The training methodology landscape has diversified dramatically, with four major developments relevant to uNCA Paint.

**Video/temporal target training** is now established. DyNCA (CVPR 2023) combines appearance loss (Gram-matrix or OT) with motion loss from a pretrained optical flow network, producing dynamic textures with controllable motion speed and direction. Richardson et al. (*PLOS Comp. Bio.* 2024) trained NCAs on PDE time-series trajectories, demonstrating that noise augmentation during training is essential for stability — without it, gradients diverge when training stable transitions.

**Foundation models as loss functions** is the frontier. ASAL uses CLIP embeddings to discover NCA configurations matching text prompts ("self-replicating molecules," "a network of neurons"), measure temporal novelty, and illuminate diverse behavioral spaces — all without hand-crafted loss functions. MeshNCA directly trains 3D texture synthesis using CLIP loss for text-guided generation. The practical insight: **CLIP provides a human-aligned "interestingness" metric** that can guide NCA training toward visually compelling behaviors without manually defining target images.

**NCA × diffusion models** emerged as a major direction. **Diff-NCA and FourierDiff-NCA** (Kalkhof et al., *Nature npj Unconventional Computing* 2025) use NCA's local communication as a denoising backbone with only **331K parameters for 512×512 images** — achieving 3× lower FID than a 4× larger UNet at 1.1M parameters. This demonstrates NCA's parameter efficiency advantage for generative modeling and suggests that diffusion-style training could produce more diverse NCA outputs than current static-target approaches.

**Stability and training infrastructure** have improved significantly. The **CAX framework** (Faldor & Cully, ICLR 2025 Oral) provides GPU-accelerated NCA training in JAX with up to 2,000× speedup over traditional implementations. Sample pool training remains the standard approach, but variable stochastic-mask probabilities (training with mask probability sampled from [0, 0.75] rather than fixed 0.5) and noise augmentation have emerged as simple but effective stability improvements. For adversarial dynamics, GANCA (Kalkhof et al.) showed that NCA + GAN training produces dramatically better out-of-distribution generalization than supervised training alone.

Notable creative applications shipping in 2023–2026 include **Hexells** (Mordvintsev's self-organizing hexagonal texture demo at znah.net/hexells, running 100+ textures in real-time), the **MeshNCA interactive WebGL demo** for real-time 3D mesh texturing, **DyNCA's interactive dynamic texture tool**, and NCA-based procedural level generation for games. The NCA art community remains centered on interactive web demos and academic publications rather than commercial products — suggesting a market gap that uNCA Paint could fill.

---

## Practical recommendations ranked by impact and feasibility

Given uNCA Paint's constraints (real-time GLSL, small parameter budget, interactive paint application), here are the highest-priority directions:

**Immediate wins (weeks of work):** Scale from 4 to **8 channels** (264 params) using 2 RGBA textures — this is the single highest-impact architectural change with zero performance cost. Add **genomic conditioning** (1–2 extra channels) to support 4–8 switchable texture behaviors at ~100–150 total parameters. Implement the **Cells2Pixels coarse-grid approach** if resolution needs to exceed what per-pixel NCA can deliver.

**Medium-term advances (months):** Train with **DyNCA-style motion loss** (optical flow supervision) to produce dynamic rather than static textures. Implement **PD-NCA-style attack/defense channels** for organic boundary interactions between different brush textures. Experiment with **CLIP-guided training** (following ASAL) to discover visually compelling NCA behaviors without manually curating target textures. Add a second 1×1 conv layer with ReLU — the parameter cost is modest and the expressiveness gain is substantial.

**Longer-term exploration:** Investigate **neural falling sand** by training material-specific μNCAs via behavioral cloning from a reference simulator, using Gumbel-Softmax for discrete material transitions. Migrate to **WebGPU compute shaders** to unlock 16+ channels and larger MLPs. Explore **MaCE-style mass conservation** attached to the NCA update rule — this single modification dramatically increases the rate of interesting emergent behaviors. Consider **Diff-NCA-style diffusion training** for more diverse output generation.

The field's trajectory is clear: NCAs are moving from single-behavior curiosities to multi-modal, conditionable, ecologically rich systems — and the parameter budgets required remain small enough for real-time GLSL execution. The uNCA Paint project is positioned at a convergence point where interactive creative tools, artificial life dynamics, and GPU-efficient neural architectures meet. The four years of accumulated advances make this an exceptionally promising time to resume development.