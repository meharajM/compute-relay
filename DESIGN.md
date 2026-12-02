# Compute Relay UI Design System

## Visual direction

Restrained light. A developer sets up and checks a Mac or Linux workstation in a home or office, usually focused on the setup task and occasionally checking worker health. Use a warm neutral surface and crisp, high-contrast text; reserve color for actions and meaningful connection state.

Interaction references: Apple System Settings for native setup controls, Tailscale for trusted device pairing, and Raycast for a compact utility surface.

## Color tokens

```css
:root {
  color-scheme: light;
  --canvas: oklch(97.5% 0.012 78);
  --surface: oklch(99.2% 0.007 78);
  --surface-subtle: oklch(95.2% 0.016 78);
  --text: oklch(25% 0.018 258);
  --text-muted: oklch(48% 0.02 258);
  --line: oklch(87% 0.014 78);
  --accent: oklch(48% 0.15 254);
  --success: oklch(43% 0.12 151);
  --warning: oklch(48% 0.13 75);
  --danger: oklch(49% 0.17 28);
  --focus: oklch(50% 0.16 254);
}
```

Check text and control contrast against WCAG AA before release. Never rely on color alone for state.

## Typography

Use the native system sans stack: `-apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif`. Use 14px body text, 12px secondary labels, 20px screen titles, and restrained weight changes. Keep instructional copy under 72 characters per line where practical.

## Layout and components

- Use a single-column guided setup and a compact dashboard with a clear role/status header.
- Show the role control, Start/Stop state, current connection, and next action before optional capabilities.
- Use cards only to separate distinct system states. Prefer rows and grouped settings for package checks, services, and agent connections.
- Use standard segmented controls, buttons, text fields, progress, and confirmation dialogs.
- Reserve the primary accent for the current role, keyboard focus, and the main action. Success, warning, and failure use icon/text plus their semantic color.
- Design empty, checking, installing, waiting for approval, ready, stopped, failed, retry, offline, and repair states.

## Interaction and accessibility

- Support full keyboard navigation and visible focus.
- Label controls for screen readers and announce asynchronous setup progress and completion.
- Honor `prefers-reduced-motion`; use short opacity/transform transitions only.
- Preserve focus after errors and retries. Do not block status details behind a modal.
