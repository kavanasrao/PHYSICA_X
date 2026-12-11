# Scientific validation

See the [validation record](VALIDATION.md) for provenance, experimental data candidates and calibration assumptions. See [numerical accuracy](NUMERICAL_ACCURACY.md) for the derivative checks and benchmark.

Neutral sodium and chlorine Cromer–Mann coefficients were checked individually against the IUCr CORE CIF dictionary. Rock-salt tests check forbidden mixed-parity reflections and the multiplicities of the 111 and 200 families. The approximation uses neutral atoms and omits anomalous terms, so intensities require comparison with appropriate measured data before quantitative interpretation. [IUCr coefficient dictionary](https://www.iucr.org/__data/iucr/cifdic_html/3_orig/CORE_DIC/Iatom_type_scat.Cromer_Mann_a1.html) · [Cromer–Mann definition and applicability](https://dictionary.iucr.org/Cromer%E2%80%93Mann_coefficients)

The calibration endpoint propagates optional independent intrinsic reference-width errors and returns fitted Gaussian widths and local uncertainties at the measured angles. Shared reference and instrument uncertainties, calibration transfer and actual instrument measurements remain open. NIST SRM 660c and opXRD remain identified sources; a matched measured specimen and reference pair has not been acquired.
