# Product

## Register

product

## Users

Independent developers who use a Mac or Linux workstation as a host or worker. They want to connect their own computers and send coding work to another machine without using a terminal to install, pair, or manage Compute Relay.

## Product Purpose

Compute Relay gives a user a clear, secure way to set up either computer as a host or worker, pair machines on an existing LAN or VPN, and start remote work. Success means the app reports readiness only after the selected role, SSH connection, and agent integration have passed real checks.

## Brand Personality

Focused, trustworthy, practical. The interface should make setup and connection state easy to understand without asking the user to learn SSH or package management.

Reference points: Apple System Settings for familiar setup controls, Tailscale for machine identity and pairing, and Raycast for a compact desktop utility.

## Anti-references

- Terminal-first setup presented as the normal path.
- False “connected” or “ready” messages based only on saved settings.
- Dense neon dashboards, decorative graphs, or status color without meaning.
- Destructive repair or removal that erases user projects or unrelated SSH keys.

## Design Principles

- Show verified state and the next useful action.
- Keep host and worker setup in one consistent role flow on both platforms.
- Ask for approval at the operating-system or identity boundary and explain what it authorizes.
- Make retries safe and preserve unrelated user configuration.
- Keep remote work available when the app window is closed, while making Start and Stop explicit.

## Accessibility & Inclusion

Meet WCAG AA contrast. Support keyboard-only use, visible focus, screen-reader labels, clear text in addition to status color, scalable text, and reduced motion.
