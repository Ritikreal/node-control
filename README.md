# Node Control

A mobile-first, AMOLED-style dashboard for the Node ESP32 desk companion.

## Deploy to Vercel

1. Import this repository into Vercel.
2. Select **Other** as the framework preset (static site).
3. Leave the build command empty and use the repository root as the output directory.
4. Deploy. Commits to `main` should trigger a redeploy when Git integration is enabled.

## Flash and connect Node

The firmware integration is in `Ritikreal/Desk-buddy-`, branch `RITIK`, file `arduino/NanShatta/NanShatta.ino`.

1. Fetch/pull the latest `RITIK` branch. GitHub Actions has compiled the recent firmware changes for the ESP32-S3 target, but the latest source still needs to be flashed and tested on the physical board.
2. Open Serial Monitor at the baud rate used by the firmware and reboot Node. Copy the line beginning `[API] Local control key:`. The random key is stored in Node's Preferences and is not committed to this repository.
3. Put your iPhone/laptop and Node on the same Wi-Fi network. Find Node's station IP in Serial Monitor or your router's device list.
4. Open [Node Control](https://node-control.vercel.app/), enter Node's local IP, and use **Open direct local control**. Enter the control key on the local page and tap **Connect**.
5. For direct local control on the same Wi-Fi, the page is `http://NODE-IP/control`. For the Node setup hotspot, join `NODE-SETUP-…` (password `node-setup`) and open `http://192.168.4.1/control`.
6. The Vercel dashboard can also attempt its live API test. If the browser blocks HTTPS-to-local-HTTP requests, use the direct local page; don't expose Node's port 80 to the public internet.

## Update Node firmware over Wi-Fi

Once Node is already running an OTA-capable firmware build, you can install later application updates from your phone without a USB cable:

1. Open the [Node firmware GitHub Actions workflow](https://github.com/Ritikreal/Desk-buddy-/actions/workflows/node-firmware-compile.yml?query=branch%3ARITIK), open a successful run for the desired commit, and download its `node-firmware-<commit>` artifact.
2. Extract the artifact ZIP and select only `NanShatta.ino.bin`.
3. Keep your phone and Node on the same Wi-Fi. Open the hosted dashboard, enter Node's local address and control key, then use **Wi-Fi firmware update** to choose the `.bin` and start the upload.
4. Keep Node powered during upload. Wait for the success message and reboot, then test the connection again.

The hosted HTTPS page may be blocked by browser security when contacting a local HTTP device. If so, open `http://<Node-IP>/control` directly on the same Wi-Fi and use the embedded **Firmware update** control. For recovery through the setup hotspot, use `http://192.168.4.1/control` after joining `NODE-SETUP-…` (password `node-setup`).

Only upload the compiled application `.bin` file—not a ZIP, merged image, bootloader, partition table, ELF or filesystem image. The first OTA-capable firmware still needs to be installed over USB if the currently flashed firmware does not have the OTA endpoint. Keep USB recovery available for the first OTA test; automatic boot rollback has not been proven on the physical device.

## Local API

- `GET /api/status`
- `POST /api/command` supports page, mode, standby style, setup enter/exit, Focus controls, personality, quiet mode, animation intensity, short messages, and Study/Chill/Gaming/Night routines.
- Personality presets include Chill, Playful, Focused, Hype, Cozy, Curious, Sleepy, Minimal, Gremlin, Butler, Gamer, Tsundere, and Silent. The preset and ambient-dialogue interval persist in device Preferences.
- Quiet Mode suppresses ambient banter but still permits explicit messages. Animation intensity levels are Subtle, Balanced, and Lively.
- The message action accepts 1–72 characters. Routines: Study opens Focus and starts it if idle; Chill returns to Clock; Gaming opens Discord; Night selects Standby / Deep Space.
- Live status also reports personality, quiet mode, animation intensity, uptime, free heap, chip model, and Wi-Fi RSSI.
- Auth uses a random device-local key in the `X-Node-Key` header.
- The local control page uses same-origin requests to avoid CORS and HTTPS-to-HTTP fetch restrictions.

## Roadmap

The staged firmware and website plan is tracked in [NODE_2.0_ROADMAP.md](https://github.com/Ritikreal/Desk-buddy-/blob/RITIK/NODE_2.0_ROADMAP.md). Recent firmware commits have passed CI compilation; the firmware has not been flashed or verified on the physical board yet.

## Scope and caveats

The API can switch OLED pages, switch between Desk and Standby without opening setup, change Standby animation style (Coding/Gaming/Studying/Wandering), control Focus, send eight personality cues (Chill/Playful/Focused/Hype/Cozy/Curious/Sleepy/Minimal), and enable/exit the setup Wi-Fi access point remotely for recovery. It does **not** control Spotify playback directly; Spotify continues to be handled by Node's existing integration. The API was added to the existing web server and is intended to preserve the OLED renderer, 30-second auto-cycle, Spotify, Discord, weather, Wi-Fi profile handling, and joystick behavior. Compile, flash, and hardware tests are still required before calling the integration finished.

Never commit the generated control key or other device credentials to GitHub.
