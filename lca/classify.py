"""Classify parsed KiCad footprints into LCA component kinds with mass estimates.

classify(fp) -> (cls, kind, mass_g, chip_key)
  cls  : breakdown category used in plots
  kind : factor family used by the models
Masses are typical vendor/package values (estimates, roughly +-50 %).
"""
import re

# (regex on 'lib|value', cls, kind, mass_g, chip_key)
RULES = [
    (r'LOGO|OSHW-Logo|SolderJumper|TestPoint|MouseBite', None, None, 0, None),
    (r'ESP32-S3-WROOM-1', 'module', 'module', 3.0, 'esp32s3_wroom'),
    (r'WS2812B', 'led', 'semi', 0.09, 'ws2812b'),
    (r'IC_BQ76905', 'ic', 'semi', 0.03, 'bq76905'),
    (r'BQ25713', 'ic', 'semi', 0.04, 'bq25713'),
    (r'ES8374', 'ic', 'semi', 0.04, 'es8374'),
    (r'ES7210', 'ic', 'semi', 0.04, 'es7210'),
    (r'LSM6DS3', 'ic', 'semi', 0.015, 'lsm6ds3'),
    (r'MCP23017', 'ic', 'semi', 0.70, 'mcp23017'),
    (r'74HC4051', 'ic', 'semi', 0.14, 'hc4051'),
    (r'AP2112', 'ic', 'semi', 0.012, 'ap2112'),
    (r'MCP6L01', 'ic', 'semi', 0.012, 'mcp6l01'),
    (r'AP62300', 'ic', 'semi', 0.012, 'ap62300'),
    (r'AP22913', 'ic', 'semi', 0.001, 'ap22913'),
    (r'NS4168', 'ic', 'semi', 0.08, 'ns4168'),
    (r'CH224K', 'ic', 'semi', 0.08, 'ch224k'),
    (r'TCA9548', 'ic', 'semi', 0.09, 'tca9548'),
    (r'TPS61088', 'ic', 'semi', 0.035, 'tps61088'),
    (r'TPS63802', 'ic', 'semi', 0.015, 'tps63802'),
    (r'SY6280', 'ic', 'semi', 0.012, 'sy6280'),
    (r'SRV05', 'discrete', 'semi', 0.012, 'srv05'),
    (r'LM74700', 'ic', 'semi', 0.012, 'lm74700'),
    (r'HY2112', 'ic', 'semi', 0.012, 'hy2112'),
    (r'CN3801', 'ic', 'semi', 0.08, 'cn3801'),
    (r'APDS-9960', 'ic', 'semi', 0.03, 'apds9960'),
    (r'VL53L5', 'ic', 'semi', 0.07, 'vl53l5cx'),
    # discretes
    (r'VSON-8_3.3x3.3', 'discrete', 'semi', 0.03, 'mosfet_son33'),
    (r'TDSON-8', 'discrete', 'semi', 0.10, 'mosfet_dfn56'),
    (r'AO4435', 'discrete', 'semi', 0.075, 'mosfet_p_so8'),
    (r'SOT-23|TSOT-23', 'discrete', 'semi', 0.010, 'mosfet_sot23'),
    (r'D_SMA|SMA_L', 'discrete', 'semi', 0.07, 'diode_power'),
    (r'SOD-123', 'discrete', 'semi', 0.010, 'diode_power'),
    (r'SOD-523|SOD-323', 'discrete', 'semi', 0.003, 'diode_small'),
    # opto
    (r'IRM-H6', 'led', 'semi', 0.20, 'irm'),
    (r'ITR_9909', 'led', 'semi', 0.25, 'itr9909'),
    (r'LED_0603', 'led', 'semi', 0.003, 'led_small'),
    # electromechanical
    (r'Battery_Holder|BAT-TH_BH-18650', 'electromech', 'holder', 8.0, None),
    (r'Speaker', 'electromech', 'speaker', 2.0, None),
    (r'MIC-4013|SAMZO MIC', 'electromech', 'mic', 0.10, None),
    (r'XKB5858', 'electromech', 'switch', 0.25, None),
    # connectors
    (r'TYPE-C|USB_C', 'electromech', 'connector', 1.2, None),
    (r'RJ45', 'electromech', 'connector', 4.0, None),
    (r'FPC-SMD', 'electromech', 'connector', 0.4, None),
    (r'PinSocket_2x08', 'electromech', 'connector', 2.0, None),
    (r'PinSocket_1x09', 'electromech', 'connector', 1.2, None),
    (r'PinSocket_1x03', 'electromech', 'connector', 0.4, None),
    (r'PinHeader_1x05|HDR-SMD_5P', 'electromech', 'connector', 0.5, None),
    (r'ConnectorSpring', 'electromech', 'connector', 1.0, None),
    # inductors
    (r'IND-SMD_L11.5', 'passive', 'coil', 2.5, None),
    (r'FXL0630|IND-SMD_L7', 'passive', 'coil', 0.6, None),
    (r'FHD4020|PSPMAA0412|VFS5045', 'passive', 'coil', 0.15, None),
    (r'L_0805', 'passive', 'coil', 0.010, None),
    # chip passives: kind decided from reference prefix below
    (r'F1812', 'passive', 'resistor', 0.060, None),
    (r'_1206|RES-SMD_L3.2', 'passive', 'chip', 0.020, None),
    (r'_0805', 'passive', 'chip', 0.010, None),
    (r'_0603', 'passive', 'chip', 0.003, None),
    (r'_0402', 'passive', 'chip', 0.001, None),
]


def classify(fp):
    key = fp['lib'].split(':')[-1] + '|' + fp['value']
    for rx, cls, kind, m, chip in RULES:
        if re.search(rx, key):
            if kind == 'chip':
                kind = 'capacitor' if fp['ref'].startswith('C') else 'resistor'
            return cls, kind, m, chip
    raise ValueError('unclassified: ' + key)


def populated(fp):
    """Fitted parts. ITR9909 in V1 is 'board_only' but is in the fab BOM, so keep it."""
    if fp['dnp']:
        return False
    if fp['excl_bom'] and 'ITR' not in fp['lib']:
        return False
    return True
