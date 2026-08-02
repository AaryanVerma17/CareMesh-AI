/* CareMesh AI - MAX30102 (heart rate / SpO2) sensor interface. */
#pragma once

struct Max30102Reading {
  float heartRate;
  float spo2;
  bool sensorOk;
};

namespace Max30102Sensor {
  void begin();
  Max30102Reading read();
}
