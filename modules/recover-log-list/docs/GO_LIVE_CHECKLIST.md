# Go Live Checklist

Use this as a readiness checklist before announcing a public release.

- Pricing reviewed and aligned with implemented billing capabilities.
- Legal pages drafted and linked from public docs.
- Billing keys configured in the deployment environment.
- Documentation published.
- Demo assets published.
- Support mailbox configured.
- Analytics validated.
- Backup policy set for database and uploaded media.
- Onboarding tested on a clean machine.
- API compile checks pass.
- Web lint, build, and audit pass.

Notes:

- Windows, Linux, iOS, and PWA packaging are scaffolds unless their packaging folders explicitly say otherwise.
- Stripe status endpoints report configuration state only; checkout is not implemented yet.
