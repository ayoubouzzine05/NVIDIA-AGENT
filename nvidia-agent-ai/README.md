# NVIDIA Agent AI

A complete **Multi-Agent Android AI Assistant** powered by **NVIDIA NIM API**, built with **React Native (Expo + TypeScript)** on mobile and **Python (FastAPI + SQLite)** on the backend.

- **Primary Language**: Moroccan Darija (`darija`)
- **Additional Languages**: Arabic (`ar`), French (`fr`), English (`en`)
- **Android Package**: `com.agentai.nvidiaassistant`
- **Budget**: 0 MAD (open-source stack + free NVIDIA NIM developer credits + SQLite + free DuckDuckGo search)

## Architecture

### Multi-Agent Backend (`backend/`)
1. **Planner Agent** (`app/agents/planner.py`): Decomposes complex requests and assigns specialized agents.
2. **Research Agent** (`app/agents/research.py`): Generates search queries, uses a replaceable free web-search provider (`DuckDuckGoFreeSearchProvider`), extracts page excerpts, and separates verified facts from assumptions.
3. **Coding Agent** (`app/agents/coding.py`): Routes coding tasks to `qwen/qwen2.5-coder-32b-instruct` (with fallback) and runs AST-validated Python checks in an isolated temporary subprocess (`app/services/sandbox_runner.py`).
4. **Tools Agent** (`app/agents/tools_agent.py`): Extracts PDF, DOCX, XLSX, CSV, TXT, JSON, and analyzes images via NVIDIA vision models; saves persistent memories; proposes confirmation-gated Android device actions.
5. **Supervisor Agent** (`app/agents/supervisor.py`): Reviews all agent outputs, detects conflicts/gaps, and synthesizes the final response in Darija, Arabic, French, or English.

### Mobile App (`mobile/`)
All 8 screens with an NVIDIA-inspired dark (`#0A0A0C` / `#76B900`) interface and vector icons:
1. Main AI Chat (`ChatScreen.tsx`)
2. Agent Activity / Task Progress (`AgentActivityScreen.tsx`)
3. Conversation History (`HistoryScreen.tsx`)
4. File Manager (`FileManagerScreen.tsx`)
5. AI Settings (`SettingsScreen.tsx`)
6. NVIDIA Model Selector (`ModelSelectorScreen.tsx`)
7. Memory Manager (`MemoryManagerScreen.tsx`)
8. Permissions & Android Integrations (`PermissionsScreen.tsx`)

---

## 1. Backend Setup & Run (Free Local or Cloud)

```bash
cd backend
cp .env.example .env
# Edit .env and set your NVIDIA_API_KEY and a strong APP_API_TOKEN
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Run automated tests:
```bash
cd backend
python3 -m unittest discover -s tests -v
```

### Free NVIDIA NIM API Key
1. Sign up at [build.nvidia.com](https://build.nvidia.com).
2. Generate an API key (`nvapi-...`).
3. Put it in `backend/.env` as `NVIDIA_API_KEY=nvapi-...`.
4. **Never** put `NVIDIA_API_KEY` in the mobile app or commit `.env` to Git.

---

## 2. Android APK Build & Installation

### Option A: Cloud APK Build via Expo EAS (Recommended)
```bash
cd mobile
npm install
npx eas-cli login
npx eas-cli build --platform android --profile internal
```
EAS will output a direct `.apk` download link for internal testing (`com.agentai.nvidiaassistant`).

### Option B: Local Android Gradle Build
Requires Android Studio / Android SDK (`ANDROID_HOME`) and JDK 17:
```bash
cd mobile
npm install
npx expo prebuild --platform android
cd android
./gradlew assembleRelease
```
The generated APK will be at `mobile/android/app/build/outputs/apk/release/app-release.apk`.

### Testing on Android
1. Install the APK on your Android device (enable *Install from unknown sources* if prompted).
2. Open **NVIDIA Agent AI** -> **More -> Settings**.
3. Set **Backend URL**:
   - Android Emulator: `http://10.0.2.2:8000`
   - Physical phone on same Wi-Fi: `http://<YOUR_PC_LAN_IP>:8000`
   - Cloud free-tier backend (Render/Railway/Fly.io): `https://<your-backend-url>`
4. Enter your `APP_API_TOKEN` matching `backend/.env`, tap **Save & Test Connection**.

---

## Known Free-Tier Limitations
- **NVIDIA NIM Free Tier**: Subject to free-tier credit/RPM rate limits; the backend handles `429` errors with automatic fallback to lighter models.
- **Moroccan Darija Speech Recognition**: Android TTS (`expo-speech`) supports `ar-MA`, `ar-SA`, `fr-FR`, and `en-US` with interruption support; STT relies on the device's Google Speech Services / keyboard dictation, so Darija dialect accuracy varies by device.
- **DuckDuckGo Free Search**: Rate-limited by DuckDuckGo if queried heavily; gracefully degrades with an explicit warning when unavailable.
