# Working on h6-gps-tracker

- Keep firmware/, backend/, frontend/, and infrastructure/ independently understandable.
- Record architecture, security, UX, and scope choices in DECISIONS.md.
- Never commit tokens, .env files, device provisioning files, private keys, or AWS credentials. Examples must contain placeholders only.
- Device authentication and dashboard authentication are separate trust boundaries. Authorize device ownership on every dashboard request.
- Keep ingestion replay-safe, latest position monotonic, history visibility limited to 30 days, and offline data durable until acknowledged.
- TLS must validate the server certificate and hostname. Never add an insecure fallback.
- Run relevant tests and builds before reporting completion. State which checks actually ran; hardware and live cloud checks must not be inferred from mocks.
- Prefer low-cost managed services; no VPC/NAT, WebSocket service, or always-on server without a documented need.
- Firmware changes affecting pins, modem commands, power, timing, flash durability, TLS, or sleep require the hardware checklist in docs/HARDWARE_VALIDATION.md.
- Do not deploy or publish secrets through build-time frontend variables; VITE_* values are public.
