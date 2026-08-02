/*
 * CareMesh AI - Smart Patient Band firmware (ESP32)
 * -------------------------------------------------
 * Reads MAX30102 (HR/SpO2), MPU6050 (motion/fall), MLX90614 (skin temp),
 * and the SOS button, then publishes structured JSON readings over MQTT
 * to the CareMesh Guardian Station / backend.
 *
 * This is a realistic firmware SKELETON for prototype hardware bring-up.
 * It is NOT required to run the CareMesh AI software demo: the backend's
 * simulation layer (see backend/app/vision, backend/app/vitals) stands in
 * for this device until real hardware is flashed and connected.
 *
 * Build with PlatformIO (see platformio.ini in this directory).
 */

#include <Arduino.h>
#include "config.h"
#include "mqtt_client.h"
#include "sensors/max30102_sensor.h"
#include "sensors/mpu6050_sensor.h"
#include "sensors/mlx90614_sensor.h"
#include "sensors/sos_button.h"

static unsigned long lastPublishMs = 0;

void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.println("[CareMesh Band] Booting...");

  Max30102Sensor::begin();
  Mpu6050Sensor::begin();
  Mlx90614Sensor::begin();
  SosButton::begin(SOS_BUTTON_PIN);

  MqttClient::begin(WIFI_SSID, WIFI_PASSWORD, MQTT_BROKER_HOST, MQTT_BROKER_PORT, MQTT_CLIENT_ID);

  Serial.println("[CareMesh Band] Ready.");
}

void loop() {
  MqttClient::loop();

  // SOS button is interrupt-driven / polled at high frequency for
  // immediate response - never gated behind the normal publish interval.
  if (SosButton::wasPressed()) {
    MqttClient::publishEvent("sos_pressed", 1.0);
  }

  unsigned long now = millis();
  if (now - lastPublishMs >= SENSOR_PUBLISH_INTERVAL_MS) {
    lastPublishMs = now;

    Max30102Reading hr = Max30102Sensor::read();
    Mpu6050Reading motion = Mpu6050Sensor::read();
    float skinTemp = Mlx90614Sensor::readTemperatureC();

    MqttClient::publishVitals(hr, motion, skinTemp);

    if (motion.possibleFall) {
      MqttClient::publishEvent("possible_fall", motion.fallConfidence);
    }
  }
}
