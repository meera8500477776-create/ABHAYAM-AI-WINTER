# Phase 3.3 — Personalized Visual and Haptic Alert Presentation

This milestone extends the accessible dashboard without introducing new microphone, AWS, or database data flows.

## User controls

- **Visual emphasis:** Standard or Extra emphasis. Extra emphasis increases severity labels, title size and alert border width. All alerts continue to show priority as text, avoiding color-only meaning.
- **Vibration pattern:** Gentle, Standard or Strong. All patterns are clamped to bounded durations and never exceed 2.5 seconds total. The browser and device may not support haptics.
- **Preview:** Select Critical/High/Medium/Low priority, preview a visual alert, or request a sample vibration. Visual previews are **not real detections** and do not add alert history. Haptic preview requires the existing vibration checkbox to be enabled.
- **Consent:** Vibration remains off by default. No microphone or WAV uploads happen from any personalization control.
- **Persistence:** The additional pattern and visual-emphasis preferences are **session-only** and intentionally are not uploaded or saved to SQLite. The three existing booleans (vibration enabled, contrast, large text) retain their separate opt-in persistence behavior.

## Validation limits

Automated tests verify bounded patterns, severity-first labels, session-only default profiles, same-origin asset delivery, and prior app/backend tests. CI **cannot** establish actual device vibration, accessibility conformance, screen-reader usability, or real-model detection reliability. A device-level audit is part of Phase 3.4.

## AWS and privacy alignment

The features run locally. They do not call Amazon Transcribe, Polly, AWS KMS, S3, or any external API. No AWS charges or cloud permissions are introduced by this phase. Continue using the AWS Well-Architected alignment register in docs/AWS-WELL-ARCHITECTED-ALIGNMENT.md for future cloud integration and least-privilege reviews.

This app remains a prototype, not a certified emergency alert system.
