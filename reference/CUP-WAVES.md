# Cup surface dynamics

For the separate live GPU folded-straw view and its phone-verification limits,
see [CUP-GPU-STRAW.md](CUP-GPU-STRAW.md). The baseline described here and the
sealed `/cup/particles/` comparisons remain unchanged.

`web/public/cup/` is the no-controls build. The initial public PWA (`e754215`)
remains at `https://gszep.com/cup/v1/` for comparison. Drag on either version;
on the new version a tap excites a local wave as well as the original long slosh.
With motion access, tip the phone, then try a short horizontal shove at constant
angle. Only a device supplying separated linear acceleration gets the explicit
translation input; orientation-only fallback still supports tilt.

## What changed, and why

The prior version cut the liquid with one plane. This revision couples the bulk
tilt to two wave fields on a 27 × 27 wet-cell grid in that plane. Their phase speeds
approximate 48 mm and 15 mm gravity–capillary waves. A fixed 120 Hz stencil
propagates disturbances; the wet-cell mask imposes a reflecting edge. The
reservoir volume still determines the mean plane. The displaced surface drives
the pressure estimate at the intake and is sampled by the renderer. Slow drawing
reduces pixel ratio and surface/tube tessellation, not the physics rate.

This is a height-field approximation, not a 3D pressure solve. No overturning
waves, entrained air or lid leakage. Zero-mean height perturbations suppress
volume drift on the sampled section; wall clipping and coarse quadrature are
approximate. Tube/exit inventory is conserved separately. Surface tension,
damping and discharge have not been fitted to coffee or a physical prototype.

## Research used for the trade-off (8 December 2026)

- Narita & Kanai, [Adaptive Optical Layers: Efficient Tall Cell Grids for Liquid Simulation](https://doi.org/10.1111/cgf.70357), 2026. They adapt near-surface resolution in a volumetric solver. We take the budget insight, not their algorithm: detail goes on the visible interface, with cheaper bulk dynamics.
- Chentanez & Müller, NVIDIA, [Real-Time Simulation of Large Bodies of Water with Small Scale Details](https://matthias-research.github.io/pages/publications/hfFluid.pdf), 2010; [Coupling 3D Eulerian, Height Field and Particle Methods](https://matthias-research.github.io/pages/publications/hybridsim_preprinted.pdf), 2014. The relevant precedent is coupling different representations for different flow regimes. Our capillary bands, tube and falling outlet parcels are a smaller browser-specific construction.
- NVIDIA's [ovphysx 0.8.1 release](https://github.com/NVIDIA-Omniverse/PhysX/releases/tag/ovphysx-0.8.1), 1 December 2026, is a native SDK update, not a new browser liquid algorithm. Epic's [Niagara Fluids guidance](https://dev.epicgames.com/documentation/en-us/unreal-engine/niagara-fluids-in-unreal-engine) distinguishes the cost of 2D and 3D effects. Neither runtime is a dependency of the phone page.
- Ubisoft and collaborators, [Hierarchical Differentiable Fluid Simulation](https://doi.org/10.1111/cgf.70226), 2025, optimize bulk forces at reduced resolution and refine subdomains. It trades runtime for optimization memory. That is relevant to a future design competition, not a reason to put a differentiable solver in the touch loop. [Leapfrog Flow Maps](https://doi.org/10.1145/3731180), 2025, preserve rich vortices with a GPU-optimized pressure projection; the paper's real-time examples are not validation on our target phones.
