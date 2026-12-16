# NovaDroid Build, Configuration & Testing Guide

## 1. Python FastAPI Backend

### Local Zero-Config Run (SQLite)
```bash
cd backend
cp ../config/.env.example .env
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Interactive OpenAPI docs are available at `http://localhost:8000/docs`.

### PostgreSQL + Docker Compose Run
```bash
docker compose up --build
```
The PostgreSQL schema DDL in `backend/app/db/schema.sql` is mounted automatically on database initialization.

### Backend Integration Tests
```bash
cd backend
pytest -v
```

## 2. Android Studio Project (`android/`)

### Prerequisites
- Android Studio Jellyfish / Ladybug or newer (or CLI with Android SDK Platform 34 & Build Tools 34.0.0)
- JDK 17+ (configured for JVM target 17)
- `android/local.properties` containing `sdk.dir=/path/to/android-sdk`

### Build & Run Unit Tests
```bash
cd android
./gradlew testDebugUnitTest assembleDebug
```

### Android Studio Setup
1. Open `/path/to/project/android` in Android Studio.
2. Sync Gradle (`libs.versions.toml` defines all dependency versions centrally).
3. Run the `app` configuration on an Android 8.0+ (`minSdk 26`, `targetSdk 34`) device or emulator.
4. To connect to a local FastAPI backend from the Android emulator, set Backend URL in **Settings & Privacy** to `http://10.0.2.2:8000`.
