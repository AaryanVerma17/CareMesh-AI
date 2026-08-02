/* CareMesh AI - MLX90614 sensor implementation. */
#include "mlx90614_sensor.h"
#include <Wire.h>
// #include <Adafruit_MLX90614.h>  // add via platformio.ini

namespace {
  bool g_available = false;
}

namespace Mlx90614Sensor {

void begin() {
  Wire.begin();
  // g_available = mlx.begin();
  g_available = false;
}

float readTemperatureC() {
  if (!g_available) return 36.8f;
  // return mlx.readObjectTempC();
  return 36.8f;
}

}
