/* CareMesh AI - MPU6050 (accelerometer/gyro, fall detection) interface. */
#pragma once

struct Mpu6050Reading {
  float magnitudeG;
  bool possibleFall;
  float fallConfidence;
};

namespace Mpu6050Sensor {
  void begin();
  Mpu6050Reading read();
}
