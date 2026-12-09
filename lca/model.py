"""Screening LCA (climate change, kg CO2e, cradle-to-gate) of the Sthymuli PCB assemblies,
compared three ways:
  M1 naive      : populated-assembly mass x per-kg populated-board factor
  M2 area-based : bare board by area & layer count + assembly per m2 + per-item passives,
                  every semiconductor by its package/body area (die = f x body area, one generic intensity)
  M3 detailed   : same board/passives as M2, every semiconductor by its own die area x node intensity
                  + package term, ESP32-S3 module built up from dies, module PCB and parts
Uncertainty: log-triangular Monte Carlo, one draw per parameter shared by every system,
so differences between systems are correlated as they should be.
"""
import json, os, math
import numpy as np
from classify import classify, populated
import thymio as TH

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
RNG = np.random.default_rng(42)
N = 5000

# ---------------------------------------------------------------- parameters (low, mode, high)
P = {
    # bare boards, kg CO2e/m2: low PCBnCO global (7.81 n + 57.97); mode EF 3.1 (EcoReport v1.5,
    # 2-layer 133.2, 8-layer 311.2, linear in layers); high = EF 3.1 x 1.5 (judgement: coal-heavy grids)
    'pcb_2L': (73.6, 133.2, 200.0),
    'pcb_4L': (89.2, 192.6, 289.0),
    # assembly line THT/SMD (6.05) + surface finish HASL (6.54) / ENIG (12.21), kg CO2e/m2, EF 3.1
    'assembly_m2': (6.05, 12.6, 18.3),
    # lead-free solder, kg per pad (0.25..1 mg) x 24 kg CO2e/kg (Idemat 2027)
    'solder_pad': (0.25e-6 * 24, 0.5e-6 * 24, 1.0e-6 * 24),
    # naive: populated board per kg: Idemat laptop PCB incl. ICs 43.6; ecoinvent populated range
    # 55-376 (mid ~150); EF 3.1 'Controller board' 3115.7 kg/m2 / 3.08 kg/m2 = 1012
    'populated_kg': (43.6, 150.0, 1012.0),
    # die fabrication intensity, kg CO2e per cm2 (UCLouvain workbook, de-duplicated medians)
    'int_mature': (0.91, 2.0, 3.27),      # >= 90 nm CMOS / BCD / analog
    'int_40nm': (1.10, 2.10, 3.03),       # 40-65 nm logic, NOR flash, SPAD CMOS
    'discrete_mult': (0.3, 0.5, 1.0),     # power MOSFET / diodes: few masks vs CMOS (assumption)
    'package': (0.005, 0.02, 0.15),       # per semiconductor package; high = ACT/ECO-CHIP 0.15
    # LED / VCSEL die fabrication, kg CO2e per cm2 of die (substrate + MOCVD epitaxy + front end).
    # DOE 2012 LED LCA (Fig. 4.3), per 1 mm2 die: Carnegie Mellon 2009 metered die fab 0.2-0.8 MJ primary;
    # OSRAM 2009 full package 19.5 MJ, die fab <= half (~10 MJ). x 0.06 kg CO2e/MJ primary (assumption)
    # -> 1.2 .. 60 kg/cm2. Mode 10 (5x mature silicon): leans low because 2009 data predate 4-6" wafers.
    'int_led': (1.2, 10.0, 60.0),
    'led_die_mm2': (0.03, 0.06, 0.10),    # one small indicator/RGB LED die, ~7-13 mil square (estimate)
    'm2_die_frac': (0.05, 0.10, 0.20),    # M2: die area / footprint area
    # per-gram factors from EF 3.1 per-item datasets (EcoReport v1.5), kg CO2e per g of part
    'capacitor_g': (0.20, 0.823, 1.5),    # MLCC 6 mg = 0.00494 ; low DeltaLCA 0603
    'resistor_g': (0.015, 0.028, 0.06),   # flat chip resistor 9.2 mg = 0.00026
    'coil_g': (0.004, 0.0074, 0.05),      # SMD coil 1.16 g = 0.00854
    'connector_g': (0.003, 0.0056, 0.015),  # PWB connector 5 g = 0.0281
    'switch_g': (0.004, 0.0077, 0.02),    # switch < 1 A 79 mg = 0.00061
    'electromech_g': (0.003, 0.006, 0.02),  # holders, speaker, mic, crystal: plastics + metals
    # board areal mass, kg/m2 (1.6 mm FR-4 + copper), for M1 only
    'mass_2L': (2.9, 3.1, 3.3),
    'mass_4L': (3.1, 3.3, 3.5),
}

