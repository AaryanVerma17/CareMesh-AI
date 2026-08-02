/*
 * CareMesh AI - MQTT client implementation.
 *
 * NOTE: This is a structural reference implementation. It compiles against
 * the standard WiFi.h + PubSubClient.h APIs (see platformio.ini for the
 * PubSubClient dependency) but has not been hardware-validated in this
 * environment. Reconnection/backoff logic should be hardened before
 * production use.
 */
#include "mqtt_client.h"
#include "config.h"

#include <WiFi.h>
#include <PubSubClient.h>

namespace {
  WiFiClient wifiClient;
  PubSubClient mqtt(wifiClient);
  const char* g_host;
  int g_port;
  const char* g_clientId;

  void ensureWifi(const char* ssid, const char* password) {
    if (WiFi.status() == WL_CONNECTED) return;
    WiFi.begin(ssid, password);
    unsigned long start = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - start < 15000) {
      delay(250);
    }
  }

  void ensureMqtt() {
    if (mqtt.connected()) return;
    mqtt.setServer(g_host, g_port);
    mqtt.connect(g_clientId);
  }
}

namespace MqttClient {

void begin(const char* ssid, const char* password, const char* host, int port, const char* clientId) {
  g_host = host;
  g_port = port;
  g_clientId = clientId;
  ensureWifi(ssid, password);
  mqtt.setServer(host, port);
  ensureMqtt();
}

void loop() {
  ensureMqtt();
  mqtt.loop();
}

void publishVitals(const Max30102Reading& hr, const Mpu6050Reading& motion, float skinTempC) {
  char payload[256];
  snprintf(payload, sizeof(payload),
    "{\"heart_rate\":%.1f,\"spo2\":%.1f,\"temperature\":%.2f,"
    "\"motion_g\":%.2f,\"quality\":\"%s\"}",
    hr.heartRate, hr.spo2, skinTempC, motion.magnitudeG,
    hr.sensorOk ? "OK" : "FAILED");
  mqtt.publish(MQTT_TOPIC_VITALS, payload);
}

void publishEvent(const char* eventType, float confidence) {
  char payload[192];
  snprintf(payload, sizeof(payload),
    "{\"source\":\"esp32_band\",\"event_type\":\"%s\",\"confidence\":%.2f}",
    eventType, confidence);
  mqtt.publish(MQTT_TOPIC_EVENTS, payload);
}

}
