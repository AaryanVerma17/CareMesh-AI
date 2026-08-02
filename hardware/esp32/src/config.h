/*
 * CareMesh AI - Band configuration
 *
 * NEVER commit real WiFi/MQTT credentials here. In a real deployment these
 * should come from a provisioning step (e.g. WiFiManager captive portal or
 * NVS-stored secrets), not hard-coded constants. Placeholders below are for
 * local bench testing only.
 */
#pragma once

// --- WiFi ---
#define WIFI_SSID       "CHANGE_ME"
#define WIFI_PASSWORD   "CHANGE_ME"

// --- MQTT ---
#define MQTT_BROKER_HOST "192.168.1.100"
#define MQTT_BROKER_PORT 1883
#define MQTT_CLIENT_ID   "caremesh-band-01"
#define MQTT_TOPIC_VITALS "caremesh/band01/vitals"
#define MQTT_TOPIC_EVENTS "caremesh/band01/events"

// --- Pins ---
#define SOS_BUTTON_PIN   4
#define I2C_SDA_PIN      21
#define I2C_SCL_PIN      22

// --- Timing ---
#define SENSOR_PUBLISH_INTERVAL_MS 2000