# die areas in mm2 (low, mode, high) and technology; leds = number of LED/VCSEL dies in the package
CHIPS = {
    'esp32s3':   dict(die=(6.0, 7.0, 8.4), tech='40nm'),
    'flash128':  dict(die=(8.0, 9.0, 13.0), tech='40nm'),
    'bq76905':   dict(die=(2.0, 2.6, 4.0), tech='mature'),
    'bq25713':   dict(die=(3.0, 4.0, 6.0), tech='mature'),
    'es8374':    dict(die=(2.0, 3.0, 4.0), tech='mature'),
    'es7210':    dict(die=(2.0, 3.0, 4.0), tech='mature'),
    'lsm6ds3':   dict(die=(4.0, 6.0, 9.0), tech='mature'),     # ASIC + MEMS + cap wafer
    'mcp23017':  dict(die=(2.0, 3.0, 5.0), tech='mature'),
    'hc4051':    dict(die=(0.8, 1.1, 1.2), tech='mature'),
    'ap2112':    dict(die=(0.2, 0.4, 0.8), tech='mature'),
    'mcp6l01':   dict(die=(0.25, 0.4, 0.7), tech='mature'),
    'ap62300':   dict(die=(0.7, 1.0, 1.5), tech='mature'),
    'ap22913':   dict(die=(0.70, 0.79, 0.80), tech='mature'),
    'ns4168':    dict(die=(1.0, 1.7, 2.5), tech='mature'),
    'ch224k':    dict(die=(0.6, 1.0, 1.7), tech='mature'),
    'tca9548':   dict(die=(1.0, 1.8, 3.0), tech='mature'),
    'tps61088':  dict(die=(3.0, 4.0, 6.0), tech='mature'),
    'tps63802':  dict(die=(1.3, 2.0, 3.0), tech='mature'),
    'sy6280':    dict(die=(0.5, 0.8, 1.2), tech='mature'),
    'srv05':     dict(die=(0.2, 0.4, 0.6), tech='discrete'),
    'lm74700':   dict(die=(0.5, 0.8, 1.2), tech='mature'),
    'hy2112':    dict(die=(0.12, 0.3, 0.5), tech='mature'),
    'cn3801':    dict(die=(0.6, 1.0, 1.7), tech='mature'),
    'apds9960':  dict(die=(1.5, 2.0, 3.0), tech='mature', leds=1),
    'vl53l5cx':  dict(die=(5.0, 6.4, 8.0), tech='40nm', leds=1),   # SPAD/ASIC + VCSEL
    'ws2812b':   dict(die=(0.7, 0.84, 1.0), tech='mature', leds=3),
    'mosfet_son33': dict(die=(2.0, 2.5, 3.0), tech='discrete'),
    'mosfet_dfn56': dict(die=(6.0, 9.0, 14.0), tech='discrete'),
    'mosfet_p_so8': dict(die=(2.5, 4.0, 6.0), tech='discrete'),
    'mosfet_sot23': dict(die=(0.1, 0.3, 0.8), tech='discrete'),
    'diode_power':  dict(die=(0.5, 1.0, 2.0), tech='discrete'),
    'diode_small':  dict(die=(0.05, 0.1, 0.2), tech='discrete'),
    'bjt_small':    dict(die=(0.05, 0.1, 0.2), tech='discrete'),
    'irm':       dict(die=(0.4, 0.6, 1.0), tech='mature', extra_discrete=(0.6, 1.0, 1.5)),
    'itr9909':   dict(die=(0.15, 0.25, 0.4), tech='discrete', leds=1),
    'led_small': dict(die=(0, 0, 0), tech='mature', leds=1),
    'rgb_led':   dict(die=(0, 0, 0), tech='mature', leds=3),
    # Thymio II
    'pic24fj128': dict(die=(8.0, 12.0, 15.0), tech='mature'),
    'mma7660':   dict(die=(3.0, 4.0, 6.0), tech='mature'),
    'mcp6l04':   dict(die=(0.8, 1.2, 2.0), tech='mature'),
    'hc595':     dict(die=(0.6, 1.0, 1.5), tech='mature'),
    'ap7331':    dict(die=(0.2, 0.4, 0.8), tech='mature'),
    'mcp73871':  dict(die=(2.0, 3.0, 4.5), tech='mature'),
    'fan3988':   dict(die=(0.8, 1.2, 1.45), tech='mature'),
    'lm4819':    dict(die=(0.8, 1.2, 2.0), tech='mature'),
}
MODULE_BODY_MM2 = 18.0 * 25.5           # ESP32-S3-WROOM-1 body (courtyard includes antenna keep-out)
MODULE_PCB_M2 = 18.0 * 25.5 * 1e-6      # module PCB, assumed 4-layer
MODULE_PASSIVES_G = 15 * 0.001          # ~15 x 0402 MLCC
MODULE_OTHER_G = 1.0 + 0.05             # shield can (steel) + 40 MHz crystal


