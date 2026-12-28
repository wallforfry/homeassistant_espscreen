#pragma once
// The answer to a message of the app (packages/core.yaml, action screen_message): its JSON, written where PSRAM is.
//
// ESPHome's own api.respond writes it inside the chip, 1280 bytes and then 2560, for every message and every ping. A
// Waveshare 4 inch short of memory there restarted on the 1280 (TR-W153F2, 2026-12-26).
#include "esphome/components/api/api_server.h"
#include "esphome/components/json/json_util.h"
#include "roomy.h"

namespace app_answer {

// Sends it as api.respond does: a caller that asked for no data gets the plain yes. False where no memory has room for
// it, so the caller can say no instead.
inline bool send(uint32_t call_id, bool wanted, esphome::json::JsonBuilder &answer) {
  auto *api = esphome::api::global_api_server;
  if (!wanted) {
    api->send_action_response(call_id, true, esphome::StringRef());
    return true;
  }
  const size_t size = measureJson(answer.root());
  auto *text = static_cast<char *>(roomy::allocate(size + 1));
  if (!text) return false;
  serializeJson(answer.root(), text, size + 1);
  api->send_action_response(call_id, true, esphome::StringRef(), reinterpret_cast<const uint8_t *>(text), size);
  roomy::release(text);
  return true;
}

}  // namespace app_answer
