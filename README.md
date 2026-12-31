# PolarBear Telemetry for Sim Racing — v0.6

**Experimental release.** A lightweight, original racing dashboard for Mac + iPad, with F1 25 / 2026 Season Pack (2025 / 2026 UDP formats), GT7 (standard 296-byte A packet) and a simulated demo. No subscriptions, Xcode, code signing, or external Python packages. The dashboard currently uses the Apex Max Edition interface.

**Quick start:** [English installation guide](INSTALL.md) · [คู่มือติดตั้งภาษาไทย](INSTALL.th.md). Open `START_HERE.html` for the bilingual offline guide (also available from Connect).

## Run
1. Extract this ZIP on your Mac.
2. Open `Start.command` (or in Terminal, cd into the extracted ApexTelemetry folder and run `python3 server.py`). Python 3.9+ is required. If macOS blocks the downloaded script, use the Terminal command instead. Python is available at https://www.python.org/downloads/macos/.
3. The Terminal prints a local URL like `http://192.168.1.10:8765`. On the iPad, open that exact URL in Safari. Mac, iPad and PS5 must be on the same LAN, not isolated guest networks. Allow Python incoming access if macOS asks. Do not port-forward the server; it is for your trusted local network only.
4. Optional: Safari Share → Add to Home Screen. Leave the Terminal running; the launcher prevents idle sleep while running. The Mac may still sleep if you close its lid.
5. The initial Demo mode includes fictional laps and live simulated telemetry. Select **Analysis** to compare the example laps immediately.

## Real games
Open Connect in the dashboard.
- **F1 25:** select F1 25 / 26 and Apply. In F1 25 settings: UDP Telemetry On, Broadcast Off, UDP IP Address = Mac IP shown in Connect, Port 20777, Send Rate 20 or 60 Hz, UDP Format **2025** for 2025 cars or **2026** for the 2026 Season Pack. Start a timed session.
- **GT7:** enter your PS5's IPv4 address (Settings → Network → Connection Status), select GT7, Apply, and start driving. The receiver sends the heartbeat to the console and listens for standard telemetry packets on UDP 33740. Track name is unknown because this GT7 packet doesn't reliably identify it; compare only laps from the same session on the same track.
- Finish at least two full laps; if you connect mid-lap, the incomplete first lap is excluded. Real completed laps are saved automatically under `sessions/` as JSON. Sessions page includes CSV exports. To preserve data, back up this folder before updating.
- Analysis compares distance-aligned speed/throttle/brake and approximate time delta, flags the highest-loss 10% distance segments, and suggests things to inspect. This is a deterministic coach, not an LLM. It does not claim a braking or racing-line change will guarantee an improvement.

