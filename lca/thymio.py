"""Thymio II (wired) electronics from Mobsya's production BOM
(github.com/Mobsya/electronics-thymio2, 'Bill of Materials-thymio2-main(Production Thymio2).xlsx').
Boards: main 2-layer ~82 cm2 (8420 mm2 outline - 177 mm2 hole), capacitive-button board 2-layer ~15.5 cm2, no parts.
Battery (LiPo 1500 mAh) and motors excluded, as battery cells are excluded on Sthymuli.
Rows: (qty, name, cls, kind, mass_g each, body_area_mm2 each, chip_key)
"""
BOARDS = [dict(name='Thymio II main', area_mm2=8243, layers=2, qty=1),
          dict(name='Thymio II touch', area_mm2=1555, layers=2, qty=1)]

PARTS = [
    (2, 'motor connector', 'electromech', 'connector', 0.3, 30, None),
    (1, 'battery connector', 'electromech', 'connector', 0.3, 30, None),
    (78, 'MLCC 0603', 'passive', 'capacitor', 0.003, 4.3, None),
    (162, 'resistor 0603', 'passive', 'resistor', 0.003, 4.3, None),
    (1, 'NTC 0402', 'passive', 'resistor', 0.001, 1.7, None),
    (5, 'ferrite bead 0805', 'passive', 'coil', 0.010, 6.0, None),
    (15, 'LED 0603 (red/yellow/green)', 'led', 'semi', 0.003, 4.3, 'led_small'),
    (15, 'LED 27-21 right-angle (red/blue)', 'led', 'semi', 0.010, 6.0, 'led_small'),
    (2, 'LED 3 mm THT', 'led', 'semi', 0.20, 20, 'led_small'),
    (4, 'RGB LED QBLP679E', 'led', 'semi', 0.03, 12, 'rgb_led'),
    (2, 'BAT54S', 'discrete', 'semi', 0.010, 9.5, 'diode_small'),
    (36, 'BC817-40', 'discrete', 'semi', 0.010, 9.5, 'bjt_small'),
    (8, 'DMP21D0UT / DMG1012T', 'discrete', 'semi', 0.003, 4.0, 'mosfet_sot23'),
    (1, 'speaker', 'electromech', 'speaker', 2.0, 0, None),
    (1, 'electret mic TD4015BPN', 'electromech', 'mic', 0.3, 20, None),
    (1, 'microSD socket', 'electromech', 'connector', 1.0, 200, None),
    (1, 'tact switch', 'electromech', 'switch', 0.3, 30, None),
    (1, 'header 1x6', 'electromech', 'connector', 0.5, 40, None),
    (1, 'micro-USB B', 'electromech', 'connector', 0.5, 50, None),
    (1, 'crystal 8 MHz HC49-SMD', 'electromech', 'crystal', 0.4, 60, None),
    (9, 'ITR9909', 'led', 'semi', 0.25, 39, 'itr9909'),
    (1, 'IRM-3638T', 'led', 'semi', 0.30, 50, 'irm'),
    (1, 'PIC24FJ128GB106', 'ic', 'semi', 0.35, 196, 'pic24fj128'),
    (1, 'MMA7660FC', 'ic', 'semi', 0.02, 12, 'mma7660'),
    (2, 'MCP6L04 quad op-amp', 'ic', 'semi', 0.06, 35, 'mcp6l04'),
    (5, 'SN74HC595', 'ic', 'semi', 0.06, 37, 'hc595'),
    (5, 'AP7331 LDO', 'ic', 'semi', 0.012, 12.4, 'ap7331'),
    (1, 'MCP73871 charger', 'ic', 'semi', 0.04, 25, 'mcp73871'),
    (1, 'FAN3988', 'ic', 'semi', 0.002, 3, 'fan3988'),
    (1, 'LM4819 audio amp', 'ic', 'semi', 0.075, 30, 'lm4819'),
]

# Minimal add-on to close the connectivity gap when reusing a Thymio II:
# small 2-layer carrier with an ESP32-S3-WROOM-1, LDO, a few passives, a header.
ADDON_BOARDS = [dict(name='ESP32-S3 add-on', area_mm2=25 * 45, layers=2, qty=1)]
ADDON_PARTS = [
    (1, 'ESP32-S3-WROOM-1-N16', 'module', 'module', 3.0, 460, 'esp32s3_wroom'),
    (1, 'AP2112K LDO', 'ic', 'semi', 0.012, 12.4, 'ap2112'),
    (8, 'MLCC 0603', 'passive', 'capacitor', 0.003, 4.3, None),
    (4, 'resistor 0603', 'passive', 'resistor', 0.003, 4.3, None),
    (1, 'header 1x6', 'electromech', 'connector', 0.5, 40, None),
]
