# ABHAYAM AI — AWS Well-Architected Alignment Register

Reviewed on December 17, 2026, based on AWS official documentation. **This document is an engineering alignment checklist, not an AWS certification or evidence of compliance.**

AWS Well-Architected has six pillars: operational excellence, security, reliability, performance efficiency, cost optimization, and sustainability.

Official documentation:
- https://docs.aws.amazon.com/wellarchitected/
- https://docs.aws.amazon.com/wellarchitected/latest/framework/sec-design-principles.html
- https://docs.aws.amazon.com/transcribe/latest/dg/security-best-practices.html
- https://docs.aws.amazon.com/transcribe/latest/dg/data-encryption.html

## Project alignment — implemented vs not yet verified

| Pillar | Implemented as local prototype | Open requirement before live AWS/production |
| --- | --- | --- |
| Operational excellence | GitHub CI, repeatable Python/Node regression suites, POC demo runbooks and explicit simulation modes | Real AWS health monitoring, alarms, response playbooks, deployment rollback, audit-ready operational metrics |
| Security | Server bound to 127.0.0.1, Host/Origin guards, opt-in microphone and local data storage, server-side opaque sessions, reduced data fields | AWS IAM role least privilege and role trust testing, TLS for cloud services, encrypted S3/KMS storage, secure secret delivery/rotation, cloud audit logging, threat modeling |
| Reliability | SQLite migrations, retention, backup/restore smoke tests, bounded WAV input, exception handling | Actual AWS service retry/backoff, quotas, disaster recovery objectives, production restore drills, load/failover testing |
| Performance efficiency | Small frontend assets, short audio windows, local inference serialization | CPU/memory/latency measurement on supported hardware and model optimization |
| Cost optimization | Offline no-cost demo mode; real cloud requests gated in POCs | AWS Budget alerts, service cost estimates, job/retention lifecycle, limit usage to approved test budget |
| Sustainability | Offline demo avoids unnecessary remote inference calls | Workload footprint measurement, resource selection and usage reduction |

## Guardrails for AWS STT/TTS and future cloud integration

1. **Least privilege:** AWS resources and API calls should use scoped IAM roles rather than committing long-lived keys. Define precisely which Transcribe, Polly, S3 and KMS actions and resources are necessary. Apply AWS IAM authorization checks before calling the service.
2. **Explicit data flow and consent:** Local YAMNet audio processing must not silently forward user recordings to AWS. Any Transcribe/Polly use must be labeled, consented, region-scoped, auditable and separate from local sound awareness.
3. **Encryption:** AWS Transcribe documentation describes TLS in transit and S3/SSE or AWS KMS encryption at rest. If using customer-managed keys, configure required access via least-privilege roles and KMS permissions.
4. **Sensitive data minimization:** No raw microphone recordings are intentionally stored by the current local SQLite backend. Future cloud transcription objects must have defined retention, deletion, access review and user notice.
5. **Failure and budgets:** Disable unexpected automatic requests, handle service outages without claiming detection was successful, and set cost guardrails before any billing-enabled live tests.
6. **Do not conflate tests:** Existing AWS POCs include mock/test paths. Local model tests with injected predictors are not proof of AWS service operation, encryption posture or real-time detection accuracy.

## Implementation status

**Phase 3.2** enhances local browser onboarding and truthfully distinguishes simulation, local data, and local model modes. It does not create AWS cloud workloads and therefore does not make the project fully AWS Well-Architected or cloud deployment ready.

Before cloud deployment: architecture review, threat modeling, least-privilege IAM policies, data residency evaluation, AWS KMS/S3 bucket encryption verification, CloudTrail/CloudWatch collection, budgets and quotas, and an incident response plan. Separate real AWS test evidence from CI mocks.

No changes in this milestone deploy resources or generate AWS charges.
