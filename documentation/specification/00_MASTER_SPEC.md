# PHYSICA-X — Master specification
Making the invisible physics visible. From observable signals to invisible physics.

Read all eight numbered specifications before implementation. They jointly define the product. Build a genuine scientific computing environment, not a chatbot or mock dashboard. Act as a computational physicist, materials scientist, metrology engineer, numerical analyst, scientific software architect, graphics engineer and security engineer. Challenge incorrect assumptions.

## Problem
Infer physical mechanisms from noisy, incomplete and ambiguous measurements. XRD broadening may reflect size, strain or instrument response; SEM defects may have competing causes; resonance shifts may reflect magnetic field, strain or temperature; machine vibration may indicate multiple failure mechanisms. Never claim unique identification without sufficient evidence.

Workflow: OBSERVE → MODEL → COMPUTE → VISUALIZE → LISTEN → INFER → VALIDATE.
Measurement model: $y=F(\theta,\eta)+\epsilon$, where theta is physical parameters, eta nuisance/instrument parameters, epsilon noise and model discrepancy. Compare forward predictions with observations, estimate parameters, quantify uncertainty and recommend discriminating measurements.

## Product
Eight laboratories: CRYSTAL, METROLOGY, DEFECT, QUANTUM, SPECTRA, DIMENSION, INFERENCE, KNOWLEDGE. Three modes (learning, engineering, research) share deterministic engines. Target materials scientists, semiconductor metrology/failure analysis/process engineers, signal engineers, researchers and students. Career portfolio priority: validated XRD, SEM, wafer analytics and signal analysis. Novelty and job outcomes are not guaranteed.

## Architecture
Browser (Next.js/React/TypeScript, WebGL, Plotly, KaTeX, Web Audio) → FastAPI → deterministic scientific services (Python, optional native C/C++/Fortran libraries) and agent orchestration → background workers → PostgreSQL and object storage. Start with modular monolith, not microservices. Scientific engines must work without LLM credentials. Linux/WSL2 and Docker for reproducibility. Authentication and ownership checks on server. See numbered companion files.

## Flagship experiment
Load silicon reference/CIF; inspect lattice and reciprocal lattice; deform lattice; predict diffraction shifts; upload measured XRD; fit background and peaks; compare size, strain and instrument broadening; report residuals, uncertainty and identifiability; save and export. First validate synthetic truth using independent/mismatched generators, then suitable experimental data. Never combine unrelated specimens as one sample. Extend to lattice vibrations and sonification only through explicit models.

## Rules
No fabricated results, references, uncertainty, agent activity, authentication or benchmarks. Label measured, literature, calculated, synthetic, inferred, hypothetical and illustrative data. No unimplemented controls masquerading as working features. Build complete vertical slices, test and document them. Keep IMPLEMENTATION_STATUS.md current. Read 07_IMPLEMENTATION.md for execution order.