def tri_log(lo, mode, hi, n):
    """Triangular distribution in log space (multiplicative uncertainty)."""
    if hi <= lo:
        return np.full(n, mode)
    a, c, b = (math.log(max(v, 1e-12)) for v in (lo, mode, hi))
    return np.exp(RNG.triangular(a, c, b, n))


def draw(n):
    s = {k: tri_log(*v, n) for k, v in P.items()}
    for k, c in CHIPS.items():
        s['die_' + k] = tri_log(*c['die'], n) if c['die'][2] > 0 else np.zeros(n)
        if 'extra_discrete' in c:
            s['dx_' + k] = tri_log(*c['extra_discrete'], n)
    return s


def central():
    s = {k: np.array([v[1]]) for k, v in P.items()}
    for k, c in CHIPS.items():
        s['die_' + k] = np.array([c['die'][1]])
        if 'extra_discrete' in c:
            s['dx_' + k] = np.array([c['extra_discrete'][1]])
    return s


# ---------------------------------------------------------------- systems
def load_board(name):
    d = json.load(open(os.path.join(DATA, name + '.json')))
    parts = []
    for fp in d['footprints']:
        if not populated(fp):
            continue
        cls, kind, mass, chip = classify(fp)
        if cls is None:
            continue
        body = MODULE_BODY_MM2 if kind == 'module' else fp['courtyard_mm2']
        parts.append(dict(ref=fp['ref'], name=fp['value'] or fp['lib'], cls=cls, kind=kind,
                          mass=mass, body=body, chip=chip, pads=fp['pads']))
    return dict(name=name, area_m2=d['board_area_mm2'] * 1e-6, layers=d['copper_layers'], parts=parts)


def th_board(spec, rows):
    parts = []
    for qty, name, cls, kind, mass, body, chip in rows:
        for i in range(qty):
            pads = 2 if kind in ('capacitor', 'resistor', 'coil') else 4
            parts.append(dict(ref=f'{name}#{i}', name=name, cls=cls, kind=kind, mass=mass,
                              body=body, chip=chip, pads=pads))
    b0 = spec[0]
    boards = [dict(name=b0['name'], area_m2=b0['area_mm2'] * 1e-6, layers=b0['layers'], parts=parts)]
    for b in spec[1:]:
        boards.append(dict(name=b['name'], area_m2=b['area_mm2'] * 1e-6, layers=b['layers'], parts=[]))
    return boards


