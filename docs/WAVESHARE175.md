# Waveshare ESP32-S3-Touch-AMOLED-1.75, 466 x 466

A round 1.75-inch 466 x 466 AMOLED with a CO5300 controller over QSPI
(ESPHome's `mipi_spi` model `WAVESHARE-ESP32-S3-TOUCH-AMOLED-1.75`),
**CST9217 capacitive touch** over I2C, a QMI8658 motion sensor and a
connector for a 3.7 V lithium cell, on an ESP32-S3R8 with 16 MB flash and
8 MB PSRAM.

The package is `packages/waveshare175.yaml`, the checkout entry
`checkout/waveshare175.yaml`. Both combine `packages/core.yaml` with
`packages/boards/waveshare-esp32s3-175.yaml`. A Device Builder that
does not clone the repository builds from
`packages/waveshare175-fork.yaml`, which takes fonts and
`smart_display` from this fork.

The circular frame is adapted from kegelmeier's experimental round layout
for the LILYGO H0175Y003AM, which uses the same CO5300 466 x 466 panel
(upstream pull request 435).

## Hardware

| Part | Connection | Source |
| --- | --- | --- |
| MCU | ESP32-S3R8, 8 MB PSRAM, 16 MB flash | [Waveshare wiki](https://www.waveshare.com/wiki/ESP32-S3-Touch-AMOLED-1.75), [hardware reference](https://github.com/waveshareteam/ESP32-S3-Touch-AMOLED-1.75/blob/main/docs/HARDWARE_REFERENCE.md) |
| Display | CO5300, QSPI CLK GPIO38, D0-D3 GPIO4-7, CS GPIO12, RST GPIO39, TE GPIO13 | [schematic](https://github.com/waveshareteam/ESP32-S3-Touch-AMOLED-1.75/blob/main/hardware/schematic/ESP32-S3-Touch-AMOLED-1.75-schematic.pdf), [pin_config.h](https://github.com/waveshareteam/ESP32-S3-Touch-AMOLED-1.75/blob/main/examples/arduino/libraries/board_config/pin_config.h), [BSP](https://github.com/waveshareteam/Waveshare-ESP32-components/blob/master/bsp/esp32_s3_touch_amoled_1_75/include/bsp/esp32_s3_touch_amoled_1_75.h) |
| Display RAM | 466 x 466, column offset 6 | ESPHome model in 2026.11.1, Waveshare BSP `esp_lcd_panel_set_gap(..., 0x06, 0)` |
| Touch | CST9217 at 0x5A, SDA GPIO15, SCL GPIO14, INT GPIO11, RST GPIO40 | schematic, hardware reference, BSP |
| Touch axes | mirrored in X and Y | Waveshare BSP `bsp_display_start` |
| I2C | SDA GPIO15, SCL GPIO14 | hardware reference, BSP |
| Power | AXP2101 at 0x34; LCD connector supply is VCC3V3 | schematic |
| Brightness | CO5300 command, no PWM backlight | hardware reference, BSP |
| IMU | QMI8658 at 0x6B | hardware reference |
| IO expander | TCA9554 at 0x20; PWR sense on EXIO4 | hardware reference |
| Buttons | BOOT GPIO0; PWR through the AXP2101 | hardware reference |
| USB | native USB on GPIO19/GPIO20 | hardware reference |

The official Arduino HelloWorld lights the panel without programming the
AXP2101, and the schematic ties the LCD connector to VCC3V3. The board file
therefore does not switch a separate display enable pin. The board file
reads the AXP2101 battery registers with local template sensors.

The wiki page's "FT3168" line is a copy error: the same page, the
schematic, the hardware reference and the BSP all name the CST9217.

## Layout

- Square canvas 466 x 466, two columns of two cells, compact look.
- `DISPLAY_SHAPE: "round"` keeps the tiles, the top bar and the page bar
  inside the circle.
- The 1.75 inches are the diameter, so `DISPLAY_DPI` is 266.286.
- Brightness goes to the panel as a command. Standby after 60 s is dark.
- BOOT toggles standby and is the Home Assistant binary sensor **Button**
  (`board_button`, GPIO0, active low, 20 ms debounce). Wake when moved is on at first.
- PWR is the Home Assistant binary sensor **Power Button** (`board_power_button`):
  TCA9554 at 0x20 on `touch_bus`, INPUT register 0x00, bit 4 (EXIO4/SYS_OUT),
  high while pressed. It is sampled every 20 ms with 20 ms debounce; a failed
  read invalidates its state and logs one warning per failure episode.
  This reader writes no expander configuration or output registers, including
  those shared with codec control. No second `pca9554` owner is installed.
  PWR adds no local standby action; the AXP2101 still controls hardware power.
- The board declares the speaker, microphones and battery telemetry;
  their operation still needs a hardware test.
- Not included: TF card, RTC, the GPS of the -G variant.

Button validation (2026-12-29): the firmware with the button change compiled
with ESPHome 2026.12.2, but the PWR button has not yet been tested on hardware.

## Tried

Configuration and compilation only, with ESPHome 2026.11.1 and with
ESPHome 2026.12.2. Display, touch, rotation, brightness, standby and
Home Assistant still need a person with the board.

ESPHome 2026.12 builds this screen with ESP-IDF 6.1. The panel's clock
and data lines are GPIO38 and GPIO4 to GPIO7, which are not the
ESP32-S3 SPI2 pins GPIO9 to GPIO14, so the quad-SPI fault reported for
boards wired to those pins is not expected here. A cold start still has
to show the page. Going back from a 2026.12 build to 2026.11 resets the
small settings the screen keeps.

## The upstream Home Assistant app

The released Tessera app builds from `MaxGramser/homeassistant_espscreen`.
That release does not list this board, and its firmware has no round layout.
Build and flash from this branch with `checkout/waveshare175.yaml`, or
paste the Device Builder YAML below into a Device Builder that is not
the one the upstream app writes. Do not press Update in the upstream app
for this screen: a rebuild would fetch upstream components, which do not
have this board's round layout. After the screen is on Wi-Fi, add it to
Home Assistant's ESPHome integration by hand. The app can then send tiles
if it accepts the screen, but New screen will not offer the board and the
editor will draw a square 2 by 2 page.

## Device Builder, without a clone

Create a new device in ESPHome Device Builder and replace its YAML with
the file below. Keep the API encryption key and the OTA password Device
Builder generated for that device. Wi-Fi comes from `secrets.yaml`
(`wifi_ssid`, `wifi_password`). Change the fallback hotspot password.
`refresh: 0s` fetches this branch again on every build.

```yaml
substitutions:
  DEVICE_NAME: waveshare175
  DEVICE_FRIENDLY_NAME: Waveshare 1.75

packages:
  display:
    url: https://github.com/wallforfry/homeassistant_espscreen
    ref: cursor/waveshare-amoled-175-43ff
    files: [packages/waveshare175-fork.yaml]
    refresh: 0s

api:
  encryption:
    key: "PASTE_THE_API_KEY_DEVICE_BUILDER_GENERATED"

ota:
  - platform: esphome
    password: "PASTE_THE_OTA_PASSWORD_DEVICE_BUILDER_GENERATED"

wifi:
  ssid: !secret wifi_ssid
  password: !secret wifi_password
  power_save_mode: none
  ap:
    ssid: "Tessera ${DEVICE_FRIENDLY_NAME}"
    password: "PASTE_A_HOTSPOT_PASSWORD"

captive_portal:
```

If the upstream Tessera app and this Device Builder share one ESPHome
folder, the app can rewrite the device YAML or offer an update that
points the screen back at the upstream repository. Keep this device in
a Device Builder the app does not manage.
