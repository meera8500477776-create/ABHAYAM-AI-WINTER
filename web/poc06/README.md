# POC-06 — Accessible Web Dashboard

A responsive, browser-based demonstration of ABHAYAM AI's accessible sound-alert experience. All alerts are **simulated by button presses**: this is a user-interface POC, not live sound detection.

## Run locally (no account, database, downloads or cloud required)

From repository root:

```bash
python -m http.server 8080 --directory web/poc06
```

Open [http://localhost:8080](http://localhost:8080).

Optional tests (Node.js 20+):

```bash
node --test web/poc06/tests/*.test.js
node --check web/poc06/app.js
node --check web/poc06/alerts.js
```

## Features

- Seven event simulator buttons for possible fire/smoke alarm, siren, car horn, baby crying, doorbell, and knock.
- Responsive desktop/mobile layout, color **plus** prominent icons and text captions.
- Severity-specific alert presentation, polite/assertive screen-reader notifications, keyboard controls and skip link.
- One-click acknowledgement, session-only bounded history, and eight-second cooldown for low/medium-priority repeated events. High/critical events are not suppressed by that cooldown.
- Optional high contrast, larger text and vibration requests using `navigator.vibrate` where supported. Device support, browser permissions, OS settings and haptic output are **not guaranteed**.
- No API, microphone permission, cloud upload, storage API, user account, analytics or data transmission from application code. No external fonts or scripts.

## Safety and integration boundaries

This is **not** a certified emergency detector. Simulated alert buttons must not be mistaken for real sound detection. The 92% display is a **fixed simulated score**, not validated model confidence. Screen-reader live regions and responsive CSS are implemented but have not yet been evaluated with real assistive-technology users.

The browser UI independently implements the same seven event categories as the POC-04 Python alert engine; actual POC-05 YAMNet inference is **not connected** to this website yet. Connecting browser microphone capture, real model inference, device vibration verification, and permission UX are future milestones.

## Architecture

- `index.html`: semantic controls, status labels and page structure.
- `styles.css`: responsive visual design, contrast/large-text preferences and reduced-motion handling.
- `alerts.js`: pure testable alert decisions and session-history helpers.
- `app.js`: browser UI interactions and optional vibration request.
- `tests/alerts.test.js`: Node built-in test runner; zero npm dependencies.

This demo is intentionally local-first and avoids runtime secrets or deployment credentials.
