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

## Firmware updates (USB only)

Node Control intentionally does **not** provide firmware updates over Wi-Fi. Firmware changes must be installed over USB using Arduino IDE or Arduino CLI after checking out the firmware repository's `RITIK` branch and compiling for the PC GLYPH S3. The firmware CI artifact is for build inspection/manual USB workflows; the dashboard cannot upload it to Node.

The setup and recovery controls remain available over the local network for Wi-Fi recovery and configuration. They do not update firmware.

## Local API

- `GET /api/status`
- `POST /api/command` supports page, mode, standby style, setup enter/exit, Focus/countdown controls, personality, manual Quiet Mode, scheduled quiet hours (`quiet_hours`), one daily routine schedule (`routine_schedule`), animation intensity, short messages, Study/Chill/Gaming/Night routines, and task actions (`task_add`, `task_complete`, `task_reopen`, `task_delete`).
- Personality presets include Chill, Playful, Focused, Hype, Cozy, Curious, Sleepy, Minimal, Gremlin, Butler, Gamer, Tsundere, and Silent. The preset and ambient-dialogue interval persist in device Preferences.
- Quiet Mode suppresses ambient banter but still permits explicit messages. Animation intensity levels are Subtle, Balanced, and Lively.
- The message action accepts 1–72 characters. Routines: Study opens Focus and starts it if idle; Chill returns to Clock; Gaming opens Discord; Night selects Standby / Deep Space.
- Live status also reports personality, quiet mode, animation intensity, uptime, free heap, chip model, and Wi-Fi RSSI.
- The task queue holds up to five device-persisted tasks (48-character titles). Add a reminder offset in minutes; timed reminders require Node's NTP clock to be synced, and Quiet Mode defers OLED alerts. `GET /api/status` returns the task list.
- Scheduled quiet hours persist start/end times and use Node's synced local clock. They suppress ambient/page/weather/countdown dialogue and defer reminders, while explicit commands remain available. The Face & Animation Lab is a website-only preview and does not change the live OLED.
- Auth uses a random device-local key in the `X-Node-Key` header.
- The local control page uses same-origin requests to avoid CORS and HTTPS-to-HTTP fetch restrictions.

## Roadmap

The staged firmware and website plan is tracked in [NODE_2.0_ROADMAP.md](https://github.com/Ritikreal/Desk-buddy-/blob/RITIK/NODE_2.0_ROADMAP.md). Recent firmware commits have passed CI compilation; the firmware has not been flashed or verified on the physical board yet.

## Scope and caveats

The API can switch OLED pages, switch between Desk and Standby without opening setup, change Standby animation style (Coding/Gaming/Studying/Wandering), control Focus, send eight personality cues (Chill/Playful/Focused/Hype/Cozy/Curious/Sleepy/Minimal), and enable/exit the setup Wi-Fi access point remotely for recovery. It does **not** control Spotify playback directly; Spotify continues to be handled by Node's existing integration. The API was added to the existing web server and is intended to preserve the OLED renderer, 30-second auto-cycle, Spotify, Discord, weather, Wi-Fi profile handling, and joystick behavior. Compile, flash, and hardware tests are still required before calling the integration finished.

Never commit the generated control key or other device credentials to GitHub.

- The daily routine scheduler supports one persisted local-time trigger for Study, Chill, Gaming or Night and uses Node's synced clock. It runs once per day and can be changed or disabled from either controller.
