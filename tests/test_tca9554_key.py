"""Run the shared expander key's actual YAML lambda against a read-only I2C bus."""
import re
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PART = ROOT / 'packages/hardware/parts/tca9554-key.yaml'
BOARD = ROOT / 'packages/boards/waveshare-esp32s3-175.yaml'


class Tca9554Key(unittest.TestCase):
    def test_boot_stays_public_and_power_uses_the_verified_input(self):
        board = BOARD.read_text()
        self.assertIn('standby_key: !include ../features/standby-key.yaml', board)
        self.assertRegex(board, r'STANDBY_KEY_PIN: GPIO0\b')
        self.assertIn('tca9554-key.yaml', board)
        self.assertRegex(board, r'TCA9554_KEY_ADDRESS: ["\']?0x20\b')
        self.assertRegex(board, r'TCA9554_KEY_PIN: ["\']?4\b')
        standby = (ROOT / 'packages/features/standby-key.yaml').read_text()
        self.assertIn('id: board_button', standby)
        self.assertIn('name: "Button"', standby)
        self.assertNotRegex(standby, r'(?m)^\s+(?:internal|disabled_by_default): true')
        self.assertNotRegex(PART.read_text(), r'(?m)^\s+(?:internal|disabled_by_default): true')

    def test_reads_only_inputs_debounces_and_recovers_after_errors(self):
        source = PART.read_text()
        self.assertIn('interval: 20ms', source)
        body = textwrap.dedent(source.split('- lambda: |-\n', 1)[1])
        substitutions = dict(re.findall(r'^  (TCA9554_KEY_\w+):\s*["\']?([^\s"\']+)',
                                        BOARD.read_text(), re.M))
        for key, value in substitutions.items():
            body = body.replace('${' + key + '}', value)
        self.assertNotIn('${', body)
        harness = r'''
            #include <cassert>
            #include <cstddef>
            #include <cstdint>
            namespace esphome { namespace i2c { constexpr int ERROR_OK = 0; } }
            #define id(value) value
            #define ESP_LOGW(...) ((void) 0)
            struct Bus {
              uint8_t inputs = 0;
              int error = 0;
              unsigned reads = 0;
              int write_readv(uint8_t address, const uint8_t *reg, size_t count,
                              uint8_t *result, size_t length) {
                assert(address == 0x20 && count == 1 && *reg == 0x00 && length == 1);
                ++reads;
                *result = inputs;
                return error;
              }
            } touch_bus;
            struct Sensor {
              bool valid = false, state = false;
              unsigned publications = 0, invalidations = 0;
              void publish_state(bool value) { valid = true; state = value; ++publications; }
              void invalidate_state() { valid = false; ++invalidations; }
            } board_power_button;
            void poll() {
            LAMBDA_BODY
            }
            int main() {
              poll();
              assert(!board_power_button.valid && board_power_button.publications == 0);
              poll();
              assert(board_power_button.valid && !board_power_button.state);
              touch_bus.inputs = 0xFF;
              poll();
              assert(!board_power_button.state);
              touch_bus.inputs = 0;
              poll();
              assert(!board_power_button.state);
              touch_bus.inputs = 0x10;
              poll();
              assert(!board_power_button.state);
              poll();
              assert(board_power_button.state);
              touch_bus.inputs = 0xEF;
              poll();
              assert(board_power_button.state);
              poll();
              assert(!board_power_button.state);
              touch_bus.inputs = 0x10;
              poll();
              const auto before_error = board_power_button.publications;
              touch_bus.error = 1;
              poll();
              assert(!board_power_button.valid);
              assert(board_power_button.publications == before_error);
              poll();
              assert(!board_power_button.valid && board_power_button.invalidations == 2);
              touch_bus.error = 0;
              poll();
              assert(!board_power_button.valid);
              poll();
              assert(board_power_button.valid && board_power_button.state);
              touch_bus.error = 1;
              poll();
              touch_bus.error = 0;
              touch_bus.inputs = 0xEF;
              poll();
              assert(!board_power_button.valid);
              poll();
              assert(board_power_button.valid && !board_power_button.state);
              assert(touch_bus.reads == 16);
            }
        '''.replace('LAMBDA_BODY', body)
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            cpp = Path(folder) / 'key.cpp'
            executable = Path(folder) / 'key'
            cpp.write_text(textwrap.dedent(harness))
            subprocess.run(['c++', '-std=c++17', '-Wall', '-Wextra', '-Werror',
                            str(cpp), '-o', str(executable)], check=True)
            subprocess.run([str(executable)], check=True)


if __name__ == '__main__':
    unittest.main()
