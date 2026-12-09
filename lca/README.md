# Screening LCA of the Sthymuli electronics

*8 December 2026. Climate change (GWP100, kg CO₂e), cradle-to-gate.*

This compares three ways of estimating the carbon footprint of the robot's printed circuit board assemblies, on four options:

- **Sthymuli V2 (current):** this motherboard plus 4 cardinal boards.
- **Sthymuli V1 (April 2026, fabricated):** motherboard commit `61a530d` plus 3 cardinal boards (cardinal repo commit `08008a7`).
- **Thymio II:** main board plus touch board, rebuilt from Mobsya's open production BOM, built new.
- **Thymio II + ESP32-S3 add-on:** the same, plus a small 2-layer add-on board (ESP32-S3-WROOM-1, regulator, header) that gives it WiFi/BLE, all built new.

Reusing existing Thymio IIs is not an option for this project, so every option is counted as new manufacture.

## Results in brief

| kg CO₂e per robot (central, 5–95 %) | M1 naive (mass) | M2 area-based | M3 detailed (die area) |
|---|---|---|---|
| Sthymuli V1 (main + 3 cardinal) | 18.7 (8.3–72) | 10.5 (7.5–16) | **7.9** (6.3–13) |
| Sthymuli V2 (main + 4 cardinal) | 18.2 (8.1–70) | 11.6 (8.1–19) | **9.8** (7.7–16) |
| Thymio II, built new | 6.3 (2.8–24) | 7.1 (4.8–14) | **4.9** (3.4–12) |
| Thymio II + ESP32-S3 add-on, built new | 7.3 (3.3–28) | 8.3 (5.5–16) | **5.6** (4.0–13) |

1. **The naive mass method does not work for this comparison.** Its range spans a factor of 9, because the populated-board factor per kg varies from 44 to 1,012 kg CO₂e/kg between databases. It also ranks the designs wrongly: it says V1 ≥ V2 in every Monte Carlo draw, while the detailed method says V2 > V1 in every draw (+2.0 kg, 90 % interval 1.2–3.6). V1 and V2 weigh the same (~120 g, of which ~32 g is four 18650 holders that it prices like electronics), but V2 carries 50 % more silicon.
2. **The area-based method lands within 20–50 % of the detailed one in total, for the wrong reasons.** Per part it is off by a factor of 0.3 to 2.7. It overweights big packages (ESP32 module, TSSOP/SOIC, IR receiver) and underweights dense sensors (VL53L5CX, LSM6DS3, APDS-9960). The errors happen to cancel on this BOM, and would not on another.
3. **Where V2's footprint is (M3):** LEDs and opto 2.9 kg (the 50 WS2812B, 29 %), bare boards 2.7 kg, ICs 2.0 kg. The ESP32-S3 module is only 0.5 kg. The **4 cardinal boards carry 73 %** (1.8 kg each); the motherboard is 2.65 kg.
4. **One WS2812B is about 55 g CO₂e** (figure 6): 17 g driver die, 18 g for its three LED dies, 20 g package. That is less than an MCP23017 (80 g) and a third of an ESP32-S3 chip (167 g). The 50 of them still add up because of their number, and because each one carries a full package term.
5. **V1 → V2:** the motherboard shrank from 65.7 to 23.4 cm² (4.0 → 2.65 kg). The 4th cardinal board, the LEDs going from 25 to 50, and the ToF and gesture sensors added more than that.
6. **Thymio II options:** V2 is about 1.9× a new Thymio II (1.3–2.5×) and about 1.7× a new Thymio II with the ESP32-S3 add-on (1.2–2.1×). The add-on costs 0.7 kg. **These are not the same function.** Even with the add-on, a Thymio II has no addressable RGB, no gyro/ToF, a 5.5 Wh battery and no expansion port. It does have motors, an SD card and a thermistor.

## Figures

![Methods compared](figures/1_methods.png)
*M1 (blue) has the widest whiskers and does not separate V1 from V2. M2 and M3 agree on totals but not on the parts behind them.*

![Activity data](figures/2_drivers.png)
*Each method sees a different input. Only die area tells V1 from V2.*

![Breakdown](figures/3_breakdown_M3.png)
*M3 breakdown. In V2 the LED segment (dark green) and the bare boards are the two largest.*

![M2 vs M3 per part](figures/4_M2_vs_M3_parts.png)
*Per part family. Points left of 1× mean the footprint-area proxy underestimates the part.*

![Scenarios](figures/5_scenarios.png)
*The four options side by side, each broken down by part family. V2 is about twice a new Thymio II, and 1.7× a new Thymio II with the ESP32-S3 add-on.*

![Per part](figures/6_per_part.png)
*What one part costs in M3. The top bar is the previous version of this report, which charged each LED die half of a generic EF 3.1 LED (41.4 g). LED dies are now costed by area like every other die.*

## Method

**Scope:** manufacture of the bare boards, components and assembly for one robot.

**Excluded:**
- battery cells, motors, enclosure;
- transport, use, end of life;
- panel waste and test.