def systems():
    mb1, cb1 = load_board('mb_v1'), load_board('cb_v1')
    mb2, cb2 = load_board('mb_v2'), load_board('cb_v2')
    return {
        'V1 (Apr 2026)': [(mb1, 1), (cb1, 3)],
        'V2 (current)': [(mb2, 1), (cb2, 4)],
        'Thymio II': [(b, 1) for b in th_board(TH.BOARDS, TH.PARTS)],
        'Thymio II + add-on': [(b, 1) for b in th_board(TH.BOARDS, TH.PARTS)]
                              + [(b, 1) for b in th_board(TH.ADDON_BOARDS, TH.ADDON_PARTS)],
    }


# ---------------------------------------------------------------- impact functions
def pcb_factor(s, layers):
    if layers <= 2:
        return s['pcb_2L']
    # linear in layer count between the 2- and 4-layer anchors
    return s['pcb_2L'] + (s['pcb_4L'] - s['pcb_2L']) * (layers - 2) / 2


def part_mass_g(p):
    return p['mass']


def nonsemi(s, p):
    k, m = p['kind'], p['mass']
    if k == 'capacitor': return s['capacitor_g'] * m
    if k == 'resistor': return s['resistor_g'] * m
    if k == 'coil': return s['coil_g'] * m
    if k == 'connector': return s['connector_g'] * m
    if k == 'switch': return s['switch_g'] * m
    if k in ('holder', 'speaker', 'mic', 'crystal'): return s['electromech_g'] * m
    raise ValueError(k)


def intensity(s, tech):
    if tech == '40nm': return s['int_40nm']
    if tech == 'discrete': return s['int_mature'] * s['discrete_mult']
    return s['int_mature']


def semi_m3(s, p):
    if p['kind'] == 'module':
        dies = (s['die_esp32s3'] + s['die_flash128']) / 100 * s['int_40nm']
        pcb = MODULE_PCB_M2 * (pcb_factor(s, 4) + s['assembly_m2'])
        rest = MODULE_PASSIVES_G * s['capacitor_g'] + MODULE_OTHER_G * s['electromech_g']
        return dies + 2 * s['package'] + pcb + rest
    c = CHIPS[p['chip']]
    v = s['die_' + p['chip']] / 100 * intensity(s, c['tech'])
    if 'extra_discrete' in c:
        v = v + s['dx_' + p['chip']] / 100 * intensity(s, 'discrete')
    # LED / VCSEL dies by area, like every other die; one package term per package
    v = v + c.get('leds', 0) * s['led_die_mm2'] / 100 * s['int_led']
    return v + s['package']


def semi_m2(s, p):
    # one generic rule: die = f x body area, mature-node intensity, plus one package
    return p['body'] / 100 * s['m2_die_frac'] * s['int_mature'] + s['package']


def evaluate(sysdef, s, method, breakdown=False):
    """Return total (array) or dict of category -> array."""
    out = {}
    def add(cat, v):
        out[cat] = out.get(cat, 0) + v
    for board, qty in sysdef:
        A = board['area_m2']
        if method == 'M1':
            mass_kg = A * (s['mass_4L'] if board['layers'] >= 4 else s['mass_2L'])
            mass_kg = mass_kg + sum(p['mass'] for p in board['parts']) / 1000
            add('populated board (mass)', qty * mass_kg * s['populated_kg'])
            continue
        add('Bare PCB', qty * A * pcb_factor(s, board['layers']))
        pads = sum(p['pads'] for p in board['parts'])
        add('Assembly, finish, solder', qty * (A * s['assembly_m2'] + pads * s['solder_pad']))
        for p in board['parts']:
            if p['kind'] == 'semi' or p['kind'] == 'module':
                v = semi_m3(s, p) if method == 'M3' else semi_m2(s, p)
            else:
                v = nonsemi(s, p)
            add(p['cls'], qty * v)
    return out if breakdown else sum(out.values())


def per_part(sysdef, s, method):
    rows = {}
    for board, qty in sysdef:
        for p in board['parts']:
            if p['kind'] in ('semi', 'module'):
                v = semi_m3(s, p) if method == 'M3' else semi_m2(s, p)
            else:
                v = nonsemi(s, p)
            key = (p['chip'] or p['kind'], p['cls'])
            rows[key] = rows.get(key, 0) + qty * v
    return rows


