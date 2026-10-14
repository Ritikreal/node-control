# Node Control

A mobile-first, AMOLED-style dashboard for the Node ESP32 desk companion.

## Current status

This repository currently contains a **front-end preview**. Tab switching, Focus timer, personality selection, and music controls are local simulations; they do not yet control the ESP32.

## Deploy to Vercel

1. Import this repository into Vercel.
2. Select **Other** as the framework preset (static site).
3. Leave the build command empty and use the repository root as the output directory.
4. Deploy.

## Local connection integration

The connection panel currently attempts to read `GET /api/status` from the configured Node base address. Before live control can work, firmware needs a documented API, including status/state reads, command handling, CORS policy, and a secure connection plan for an HTTPS-hosted page. Do not expose an unauthenticated ESP32 control API to the public internet.

A Vercel HTTPS page may be blocked by mobile Safari when it attempts to fetch an HTTP address on the local network. Verify browser behavior and choose a suitable secure local/remote bridge before enabling real device commands.

## Planned integration

- Read device state and connection health.
- Switch OLED pages and trigger supported Focus actions.
- Synchronize personality and settings only where the firmware supports them.
- Keep the firmware's existing OLED UI, Spotify, Discord, weather, and joystick behavior unchanged until integration is tested.

No secrets, device credentials, or API keys should be committed to this repository.