The battery exclusion matters for the comparison with Thymio II. Four LiFePO₄ 18650 cells (~19 Wh) are roughly 1–3 kg CO₂e at a typical 60–150 kg CO₂e/kWh, against ~0.3–0.8 kg for Thymio's 5.5 Wh LiPo. This is a rough literature range, not modelled here.

**Activity data from the design files.** [parse_kicad.py](parse_kicad.py) reads each `.kicad_pcb` for:
- the Edge.Cuts outline, so holes and breakaway tabs count properly;
- the copper layer count;
- every footprint's courtyard area, pad count and DNP/BOM flags.

[classify.py](classify.py) then maps every fitted part to a factor family and an estimated mass. The four boards:

| Board | Outline | Layers | Fitted parts | Quantity per robot |
|---|---|---|---|---|
| Motherboard V2 (working tree) | 23.4 cm² | 4 | 176 | 1 |
| Cardinal V2 (incl. breakaway sensor board) | 42.5 cm² | 2 | 47 | 4 |
| Motherboard V1 (`61a530d`) | 65.7 cm² | 4 | 191 | 1 |
| Cardinal V1 (`08008a7`) | 42.4 cm² | 2 | 29 | 3 (J8/J11/J12) |
| Thymio II main / touch | 82.4 / 15.6 cm² | 2 / 2 | 365 / 0 | 1 / 1 |

**The three methods:**
- **M1 naive:** (board mass + component mass) × a per-kg factor for a populated board.
- **M2 area-based:**
  - bare board by area and layer count;
  - assembly and surface finish per m²;
  - passives and electromechanical parts by EF 3.1 per-item datasets, scaled by mass;
  - every semiconductor as die = 10 % of its footprint area × one generic mature-node intensity, plus one package.
- **M3 detailed:** same board and passive terms as M2. Each chip uses its own estimated die area × the intensity for its node:
  - ≥90 nm analog/BCD, 40 nm logic/flash, or discrete;
  - LED and VCSEL dies by area too (0.06 mm² each), at an LED-specific intensity;
  - plus a per-package term.
  - The ESP32-S3-WROOM-1 is built up from the ESP32-S3 die (~7 mm²), a 128 Mbit flash die (~9 mm²), the module PCB, passives and shield.

**Uncertainty:** each factor is a log-triangular distribution (low, mode, high). 5,000 Monte Carlo draws share one draw per factor across all designs, so differences between designs are correlated as they should be.

## Main factors (mode, with range)

| Factor | Value | Source |
|---|---|---|
| Bare board, 2-layer / 4-layer | 133 / 193 kg/m² (low 74 / 89; high ×1.5) | EF 3.1 datasets in the EU EcoReport tool v1.5 (2-layer 133.2, 8-layer 311.2, linear in layers). Low: PCBnCO (INSA Rennes) global mix, 7.81·n + 57.97 |
| Assembly + finish | 12.6 kg/m² (6.1–18.3) | EF 3.1: THT/SMD line 6.05, plus HASL 6.54 or ENIG 12.2 |
| Populated board, per kg (M1) | 150 kg/kg (44–1,012) | Idemat 2027 laptop board with ICs 43.6; ecoinvent populated-board datasets 55–376 (v3.11, via MDPI Aerospace 13(1):10); EF 3.1 "Controller board" 3,116 kg/m² ÷ 3.08 kg/m² |
| Die intensity, ≥90 nm | 2.0 kg/cm² (0.91–3.27) | UCLouvain IC workbook (Pirson et al. 2023), de-duplicated median |
| Die intensity, 40–65 nm | 2.1 kg/cm² (1.10–3.03) | same; Idemat N40 gives 1.18 |
| Discrete multiplier | 0.5 (0.3–1.0) × mature | assumption: fewer mask layers |
| Package term | 0.02 kg/package (0.005–0.15) | high end from ACT / ECO-CHIP (0.15); central is a judgement |
| LED die intensity | 10 kg/cm² (1.2–60) | DOE 2012 LED LCA, fig. 4.3, per 1 mm² die: Carnegie Mellon 2009 metered die fabrication 0.2–0.8 MJ primary energy; OSRAM 2009 full package 19.5 MJ, die fabrication at most half. Converted at 0.06 kg CO₂e/MJ primary (assumption). The mode leans low because the 2009 data predate 4–6" wafers and current yields |
| LED die area | 0.06 mm² per die (0.03–0.10) | estimate for small indicator and RGB dies (~7–13 mil square) |
| Die areas | per chip, in [model.py](model.py) | OSSDA measured analogues, OSSDA package regression, Zeptobars (ESP32), ISSW 2024 (VL53L5CX), cpldcpu (WS2812), datasheets. Mostly ±2× |

## Limitations

**Most influential inputs.** These are the main uncertainty drivers for V2 (rank correlation with the M3 total):
- **Package term: 0.80.** A per-package back-end factor is barely published, and it is one flat value for every package. About 95 semiconductor packages per robot make it by far the top driver.
- **LED die intensity: 0.36.** The two LED studies in the DOE review differ by a factor of about 20.
- **Mature-node intensity: 0.25.**
- **2-layer bare board: 0.20.**

