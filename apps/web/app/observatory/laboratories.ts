export const laboratories = [
  { name: "Crystal", model: "Diamond-cubic lattice", description: "Inspect the silicon cell, reciprocal basis and strain-dependent Bragg peaks.", href: "/lab" },
  { name: "Quantum", model: "Bloch sphere", description: "Planned laboratory for spin states, energy levels and quantum dynamics." },
  { name: "Spectra", model: "Superposed waves", description: "Planned laboratory for signals, frequency analysis and sonification." },
  { name: "Metrology", model: "Diffraction geometry", description: "Fit apparent widths and inspect residuals in a single-wavelength powder scan.", href: "/lab#xrd" },
  { name: "Defect", model: "Vacancy schematic", description: "Planned laboratory for defects, process measurements and competing mechanisms." },
  { name: "Dimension", model: "Projected hypercube", description: "Planned laboratory for projections, aperiodicity and diffraction symmetry." },
  { name: "Inference", model: "Evidence network", description: "Planned laboratory for competing models and parameter identifiability." },
  { name: "Knowledge", model: "Intersecting coordinate planes", description: "Planned laboratory for equations, examples and references." },
] as const;
