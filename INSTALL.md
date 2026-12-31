# Quick installation guide

[ภาษาไทย](INSTALL.th.md) | [Back to README](README.md)

PolarBear Telemetry runs on your Mac and receives live telemetry from your PS5. You can view it on your Mac or iPad. No paid API, subscription or additional Python packages are required.

## 1. What you need

- Mac with Python 3.9 or newer ([download Python](https://www.python.org/downloads/macos/)).
- PS5 with F1 25 (including the 2026 Season Pack) or Gran Turismo 7.
- Mac, PS5 and optional iPad on the **same home network**. A wired PS5 is fine.

## 2. Start the app on your Mac

1. On GitHub, select **Code → Download ZIP**, then extract it.
2. Open the extracted folder and double-click **Start.command**.
3. Keep the Terminal window open. The dashboard opens in Safari.

If the downloaded launcher cannot open, open Terminal, type `cd ` followed by a space, drag the extracted folder into Terminal, press Return, then run:

```bash
python3 server.py
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765) on your Mac. Choose **Connect** to see the Mac's current IP address. The first launch is in Demo mode; the app remembers the last selected source after you apply a connection.

## 3. Connect F1 25 / 2026 Season Pack

In PolarBear Telemetry, open **Connect → F1 25 / 26 → Apply connection**.

On PS5, open **Game Options → Settings → Telemetry Settings**:

| Setting | Value |
|---|---|
| UDP Telemetry | On |
| UDP Broadcast Mode | Off |
| UDP IP Address | Your **Mac's IP** shown on Connect |
| UDP Port | 20777 |
| UDP Send Rate | 20 Hz |
| UDP Format | 2025 for the standard format; 2026 for the Season Pack data |

Start Time Trial or Practice and start driving.

## 4. Connect Gran Turismo 7

1. On PS5 open **Settings → Network → Connection Status → View Connection Status**.
2. Note the console's IPv4 address.
3. In the dashboard open **Connect → Gran Turismo 7**.
4. Enter the **PS5's IP**, not your Mac's IP, and select **Apply connection**.
5. Start GT7 Time Trial and begin driving.

No in-game UDP settings are required for GT7. The app sends its heartbeat to UDP 33739 and receives telemetry on UDP 33740 automatically.

## 5. View on iPad

Open Safari on the iPad. Enter the Mac URL shown in Terminal or Connect (for example, `http://192.168.1.10:8765`). Use your actual Mac address, not the example.

Optional: **Share → Add to Home Screen**. Keep the Mac server running and the iPad on the same network.

## 6. Check the connection and record laps

| Dashboard status | Meaning |
|---|---|
| Demo mode | Simulated data only |
| Waiting for game | No fresh game telemetry |
| Live connected | Live data is arriving |
| ● REC | Current lap samples are being collected |

Drive three complete laps first. Then open **Analysis** to compare the selected lap against the fastest eligible other lap from the same session. For F1, open **Energy & Aero** to inspect ERS and Active Aero where available; GT7 does not show F1-only features.

## Troubleshooting

- **Waiting for game:** start an actual timed lap; check the selected source and the game's IP settings.
- **F1 not connected:** use the Mac's IP, UDP 20777 and a supported format (2025 or 2026).
- **GT7 not connected:** use the PS5's IPv4 address. Check that GT7 is running and that another telemetry app is not occupying the same UDP port on the Mac.
- **iPad cannot open the page:** check that the Mac opens the dashboard, then check its current LAN address and that the devices are not on an isolated guest network. Allow Python local-network access if macOS requests it; do not disable security protections.
- **GT7 says Unknown track:** expected; track identity is not reliably included in the supported GT7 packet.
- **No recorded laps:** finish full laps. An incomplete first lap might be excluded.

## Updating or moving the app

Stop the running server before updating. Back up `sessions/` (lap recordings) and `settings.local.json` (private connection settings), then preserve these files in the new installation. Run Start.command again. These files are ignored by Git.

Use only your trusted local network. The dashboard has no authentication; do not expose or port-forward it to the Internet. This is experimental simulator telemetry software, not a guaranteed optimal race engineer.

## OBS racing HUD

On the same Mac, add two OBS **Browser Sources** at 30 FPS: wheel dash `http://127.0.0.1:8765/overlay/hud` (600 × 220) and pedals `http://127.0.0.1:8765/overlay/pedals` (480 × 170). Position independently above the capture-card source. Keep the server running, no custom CSS needed. Play via HDMI passthrough, not OBS preview, for lower display latency.

For dry 2026 Red Bull Racing sessions, Car Setup includes community reference values for all 24 calendar circuits plus Imola. Select Race or Time Trial (Qualifying uses Time Trial as a proxy), compare values, set them manually, and select handling feedback only after driving. Source links and sample counts appear in the table; this is a sampled starting point, not a validated fastest setup.