A per-package dataset from EIME or Sphera, or a supplier LCA for the WS2812B, would narrow the result most.

**Change from the first version.** The first version charged each LED die half of the EF 3.1 "LED, low power" item (41.4 g, a whole 59 mg LED). That made one WS2812B 99 g, as much as a small MCU, and put LEDs at 42 % of V2. Per mm² it implied about 35 kg CO₂e/cm² of LED die, in the upper half of the DOE range. LED dies are now costed by area. V2 went from 12.2 to 9.8 kg and V1 from 9.1 to 7.9 kg.

**Not a SimaPro / BAFU run.** I could not access the BAFU:2026 EcoSpold data and ecoinvent's populated-board datasets from here. The factors are EF 3.1 (Sphera data via the EU EcoReport tool), PCBnCO, the UCLouvain workbook, Idemat and ACT, so databases are mixed. To redo this in SimaPro, map each line of [model.py](model.py) to its BAFU:2026 dataset. You also get the other EF 3.1 indicators, which this screening does not cover.

**Specific data caveats:**
- ecoinvent's surface-mount bare-board datasets were underestimated in v3.8–3.11 (corrected in v3.12). PCBnCO is calibrated on v3.10, so its low bound is probably too low.
- Die areas for the specific parts are estimates: only the AP22913 (WLCSP) and the WS2812 driver are measured, plus close analogues for the 74HC4051.
- Thymio II board areas come from Mobsya's 2019 Gerbers. The robot's speaker is counted as on-board for parity with Sthymuli.


## Reproduce

```sh
# Boards from history (V2 = working trees)
git show 61a530d:Sthymuli-motherboard.kicad_pcb > mb_v1.kicad_pcb
git -C ../Sthymuli-cardinalboard show 08008a7:Sthymuli-cardinalboard.kicad_pro.kicad_pcb > cb_v1.kicad_pcb
cp ../Sthymuli-motherboard.kicad_pcb mb_v2.kicad_pcb
cp ../../Sthymuli-cardinalboard/Sthymuli-cardinalboard.kicad_pcb cb_v2.kicad_pcb
python parse_kicad.py mb_v1.kicad_pcb mb_v2.kicad_pcb cb_v1.kicad_pcb cb_v2.kicad_pcb   # -> data/*.json
python model.py    # -> results.json (totals, breakdowns, sensitivity, correlated differences)
python plots.py    # -> figures/*.png
```

Requires numpy, shapely and matplotlib.

## Sources

- PCBnCO: Le Gargasson et al., IEEE SusTech 2025, <https://hal.science/hal-05054490>
- EU EcoReport tool v1.5 (EF 3.1 datasets): <https://susproc.jrc.ec.europa.eu/product-bureau/sites/default/files/2024-05/MEErp%20review_Ecoreport%20tool%20protected_v1.5.xlsx>
- UCLouvain IC footprint workbook: <https://github.com/ThibaultPirson/environmental-footprint-IC> (DOI 10.21227/bjaa-yy58)
- OSSDA die-area dataset: <https://zenodo.org/records/18739861>; estimator <https://anncollin.github.io/DieAreaPrediction/>
- Pirson & Bol 2021, IoT embodied carbon: <https://arxiv.org/abs/2105.02082>
- imec.netzero (Boakes et al., IEDM 2023): <https://iedm23.mapyourshow.com/mys_shared/iedm23/handouts/28-1_Wed_13242.pdf>
- ACT model (package term): <https://github.com/alugupta/ACT>
- Idemat 2027: <https://www.ecocostsvalue.com/EVR/img/Idemat_2027RevA0.xlsx>
- ecoinvent v3.11 change report (PWB correction): <https://support.ecoinvent.org/ecoinvent-version-3.11>
- ecoinvent populated-board range: MDPI Aerospace 13(1):10, <https://www.mdpi.com/2226-4310/13/1/10>
- DOE 2012, Life-Cycle Assessment of Energy and Environmental Impacts of LED Lighting Products, Part 2 (LED die and package manufacturing energy): <https://www1.eere.energy.gov/buildings/publications/pdfs/ssl/2012_LED_Lifecycle_Report.pdf>
- ESP32 die: <https://zeptobars.com/en/read/Espressif-ESP32-Wi-Fi-Bluetooth-2.4Ghz-ISM>; VL53L5CX teardown: <https://imagesensors.org/Past%20Workshops/2024%20ISSW/Papers/R06.1.pdf>; WS2812 driver: <https://cpldcpu.github.io/2016/03/09/the-sk6812-another-intelligent-rgb-led>
- Thymio II hardware: <https://github.com/Mobsya/electronics-thymio2>; robot facts: <https://www.thymio.org/thymio-lab/downloadable-file/documentations/Thymio-Educational-Impact-en.pdf>
