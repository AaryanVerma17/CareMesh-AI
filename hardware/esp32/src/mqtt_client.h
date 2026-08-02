/*
 * CareMesh AI - MQTT client wrapper.
 * Wraps PubSubClient + WiFi connection management and publishes
 * structured JSON payloads matching the backend's StructuredEvent /
 * VitalsReading schemas (see backend/app/schemas/events.py) so the
 * Guardian Station / backend can ingest them without translation.
 */
#pragma once

#include <Arduino.h>
#include "sensors/max30102_sensor.h"
#include "sensors/mpu6050_sensor.h"

namespace MqttClient {
  void begin(const char* ssid, const char* password, const char* host, int port, const char* clientId);
  void loop();
  void publishVitals(const Max30102Reading& hr, const Mpu6050Reading& motion, float skinTempC);
  void publishEvent(const char* eventType, float confidence);
}
