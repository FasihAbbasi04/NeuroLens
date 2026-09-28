# NeuroLens mobile app

Expo (SDK 57, React Native, TypeScript, Expo Router). Runs in **Expo Go** on Android or iOS; no native build needed.

## Screens

| Route | Screen |
|---|---|
| `/` | Welcome, what the test does, consent |
| `/profile` | Age band, sex, writing hand, finger or stylus (all optional) |
| `/calibrate` | Match a box to a bank card / CNIC (85.6 mm) so drawings are measured in mm |
| `/task/[id]` | The 6 tasks: spiral, wave, lines, circle, clock, memory. Intro → draw → upload → next (or redo) |
| `/results` | Parkinson's and Alzheimer's cards: level, score, top 3 reasons, disclaimer |
| `/settings` | Server address and connection test, reset calibration |

Touch capture (`src/lib/recorder.ts`): every touch event is stored as `[x_mm, y_mm, t_ms, pen]` using the OS event
timestamp, with pen 0 at each lift. The app sends raw strokes; all features are computed on the server with the same
code used in training.

## Run on your phone

1. Install **Expo Go** from the Play Store.
2. Start the API on the PC so the phone can reach it:
   ```bash
   cd api
   ../../NeuroLens-repo/.venv/Scripts/python -m uvicorn neurolens_api.main:app --host 0.0.0.0 --port 8000
   ```
   Allow Python through Windows Firewall on private networks the first time.
3. Find the PC's Wi-Fi IPv4 address with `ipconfig` (for example 192.168.1.23).
4. Start the app:
   ```bash
   cd mobile
   npm install
   npx expo start
   ```
   Scan the QR code with Expo Go. The phone and PC must be on the same Wi-Fi.
5. In the app, open **Settings**, enter `http://<PC-IP>:8000`, and tap **Save and test connection**.

## Checks

```bash
npx tsc --noEmit
npx expo lint
npx expo-doctor
```

All three pass as of 28 Sep 2026.
