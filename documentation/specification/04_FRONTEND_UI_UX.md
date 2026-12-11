# Frontend and visual design
Use attached visual reference and https://samriddhaganguly.github.io/ as inspiration, not copied code/assets. Classical scientific discovery meets modern computation. Dark observatory and light manuscript, not generic SaaS, neon, excessive gradients or glassmorphism.

Next.js App Router, strict TypeScript, React, Tailwind, Radix, React Three Fiber/Three.js/Drei, Motion for React, Plotly, D3, KaTeX, Zustand, TanStack Query, React Hook Form/Zod, Web Audio, Web Workers, optional validated WASM. SSR public pages; lazy client WebGL.

## Theme tokens
| Token | Dark | Light |
|---|---|---|
| background | #202824 | #EFE4CD |
| background-deep | #151C19 | #E5D6B8 |
| surface | #27312C | #F7EFDF |
| surface-elevated | #303C35 | #FBF5E9 |
| surface-hover | #38463D | #EADCC3 |
| text-primary | #DEDCCD | #302820 |
| text-secondary | #B5BDB0 | #594A3C |
| text-muted | #9BAA9E | #796044 |
| accent-primary | #A4B9AD | #8B2635 |
| accent-secondary | #84978A | #641D2A |
| accent-gold | #B4A17C | #A68A5B |
| border | #405047 | #C4B293 |
| wireframe | #B8C6B6 | #8B2635 |
| orbital-line | #B4A17C | #A68A5B |
| grid-line | #526359 | #D5C5A7 |
| atom-color | #D8DCCB | #B68C64 |
| success | #78B398 | #397D60 |
| warning | #C9AB73 | #967025 |
| error | #D28D88 | #A83F35 |
| info | #8CA9C4 | #426C91 |
Dark: charcoal-green graphite grain, sage, ivory, antique gold, translucent scientific wireframes, inset navigation. Light: aged parchment, paper fibers, deep crimson/burgundy, sepia ink, bronze, engraving-like geometry; not white or all red. Procedural SVG/CSS grain 3–8%, subtle vignette; clean data surfaces. Cormorant Garamond headings, Inter/Manrope UI, IBM Plex Mono numbers, KaTeX math. WCAG AA contrast; adjust tokens as needed. Dark/light/system persistence without flash; update actual WebGL materials, charts and lighting, preserve camera, inputs and results.

## Landing and motion
Wordmark, platform/labs/science/docs/about, theme, sign in/create account. Hero: Making the invisible physics visible. CTAs Enter the Laboratory / Explore the Science. Central scientific core with eight orbiting genuine WebGL structures: CRYSTAL lattice and planes; QUANTUM Bloch sphere/state vector; SPECTRA waves/interference; METROLOGY diffraction beams/detector; DEFECT perturbed lattice; DIMENSION Penrose/projection; INFERENCE evidence network; KNOWLEDGE mathematical manuscript geometry. Thin wireframes, translucent surfaces, atomic spheres and soft lighting. Drag orbit, scroll/pinch zoom, hover highlight, click select, camera interpolation, enter lab, center home, reset, fullscreen, keyboard/touch. Caption DRAG TO ORBIT · CENTER CORE FOR HOME · CLICK ANY STRUCTURE. Fixed dock 00 OVERVIEW, 01 CRYSTAL, 02 QUANTUM, 03 SPECTRA, 04 METROLOGY, 05 DEFECT, 06 DIMENSION, 07 INFERENCE, 08 KNOWLEDGE. Dock independent of WebGL. SVG fallback. Landing sections: scientific problem, flagship demo, labs, inference, validation, data types, industry, roadmap, docs, privacy/terms, repository when available. No fake testimonials.
Motion: hover 150–250ms, buttons 150–200ms, theme 250–400ms, camera 800–1200ms, ambient revolution 20–60s. Gentle float/orbit, lattice deformation, atomic vibration, spin precession, wave propagation/interference, Fourier/reciprocal transitions, Penrose inflation/deflation, higher-dimensional rotation. Label schematic vs simulated vs time-scaled. Pause, speed, reduced motion, offscreen suspension, adaptive quality, instanced meshes; no flashing or aggressive zoom.

## Auth and workspace
Supabase Auth: real signup (name/email/password/confirm/visibility/terms), verification, login/logout, reset/forgot, Google/GitHub OAuth only configured, protected routes, secure sessions, profile, export/delete account. Two-column auth with animated wireframe and accessible form. Optional skippable onboarding role/background/interests/level/lab/mode. Guest demos, registered private projects, admin configuration; server authorization. Settings theme, units, reduced motion, default lab, notifications, API usage.
Sidebar overview/projects/labs/experiments/datasets/agents/knowledge/reports/settings. Top project/experiment/search/command palette/notifications/theme/profile. Resizable left parameters, center visualization, right equations/evidence, bottom plots/residuals/logs. Status engine/units/source/convergence/time/warnings. Fullscreen and saved layout. Desktop first, tablet collapsible, mobile stacked and touch-friendly.

## Scientific visuals
Plotly/D3/SVG/Canvas/WebGL: crystal/reciprocal/BZ, XRD, SEM overlays, wafer maps, wavefunctions, energy levels, bands/DOS, phonons, waveform/FFT/PSD/spectrogram/wavelets/waterfall, Penrose/projections, histograms, heatmaps, uncertainty, residuals, correlations, vector fields. Axis labels/units/legends/provenance/hover/zoom/pan/reset/export, linked selections/crosshairs, full-resolution retained despite display decimation. Light primary crimson plus muted teal/blue/olive/amber/purple; markers and line styles too. KaTeX equation numbering, definitions, derivations, copy LaTeX, numerical substitution, assumptions. Crystal strain updates actual geometry, spacing, Bragg peaks and equations; magnetic field updates Hamiltonian, levels and transitions; signal upload updates waveform, spectrum, filtering and synchronized playback. No fake calculations. Loading/empty/error/cancel/inconclusive states; accessible numerical alternatives and focus controls. Lazy modules, debounce, cancel obsolete jobs, cache reproducible results, profile rendering.