def mass_g(sysdef):
    tot = 0
    for board, qty in sysdef:
        m = board['area_m2'] * (P['mass_4L'][1] if board['layers'] >= 4 else P['mass_2L'][1]) * 1000
        tot += qty * (m + sum(p['mass'] for p in board['parts']))
    return tot


def die_area_mm2(sysdef):
    tot = 0
    for board, qty in sysdef:
        for p in board['parts']:
            if p['kind'] == 'module':
                tot += qty * (CHIPS['esp32s3']['die'][1] + CHIPS['flash128']['die'][1])
            elif p['kind'] == 'semi':
                c = CHIPS[p['chip']]
                tot += qty * (c['die'][1] + c.get('extra_discrete', (0, 0, 0))[1])
    return tot


if __name__ == '__main__':
    S = systems()
    mc, cen = draw(N), central()
    res = {}
    for name, sd in S.items():
        res[name] = {}
        for m in ('M1', 'M2', 'M3'):
            t = evaluate(sd, mc, m)
            res[name][m] = dict(central=float(evaluate(sd, cen, m)[0]), median=float(np.median(t)),
                                p05=float(np.percentile(t, 5)), p95=float(np.percentile(t, 95)))
        res[name]['mass_g'] = mass_g(sd)
        res[name]['board_cm2'] = sum(b['area_m2'] * q for b, q in sd) * 1e4
        res[name]['die_mm2'] = die_area_mm2(sd)
        res[name]['parts'] = sum(len(b['parts']) * q for b, q in sd)
        res[name]['breakdown_M3'] = {k: float(v[0]) for k, v in evaluate(sd, cen, 'M3', True).items()}
        res[name]['breakdown_M2'] = {k: float(v[0]) for k, v in evaluate(sd, cen, 'M2', True).items()}
    # correlated comparisons and sensitivity (Spearman rank correlation with the M3 total)
    rk = lambda a: np.argsort(np.argsort(a))
    stats = {}
    t = {n: {m: evaluate(sd, mc, m) for m in ('M1', 'M2', 'M3')} for n, sd in S.items()}
    for m in ('M1', 'M2', 'M3'):
        d = t['V2 (current)'][m] - t['V1 (Apr 2026)'][m]
        stats[f'V2_minus_V1_{m}'] = dict(median=float(np.median(d)), p05=float(np.percentile(d, 5)),
                                         p95=float(np.percentile(d, 95)), p_V2_higher=float((d > 0).mean()))
    for n in ('Thymio II', 'Thymio II + add-on'):
        r = t['V2 (current)']['M3'] / t[n]['M3']
        stats[f'V2_over_{n}_M3'] = dict(median=float(np.median(r)), p05=float(np.percentile(r, 5)), p95=float(np.percentile(r, 95)))
    for n in ('V1 (Apr 2026)', 'V2 (current)', 'Thymio II', 'Thymio II + add-on'):
        tt = rk(t[n]['M3'])
        corr = sorted(((float(np.corrcoef(rk(v), tt)[0, 1]), k) for k, v in mc.items() if np.ptp(v) > 0),
                      key=lambda x: -abs(x[0]))
        stats[f'sensitivity_{n}_M3'] = corr[:8]
        stats[f'per_board_{n}_M3'] = [(b['name'], q, float(evaluate([(b, 1)], cen, 'M3')[0])) for b, q in S[n]]
    res['stats'] = stats
    json.dump(res, open(os.path.join(HERE, 'results.json'), 'w'), indent=1)
    print(json.dumps(stats, indent=1))
    for name, r in res.items():
        if name == 'stats':
            continue
        print(f"\n{name}: {r['parts']} parts, {r['board_cm2']:.0f} cm2 board, {r['mass_g']:.0f} g, die {r['die_mm2']:.0f} mm2")
        for m in ('M1', 'M2', 'M3'):
            x = r[m]
            print(f"   {m}: central {x['central']:6.2f}  median {x['median']:6.2f}  [{x['p05']:.2f} - {x['p95']:.2f}] kg CO2e")
        print('   M3 breakdown:', {k: round(v, 3) for k, v in r['breakdown_M3'].items()})