## Car Setup Advisor
- **2026 Red Bull Racing community baselines:** all 24 calendar circuits plus Imola, for dry Race and Time Trial. The app recognizes the team, circuit and session automatically; the baseline table compares the current setup with a per-setting median and observed range. Qualifying uses Time Trial as a labelled proxy.
- The snapshot (31 Dec 2026) aggregates 202 distinct sampled [F1Laps community submissions](https://www.f1laps.com/f1-26/setups/) across 50 track/session groups (2–7 samples each). Duplicates were removed; wheel samples are preferred when at least three were available, otherwise mixed controls are included. Each field uses the lower observed median; the combined setup has not been tested. Source URLs and counts are included in `setup_baselines.json`. Wet, reverse layouts, other teams and 2025 cars are not covered. Apply values manually and refine using handling feedback; ranges are descriptive, not guaranteed recommendations.
- F1 25 automatically reads team, track, weather, temperatures and the player's actual car setup from the 2025 session, participants and car setup packets.
- Car Setup tab: see current setup values in six groups, choose Race, Qualifying or Time Trial and report a handling symptom. Original track-specific downforce profiles and small adjustment suggestions are heuristic starting experiments, not validated optimum setups. Team/track is displayed automatically; the actual setup and your reported handling determine the suggested changes, not an arbitrary team coefficient.
- Setup remains manual in the game. Test one change per pair of comparable laps. Completed new F1 laps carry setup snapshots; Analysis shows differences between selected and reference lap. If settings changed during a lap the comparison is flagged.
- GT7 shows its car ID and accepts a manually entered track; suggestions are qualitative because the standard packet does not include the tuning sheet.
- To update from an earlier version, stop the old server, extract the new release to a new folder and copy the existing `sessions/` JSON files into the new folder. Older files are compatible but will not contain setup snapshots.

## Race Engineer & adaptive setup (v0.4)
- Live dashboard includes a compact Race Radio notice; the Engineer tab shows the current lap / race length, gaps, race-control state, fuel margin, ERS, tyre wear, game-reported pit window and latest strategy messages where available. The app reads F1's 2025 lap, session, status and damage packets, not the game's audio conversations. GT7 has basic position/lap/fuel data only and estimated fuel consumption after comparable complete laps; missing fields remain unavailable.
- Engineer refreshes about once per second. Enable optional voice radio via the button on Live or Engineer, select Race alerts only or Race + driving coach, and use Test voice. It uses the browser/iPad system speech voice (English), does not imitate the game engineer, and spaces alerts by at least 14 seconds. A system voice may require local voice download or depend on device/browser settings. Keep Safari active and iPad screen awake; background operation is not guaranteed.
- Driving coach automatically compares distance-aligned live pace against a comparable session lap and may show an approximate upcoming reference braking zone for F1. It provides an automatic lap review after completed comparable laps. Because of sampling, latency, fuel, traffic and tyre variation the cue is an approximate reference, not a real-time command or exact safe braking point.
- Setup Advisor continues reading actual current F1 values dynamically. Repeated losses highlight the same segment over multiple laps; the coach asks for a handling symptom instead of guessing its cause. An observed setup experiment is suggested when the current and alternative setup differ in only one setting (excluding fuel-load configuration), each has at least two comparable valid laps in the same session, with same car/track/compound, similar wet/dry state, fuel at lap start (within 4 kg), tyre age (within 3 laps), track temperature (within 5°C), and no setup changes or pit/caution during the laps. A median advantage of at least 0.15 s is required. This is observational and can be confounded by driving/traffic; no automatic game control, no guaranteed fastest setup.
- Pit window and predicted rejoin are game-reported plan, not independent optimization. Fuel margin is an estimate, tyre-wear bands are heuristic, and weather forecasts are game predictions. Follow in-game race-control messages and apply only in-game permitted setup changes. No opponent tyre strategy model or audio recognition. Voice uses the device's system speech feature rather than ChatGPT or a paid AI API. Live console, actual iPad Safari rendering and spoken radio still need validation.
- New recordings save fuel, compound, tyre age, pit/caution and setup context. Older recordings remain readable in Analysis but lack new context for adaptive recommendations. Live coaching uses current-session laps only.

## Limits
This is a working initial build tested on generated UDP packets, HTTP endpoints and JavaScript syntax, not yet on a physical console or iPad. Real-console validation is required. GT7 uses community-documented, unofficial packets; GT7 pause, network losses or updates may affect recording. The GT7 distance estimate integrates speed; estimates are approximate and lap validity is not reliably reported by GT7. The F1 trace is sampled using the latest lap-distance packets; the phase alignment is approximate. Compare matching car, track, conditions, game mode and session, preferably valid laps. No data is sent outside the LAN. No authentication; only use on a trusted private network. ERS and tyre wear now read from F1 25; gap ahead/behind is available in F1 when valid. GT7 does not reliably expose these race-strategy fields. No precise corner detection or optimized pit strategy in this build. Car setup advice is not validated with live console sessions.

## Protocol references
- EA official F1 25 UDP specification: https://forums.ea.com/blog/f1-games-game-info-hub-en/ea-sports%E2%84%A2-f1%C2%AE25-2026-season-pack-udp-specification/12187347
- F1 25 field offsets: https://chbinousamy.github.io/f1-telemetry-docs/data-format/
- GT7 packet reference: https://github.com/Bornhall/gt7telemetry

## Energy planner (v0.5)
- Energy tab reads battery store, MGU-K power, per-lap deployed/harvested energy, 2026 harvest limit, and 2026 Active Aero / Overtake state where reported. 2026 packet format support is based on documented packet layouts and synthetic tests, not console validation.
- Complete clean laps in the same session, track, car, formula, tyre compound and weather to produce a 20-zone map from actual measured distance and energy counters. It highlights possible acceleration/boost zones, observed net recovery and conservative management. A finish reserve estimate assumes the reference lap's remaining net energy repeats; this is not an optimizer or guarantee.
- Race + driving coach voice mode includes selected energy prompts. It never presses any buttons for you. The demo is fictional. F1 2026 setup advice uses small, conservative adjustments for supported formula categories; these are experiments, not validated presets.
- Packet reference: https://github.com/MacManley/f1-26-udp (2026 specification mirror).


## v0.6 — Benchmark, live pedals, and source-aware dashboard

- Analysis selects the fastest eligible other lap from the same session/car by default, or allows manual benchmark selection. Compare speed, throttle, brake, elapsed time, four distance-weighted pedal metrics, ten track segments, and a synchronized distance cursor. GT7 lap validity and its integrated distance are not independently verified.
- Live speed and pedal history share an elapsed-lap-time axis. Current pedal percentages are shown separately.
- F1 Energy & Aero combines ERS action cues, battery, harvesting, Overtake and Active Aero (when the 2026 regulations are reported). AA availability is observed from fresh game packets; the coarse map is held in browser memory, not a saved circuit optimizer. Activation remains manual.
- F1-specific items are hidden in GT7 mode, and GT7-specific input/advice is hidden in F1 mode. Sessions and Analysis filter to the selected source.
- Source and last valid PS5 IPv4 address are stored locally in `settings.local.json` after applying a connection. F1 mode, UDP ports 20777/33739/33740 and web port 8765 are unchanged. The Mac's IP is discovered each run. The settings file is ignored by Git and is not included in a fresh clone. Copy `settings.example.json` if you prefer manual configuration.
- Run the test suite with `python3 -m unittest -v test_server`. HTTP/UDP integration tests use temporary ports/settings and should be run in an environment permitting local sockets.

## OBS Racing HUD

Add two independent OBS Browser Sources above the capture-card source, both at 30 FPS:
- Wheel dash: `http://127.0.0.1:8765/overlay/hud` (600 × 220). Gear, speed, RPM, tyre temperatures, fuel and lap; F1 also shows brake bias, differential setup, wear, ERS and aero/DRS when fresh.
- Pedal trace: `http://127.0.0.1:8765/overlay/pedals` (480 × 170). Rolling 15-second throttle/brake history; place under the time delta.

Play on the capture card's HDMI passthrough display rather than the OBS preview to avoid capture-preview latency. Custom web overlays appear on the stream, not in the PS5 game's own display.

## License & Credits

PolarBear Telemetry is a personal side project built for fun and a love of sim racing.

Feel free to use, modify, and share it for non-commercial purposes under the [PolyForm Noncommercial License 1.0.0](LICENSE).

Just a few things to keep in mind:

- Don't sell it or use it commercially without permission.
- Keep the original [license and credits](NOTICE) when sharing or modifying it.
- If you build something based on this project, a credit and a link back to this repository would be appreciated.

**Created by:** Kunanon Burathep  
**Built with:** ChatGPT 6.3 Astra

**ภาษาไทย:** โปรเจกต์นี้ทำขึ้นเป็นงานอดิเรกสำหรับคนชอบ Sim Racing สามารถนำไปใช้ แก้ไข และแชร์ต่อได้ฟรี ขอแค่อย่านำไปขายหรือใช้เชิงพาณิชย์โดยไม่ได้รับอนุญาต และอย่าลืมให้เครดิตกันด้วยครับ

For privacy and security information, see [SECURITY.md](SECURITY.md).

Happy racing! 🏎️
