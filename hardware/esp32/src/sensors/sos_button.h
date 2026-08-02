/* CareMesh AI - SOS panic button interface (debounced digital input). */
#pragma once

namespace SosButton {
  void begin(int pin);
  bool wasPressed();
}
