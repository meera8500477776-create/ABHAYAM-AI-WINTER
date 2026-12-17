# POC-07 Integration Verification

The pipeline combines static web assets, explicit WAV selection, localhost-only HTTP transfer, local waveform validation, optional pretrained YAMNet classification, and accessible dashboard alerts.

## Automated verification

The GitHub Actions workflow `.github/workflows/poc07-ci.yml` runs generated-WAV Python backend API tests, existing POC-04/05 tests, JS browser API adapter tests and POC-06 tests, plus syntax checks. All prediction scores used in CI are synthetic fake-model outputs.

**Not verified by CI:** actual local pretrained model recognition, browser end-to-end interaction, real microphones, physical device vibration, assistive technology audits, and emergency alert performance.

Consult the matching GitHub Actions run for the actual numerical pass count and result.
