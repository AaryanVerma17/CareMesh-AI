/* CareMesh AI - MLX90614 (non-contact IR temperature) sensor interface. */
#pragma once

namespace Mlx90614Sensor {
  void begin();
  float readTemperatureC();
}
