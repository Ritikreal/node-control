# Node Control

A mobile-first, AMOLED-style dashboard for the Node ESP32 desk companion.

## Deploy to Vercel

1. Import this repository into Vercel.
2. Select **Other** as the framework preset (static site).
3. Leave the build command empty and use the repository root as the output directory.
4. Deploy. Commits to `main` should trigger a redeploy when Git integration is enabled.

## Enable local live control

The dashboard supports the authenticated local API added to `Ritikreal/Desk-buddy-` on branch `RITIK`.

1. Update/flash the Node firmware from `arduino/NanShatta/NanShatta.ino`. This firmware change has **not** been compiled or tested on the physical board yet.
2. Open Serial Monitor at the baud rate used by your firmware and reboot Node. Copy the line beginning `[API] Local control key:`. The random key is stored in Node's Preferences and is not committed to this repository.
3. Make sure the iPhone/laptop and Node are on the same Wi-Fi network. Find Node's **station IP** in the serial logs or router's device list.
4. Open [Node Control](https://node-control.vercel.app/), enter the local IP and the control key, tap **Test**, then enable **Prefer live device**.
5. Tab selection, Focus start/pause/reset/duration, and personality cues are sent to Node. Spotify playback controls are not exposed by this API; Spotify itself continues to be controlled by Node's existing integration.

The local API currently provides:
- `GET /api/status`
- `POST /api/command` with actions `page`, `focus_start`, `focus_stop`, `focus_reset`, `focus_duration`, and `personality`
- A random device-local key in the `X-Node-Key` header and CORS preflight handling for browser access.

## Browser/network caveat

Vercel serves the dashboard over HTTPS, while the ESP32 local API uses HTTP. Some browsers—especially iPhone browsers—may block HTTPS pages from accessing local HTTP devices or require a local-network permission. CORS headers do not bypass browser mixed-content/private-network protections. If **Test** fails despite a correct IP and key, do not expose port 80 on your router or disable browser security. We'll need a local-page or authenticated relay approach for that browser.

## Preserved firmware behavior

The API was added to the existing web server and is intended to leave the OLED renderer, 30-second auto-cycle, Spotify, Discord, weather, Wi-Fi profile handling, and joystick code intact. Hardware behavior still needs a compile-and-flash test before this can be called finished.

Never commit the generated control key or other device credentials to GitHub.
