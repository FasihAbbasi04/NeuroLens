# NeuroLens — Setup Guide

How to get NeuroLens running on any Windows laptop (for example a project partner's), show it live, and keep the
public link online. Written for team members who did not build the project themselves.

---

## 0. Access to the repository

The repository is **private**. The owner must first give the partner access:

1. On GitHub, open **github.com/bobmediamarketing-glitch/FYP → Settings → Collaborators → Add people**.
2. Enter the partner's GitHub username and send the invite.
3. The partner accepts the invitation from the email or from github.com/notifications.

---

## 1. Install the three tools (one time)

| Tool | Version | Download | Check it worked (in a new Command Prompt) |
|---|---|---|---|
| Git | any recent | https://git-scm.com/download/win | `git --version` |
| Python | **3.10, 3.11 or 3.12** (not 3.13) | https://www.python.org/downloads/ — tick **"Add python.exe to PATH"** | `py -3.12 --version` or `python --version` |
| Node.js | **LTS** (20 or newer) | https://nodejs.org | `node --version` |

Restart the laptop after installing if the check commands are "not recognized".

---

## 2. Download the project

Open **Command Prompt** in the folder where you want the project (for example Documents) and run:

```
git clone https://github.com/bobmediamarketing-glitch/FYP.git NeuroLens
cd NeuroLens
```

GitHub asks you to sign in the first time (a browser window opens). Use the account that accepted the invite.

---

## 3. One-time setup

In the `NeuroLens` folder, double-click **`SETUP.bat`**. It:

1. finds Python 3.10–3.12,
2. creates a private Python environment in `.venv` (nothing is installed system-wide),
3. installs the Python packages at the exact versions the models were trained with (5–10 minutes the first time;
   PyTorch is the CPU-only build, about 200 MB),
4. installs the app's packages and builds the web version of the app (`mobile/dist`).

It ends with **"Setup complete."** in green. If it stops with a red message, see section 8.

---

## 4. Run the demo on the laptop

Double-click **`RUN DEMO.bat`**. After about 30 seconds the browser opens **http://localhost:8000** with the app.

For the most realistic look on a computer, press **F12** in Chrome or Edge, click the phone icon
("Toggle device toolbar") and choose a phone such as "iPhone 12 Pro".

To stop: double-click **`STOP DEMO.bat`**.

---

## 5. Show it on a phone (temporary public link)

Double-click **`RUN PUBLIC DEMO.bat`**. It starts the app as in section 4, then opens a free public link through
Cloudflare (no account needed; the tool `cloudflared.exe` is downloaded once into the `tools` folder). The window prints:

```
Public link (phones and other computers):  https://something-random.trycloudflare.com
```

The link is also saved in **`DEMO_LINK.txt`**. Open it on any phone (mobile data or any Wi-Fi).

Keep in mind:
- The link works **only while this laptop is on, awake and online**. Plug the laptop in and disable sleep during demos.
- **Every start creates a new link**. Always send the latest link from `DEMO_LINK.txt`.
- If Windows Firewall asks about Python or cloudflared, click **Allow**.

For a link that does not depend on any laptop, use section 6.

---

## 6. Always-on public link (Hugging Face, free) — one-time setup

> **Already done for this repository.** The live app is at **https://bobs1122-neurolens.hf.space** and updates
> itself on every push to `main`. The steps below are only needed if the Space is ever moved to another account.

The repository contains a GitHub Action that builds the app and publishes it to a free Hugging Face Space every time
code is pushed to `main`. It needs one token, which only the account owner ever sees.

1. **Create a Hugging Face account** at https://huggingface.co/join (university email is fine).
2. **Create an access token**: profile picture → **Settings → Access Tokens → Create new token** → type **Write** →
   name it `neurolens-deploy` → **Create** → copy the token (starts with `hf_`).
3. **Add it to GitHub**: repository → **Settings → Secrets and variables → Actions**:
   - tab **Secrets** → **New repository secret** → Name `HF_TOKEN`, Value = the token → **Add secret**;
   - tab **Variables** → **New repository variable** → Name `HF_SPACE`, Value = `<your-hf-username>/neurolens`
     (for example `fasih-abbasi/neurolens`) → **Add variable**.
4. **Run it once**: repository → **Actions → Deploy to Hugging Face → Run workflow**. It takes about 3 minutes.
5. Hugging Face then builds the Space (first time 5–15 minutes; watch it at
   `https://huggingface.co/spaces/<your-hf-username>/neurolens`). When it says **Running**, the app is live at:

   **`https://<your-hf-username>-neurolens.hf.space`**

From then on every push to `main` updates the live app automatically, from any team member's laptop.

Notes:
- Free Spaces sleep after about 48 hours without visitors and wake up in about a minute when opened. Open the link
  yourself a few minutes before a presentation.
- Drawings sent to the public demo are stored anonymously and deleted whenever the Space restarts.

---

## 7. Everyday use

| I want to… | Do this |
|---|---|
| Get the latest changes | `git pull` in the project folder, then run `SETUP.bat` again if packages changed (it is safe to re-run) |
| Start / stop the demo | `RUN DEMO.bat`, `RUN PUBLIC DEMO.bat`, `STOP DEMO.bat` |
| Run the automated tests | `.venv\Scripts\python -m pytest -q ml\tests` and `.venv\Scripts\python -m pytest -q api\tests` |
| Open the slides, video, report | `docs\presentation\NeuroLens_FYP2_Mid.pptx`, `docs\presentation\NeuroLens_app_video.mp4`, `docs\supervisor_report\` |
| Understand the code | `docs/CODEBASE_GUIDE.pdf` |

### Developer mode on a phone (optional)

To try code changes instantly on a phone with **Expo Go** (from the Play Store / App Store):

```
cd mobile
npx expo start
```

Scan the QR code with Expo Go. The phone and laptop must be on the same Wi-Fi, the server must be running
(`RUN DEMO.bat`), and Windows Firewall must allow Python on private networks.

---

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| "Python 3.10, 3.11 or 3.12 not found" | Install Python 3.12 from python.org with "Add to PATH" ticked, close the window, run `SETUP.bat` again |
| "Node.js not found" | Install Node.js LTS, restart the laptop, run `SETUP.bat` again |
| Setup fails while downloading packages | Check the internet connection and run `SETUP.bat` again; it continues where it stopped |
| "The server did not start" | Another program uses port 8000: run `STOP DEMO.bat`, then `RUN DEMO.bat`. Details are in `tools\server.err` |
| The browser shows "Can't reach the NeuroLens server" | The server stopped; run `RUN DEMO.bat` again |
| Public link says "site can't be reached" | The link is from an earlier start or the laptop slept. Run `RUN PUBLIC DEMO.bat` and use the new link |
| Antivirus blocks `cloudflared.exe` | Allow it (it is Cloudflare's official tunnel tool), or use the Hugging Face link from section 6 |
| The Hugging Face Action fails at "Check settings" | The `HF_TOKEN` secret or `HF_SPACE` variable is missing or misspelled (section 6, step 3) |
| The Space shows "Build error" | Open the Space → **Logs**, and send the last lines to the team |
