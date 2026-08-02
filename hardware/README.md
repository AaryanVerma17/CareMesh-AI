# CareMesh AI — Hardware

This directory documents the two physical devices in the CareMesh AI
architecture and ships a structural ESP32 firmware skeleton. **None of this
is required to run the software demo** — the backend's simulation layer
(`backend/app/vision`, `backend/app/vitals`, `backend/app/voice`) stands in
for real hardware until you flash and connect actual devices.

## A. Smart Patient Band (`esp32/`)

Wearable device built on an ESP32, publishing sensor data over MQTT:

| Component | Purpose |
|---|---|
| ESP32 | Wi-Fi microcontroller, runs `src/main.cpp` |
| MAX30102 | Heart rate + SpO2 (I2C) |
| MPU6050 | Accelerometer/gyro — motion & fall detection (I2C) |
| MLX90614 | Non-contact IR skin temperature (I2C) |
| SOS button | Panic button, debounced digital input |

Build with [PlatformIO](https://platformio.org/):

```bash
cd hardware/esp32
pio run                 # build
pio run -t upload       # flash
pio device monitor      # serial logs
```

Before flashing, edit `src/config.h` with real Wi-Fi/MQTT credentials —
**never commit real credentials**; treat that file like a local secret once
populated.

Sensor logic in `src/sensors/*.cpp` is a structural reference: I2C
`begin()` calls are present but the actual vendor libraries are commented
out in `platformio.ini` until you're ready to wire in real hardware, so the
firmware compiles cleanly today and reports `sensorOk=false` /
safe-fallback values rather than crashing.

## B. CareMesh Guardian Station

A Raspberry Pi (or similar edge computer) intended to run:

- Camera (for the Vision Agent's real backend — see
  `backend/app/vision/interfaces.py`, `OpenCVVisionBackend` /
  `MediaPipeVisionBackend`)
- Microphone + speaker (for the Voice Agent's real backend — see
  `backend/app/voice/interface.py`)
- Small display, buzzer, and status LEDs for local feedback
- Wi-Fi uplink to the CareMesh backend

The Guardian Station is intentionally not a separate codebase in this
prototype: it is expected to run the same `backend/` service (or a thin
client that calls its REST/WebSocket API) directly on the edge device.

## Hardware abstraction

The backend never talks to hardware directly in a way that would crash if
a device is missing. `HARDWARE_TRANSPORT` (simulation | http | mqtt) in
`.env` controls how sensor data reaches the backend; `simulation` is the
default and requires no hardware at all. Wiring an MQTT broker (e.g.
Mosquitto) to receive the Band's publishes and forward them into the
backend's ingestion path is the next step once real hardware is available.
