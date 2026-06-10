# Script agent guidance — cross-platform startup

## Purpose
- Provide one-click start/stop wrappers per platform.
- Keep root Docker workflow consistent across environments.

## Required scripts
- Windows: `start-windows.ps1`, `stop-windows.ps1`
- macOS: `start-mac.sh`, `stop-mac.sh`
- Linux: `start-linux.sh`, `stop-linux.sh`

## Behavior contract
- Start scripts must run `docker compose up --build -d` from repository root.
- Stop scripts must run `docker compose down` from repository root.
- Start scripts should print service status (`docker compose ps`) after boot.

## Safety and simplicity
- Keep scripts minimal and idempotent.
- Do not add platform-specific features unless required for MVP startup.
