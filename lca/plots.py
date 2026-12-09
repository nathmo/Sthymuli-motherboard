"""Figures for the Sthymuli PCB screening LCA. Run after model.py (reads results.json and re-uses the model)."""
import json, os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import model as M

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'figures')
os.makedirs(OUT, exist_ok=True)
R = json.load(open(os.path.join(HERE, 'results.json'), encoding='utf-8'))

# reference palette (dataviz skill, light mode), fixed slot order
S = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647']
TXT, TXT2, GRID, SURF = '#191919', '#666666', '#e6e6e6', '#ffffff'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'text.color': TXT,
                     'axes.labelcolor': TXT2, 'xtick.color': TXT2, 'ytick.color': TXT2,
                     'axes.edgecolor': GRID, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.spines.left': False, 'axes.titlesize': 11, 'axes.titleweight': 'bold',
                     'axes.titlelocation': 'left', 'figure.facecolor': SURF, 'savefig.dpi': 150})
SYS = ['V1 (Apr 2026)', 'V2 (current)', 'Thymio II', 'Thymio II + add-on']
SYS_LBL = {'V1 (Apr 2026)': 'Sthymuli V1\n(Apr 2026: main + 3 cardinal)',
           'V2 (current)': 'Sthymuli V2\n(current: main + 4 cardinal)',
           'Thymio II': 'Thymio II\n(built new)',
           'Thymio II + add-on': 'Thymio II + ESP32-S3\nadd-on (both new)'}
METH = [('M1', 'M1 naive: assembly mass × populated-board kg factor'),
        ('M2', 'M2 area-based: board m² + components by footprint area'),
        ('M3', 'M3 detailed: board m² + each chip by die area & node')]


def note(fig, text):
    fig.text(0.01, 0.01, text, fontsize=7.5, color=TXT2, ha='left', va='bottom')


# ---------------------------------------------------------------- 1. methods compared
def fig_methods():
    fig, ax = plt.subplots(figsize=(11, 5.4))
    x = np.arange(len(SYS)); w = 0.26
    for i, (m, lbl) in enumerate(METH):
        c = [R[s][m]['central'] for s in SYS]
        lo = [R[s][m]['p05'] for s in SYS]; hi = [R[s][m]['p95'] for s in SYS]
        xs = x + (i - 1) * (w + 0.02)
        ax.bar(xs, c, w, color=S[i], label=lbl, zorder=2, edgecolor=SURF, linewidth=2)
        ax.vlines(xs, lo, hi, color=TXT, lw=1.2, zorder=3)
        ax.hlines(lo + hi, np.r_[xs, xs] - 0.04, np.r_[xs, xs] + 0.04, color=TXT, lw=1.2, zorder=3)
        for xx, cc in zip(xs, c):
            ax.text(xx, 1.22, f'{cc:.1f}', ha='center', va='center', fontsize=9, color=SURF,
                    fontweight='bold', zorder=4)
    ax.set_xticks(x, [SYS_LBL[s] for s in SYS])
    ax.set_yscale('log'); ax.set_ylim(1, 120)
    ax.set_yticks([1, 2, 5, 10, 20, 50, 100], ['1', '2', '5', '10', '20', '50', '100'])
    ax.set_ylabel('kg CO₂e per robot (log scale)')
    ax.grid(axis='y', color=GRID, zorder=0); ax.tick_params(axis='x', length=0)
    ax.legend(loc='upper right', frameon=False, fontsize=8.5)
    ax.set_title('Three methods, same boards: the naive method is the most uncertain and ranks V1 ≥ V2')
    note(fig, 'Bars: central estimate (value at the foot of each bar). Whiskers: 5–95 % of 5,000 Monte Carlo draws '
              '(log-triangular factors, shared across systems).\n'
              'Cradle-to-gate, climate change (GWP100); battery cells, motors and enclosure excluded.')
    fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(os.path.join(OUT, '1_methods.png')); plt.close(fig)


# ---------------------------------------------------------------- 2. what each method "sees"
def fig_drivers():
    metrics = [('board_cm2', 'Bare board area (cm²)', 'drives M2/M3 board term'),
               ('mass_g', 'Assembly mass (g)', 'the only input of M1'),
               ('die_mm2', 'Silicon die area (mm²)', 'drives M3 chip term'),
               ('parts', 'Placed parts', 'context')]
    fig, axs = plt.subplots(1, 4, figsize=(12, 4.0), sharey=True)
    y = np.arange(len(SYS))[::-1]
    for ax, (k, t, sub) in zip(axs, metrics):
        v = [R[s][k] for s in SYS]
        ax.barh(y, v, 0.6, color=S[0], zorder=2)
        for yy, vv in zip(y, v):
            ax.text(vv, yy, f' {vv:.0f}', va='center', fontsize=9)
        ax.set_title(t, fontsize=10); ax.set_xlabel(sub, fontsize=8)
        ax.set_xlim(0, max(v) * 1.3); ax.grid(axis='x', color=GRID, zorder=0)
        ax.tick_params(axis='y', length=0)
    axs[0].set_yticks(y, [SYS_LBL[s] for s in SYS], fontsize=8.5)
    fig.suptitle('Why the methods disagree: V1 and V2 have the same board area and mass, but V2 carries 50 % more silicon',
                 x=0.01, ha='left', fontweight='bold', fontsize=11)
    note(fig, 'Mass includes four 18650 holders in both V1 and V2 (~8 g each), which M1 prices as if they were electronics. '
              'Die areas are mostly estimates (±2×), see report.')
    fig.tight_layout(rect=(0, 0.05, 1, 0.93)); fig.savefig(os.path.join(OUT, '2_drivers.png')); plt.close(fig)


# ---------------------------------------------------------------- 3. breakdown (M3)
CATS = [('Bare PCB', 'Bare PCB'), ('Assembly, finish, solder', 'Assembly + finish + solder'),
        ('module', 'ESP32-S3 module'), ('ic', 'ICs (power, audio, sensors, MCU)'),
        ('discrete', 'MOSFETs, diodes, transistors'), ('led', 'LEDs & opto (WS2812B, ITR9909, IR rx)'),
        ('passive', 'Passives & inductors'), ('electromech', 'Connectors, holders, switches, speaker')]


def fig_breakdown():
    fig, ax = plt.subplots(figsize=(11, 4.6))
    systems, lbl = SYS, SYS_LBL
    y = np.arange(len(systems))[::-1]
    left = np.zeros(len(systems))
    for i, (k, name) in enumerate(CATS):
        v = np.array([R[s]['breakdown_M3'].get(k, 0) for s in systems])
        ax.barh(y, v, 0.62, left=left, color=S[i], label=name, edgecolor=SURF, linewidth=2, zorder=2)
        for yy, l, vv in zip(y, left, v):
            if vv > 0.75:
                ax.text(l + vv / 2, yy, f'{vv:.1f}', ha='center', va='center', fontsize=8.5,
                        color=TXT if i in (3, 4) else SURF, fontweight='bold', zorder=3)
        left += v
    for yy, t in zip(y, left):
        ax.text(t, yy, f'  {t:.1f} kg', va='center', fontsize=9.5, fontweight='bold')
    ax.set_yticks(y, [lbl[s] for s in systems], fontsize=8.5)
    ax.set_xlabel('kg CO₂e, M3 detailed method, central estimate')
    ax.set_xlim(0, left.max() * 1.15); ax.grid(axis='x', color=GRID, zorder=0); ax.tick_params(axis='y', length=0)
    ax.legend(loc='lower center', bbox_to_anchor=(0.5, -0.5), ncol=4, frameon=False, fontsize=8)
    ax.set_title('Where the carbon is (M3): RGB LEDs and bare boards dominate, not the ESP32')
    fig.tight_layout(); fig.savefig(os.path.join(OUT, '3_breakdown_M3.png'), bbox_inches='tight'); plt.close(fig)


# ---------------------------------------------------------------- 4. M2 vs M3 per part family (V2)
NICE = {'esp32s3_wroom': 'ESP32-S3-WROOM-1 module', 'ws2812b': 'WS2812B RGB LED (×50)', 'vl53l5cx': 'VL53L5CX ToF (×4)',
        'mosfet_dfn56': 'WSD20100 MOSFET (DFN5×6)', 'apds9960': 'APDS-9960 (×4)', 'lsm6ds3': 'LSM6DS3 IMU (×4)',
        'tps61088': 'TPS61088 boost', 'tca9548': 'TCA9548 I²C mux (TSSOP-24)', 'es7210': 'ES7210 ADC',
        'mosfet_p_so8': 'AO4435 MOSFET (SO-8)', 'cn3801': 'CN3801 charger', 'ns4168': 'NS4168 amp (ESOP-8)',
        'ch224k': 'CH224K PD sink', 'irm': 'IR receiver', 'diode_power': 'power diodes (SMA/SOD-123F)',
        'tps63802': 'TPS63802 buck-boost', 'mosfet_sot23': 'SOT-23 MOSFETs', 'srv05': 'SRV05 ESD',
        'led_small': 'small LEDs', 'diode_small': 'small diodes'}


def fig_m2_vs_m3():
    sd = M.systems()['V2 (current)']; cen = M.central()
    a, b = M.per_part(sd, cen, 'M2'), M.per_part(sd, cen, 'M3')
    keys = [k for k in a if k[1] in ('module', 'ic', 'discrete', 'led')]
    keys.sort(key=lambda k: -max(a[k][0], b[k][0]))
    keys = keys[:14][::-1]
    fig, ax = plt.subplots(figsize=(10, 5.6))
    y = np.arange(len(keys))
    for yy, k in zip(y, keys):
        ax.plot([a[k][0], b[k][0]], [yy, yy], color=GRID, lw=3, zorder=1, solid_capstyle='round')
    ax.scatter([a[k][0] for k in keys], y, s=70, color=S[1], zorder=3, edgecolor=SURF, linewidth=2,
               label='M2: die = 10 % of footprint, one generic intensity')
    ax.scatter([b[k][0] for k in keys], y, s=70, color=S[2], zorder=3, edgecolor=SURF, linewidth=2,
               label='M3: estimated die area × node intensity + package')
    for yy, k in zip(y, keys):
        r = a[k][0] / b[k][0]
        ax.text(max(a[k][0], b[k][0]) * 1.12, yy, f'M2/M3 = {r:.1f}×', va='center', fontsize=8, color=TXT2)
    ax.set_yticks(y, [NICE.get(k[0], k[0]) for k in keys], fontsize=8.5)
    ax.set_xscale('log'); ax.set_xlim(0.01, 15)
    ax.set_xticks([0.01, 0.03, 0.1, 0.3, 1, 3], ['0.01', '0.03', '0.1', '0.3', '1', '3'])
    ax.set_xlabel('kg CO₂e per robot for that part family (log scale), V2, central values')
    ax.grid(axis='x', color=GRID, zorder=0); ax.tick_params(axis='y', length=0)
    ax.legend(loc='lower right', frameon=False, fontsize=8.5)
    ax.set_title('Footprint area is a poor proxy for silicon (V2, top part families)')
    fig.tight_layout(); fig.savefig(os.path.join(OUT, '4_M2_vs_M3_parts.png')); plt.close(fig)


# ---------------------------------------------------------------- 5. scenarios, with part breakdown (M3)
def fig_scenarios():
    rows = [('V2 (current)', 'Sthymuli V2 (current)\nmain + 4 cardinal'),
            ('V1 (Apr 2026)', 'Sthymuli V1 (Apr 2026)\nmain + 3 cardinal'),
            ('Thymio II + add-on', 'Thymio II + ESP32-S3 add-on\n(both built new)'),
            ('Thymio II', 'Thymio II electronics\n(built new)')]
    v2 = R['V2 (current)']['M3']['central']
    fig, ax = plt.subplots(figsize=(11, 4.6))
    y = np.arange(len(rows))[::-1]
    left = np.zeros(len(rows))
    for i, (k, name) in enumerate(CATS):
        v = np.array([R[s]['breakdown_M3'].get(k, 0) for s, _ in rows])
        ax.barh(y, v, 0.6, left=left, color=S[i], label=name, edgecolor=SURF, linewidth=2, zorder=2)
        for yy, l, vv in zip(y, left, v):
            if vv > 0.75:
                ax.text(l + vv / 2, yy, f'{vv:.1f}', ha='center', va='center', fontsize=8.5,
                        color=TXT if i in (3, 4) else SURF, fontweight='bold', zorder=3)
        left += v
    for yy, (s, _), tot in zip(y, rows, left):
        m = R[s]['M3']
        ratio = '' if s == 'V2 (current)' else f"   V2 = {v2 / m['central']:.1f}× this"
        ax.text(tot + 0.12, yy, f"{m['central']:.1f} kg", va='center', fontsize=9.5, fontweight='bold')
        ax.text(tot + 1.15, yy, f"(5–95 %: {m['p05']:.1f}–{m['p95']:.0f}){ratio}", va='center', fontsize=8.5, color=TXT2)
    ax.set_yticks(y, [r[1] for r in rows], fontsize=8.5)
    ax.set_xlabel('kg CO₂e per robot, M3 detailed method, central estimate')
    ax.set_xlim(0, left.max() * 1.55)
    ax.grid(axis='x', color=GRID, zorder=0); ax.tick_params(axis='y', length=0)
    ax.legend(loc='lower center', bbox_to_anchor=(0.5, -0.36), ncol=4, frameon=False, fontsize=8)
    ax.set_title('Options compared: V2 is about twice a new Thymio II, with or without the ESP32-S3 add-on')
    note(fig, 'Functional gap of a Thymio II (even with the add-on) vs Sthymuli V2: no addressable RGB, no gyro/ToF, '
              '5.5 Wh battery vs ~4× more, no expansion. It has built-in motors, SD and a thermistor. Batteries excluded.')
    fig.tight_layout(rect=(0, 0.05, 1, 1)); fig.savefig(os.path.join(OUT, '5_scenarios.png'), bbox_inches='tight'); plt.close(fig)


# ---------------------------------------------------------------- 6. what one part costs (M3)
def fig_unit():
    s = M.central()
    g = lambda k: float(s[k][0])

    def split(chip):
        c = M.CHIPS[chip]
        die = g('die_' + chip) / 100 * float(M.intensity(s, c['tech'])[0]) if c['die'][2] else 0.0
        led = c.get('leds', 0) * g('led_die_mm2') / 100 * g('int_led')
        return [die * 1000, led * 1000, g('package') * 1000]
    ws = split('ws2812b')
    old = [ws[0], 3 * 0.5 * 41.4, ws[2]]   # previous version: each LED die = 50 % of EF 3.1 "LED, low power" (41.4 g)
    esp = [g('die_esp32s3') / 100 * g('int_40nm') * 1000, 0.0, g('package') * 1000]
    rows = [('WS2812B, previous version\n(each die = ½ of a generic EF 3.1 LED)', old),
            ('WS2812B, this version\n(LED dies by area)', ws),
            ('0603 single LED', split('led_small')),
            ('APDS-9960 gesture sensor', split('apds9960')),
            ('MCP23017 I/O expander', split('mcp23017')),
            ('ESP32-S3 chip alone\n(die + package, no module)', esp)]
    parts = [('Silicon die (driver, logic)', S[0]), ('LED / VCSEL dies', S[1]), ('Package (flat, per package)', S[2])]
    fig, ax = plt.subplots(figsize=(10, 4.8))
    y = np.arange(len(rows))[::-1]
    left = np.zeros(len(rows))
    for j, (name, col) in enumerate(parts):
        v = np.array([r[1][j] for r in rows])
        ax.barh(y, v, 0.62, left=left, color=col, label=name, edgecolor=SURF, linewidth=2, zorder=2)
        for yy, l, vv in zip(y, left, v):
            if vv >= 9:
                ax.text(l + vv / 2, yy, f'{vv:.0f}', ha='center', va='center', fontsize=8.5,
                        color=SURF, fontweight='bold', zorder=3)
        left += v
    for yy, tt in zip(y, left):
        ax.text(tt, yy, f'  {tt:.0f} g', va='center', fontsize=9.5, fontweight='bold')
    ax.set_yticks(y, [r[0] for r in rows], fontsize=8.5)
    ax.set_xlabel('g CO₂e per part, M3, central estimate')
    ax.set_xlim(0, left.max() * 1.15); ax.grid(axis='x', color=GRID, zorder=0); ax.tick_params(axis='y', length=0)
    ax.legend(loc='center right', frameon=False, fontsize=8.5)
    ax.set_title('One WS2812B: ~55 g once its LED dies are costed by area, a third of an ESP32-S3 chip')
    note(fig, 'LED dies: 0.06 mm² each × 10 kg CO₂e/cm² (range 1.2–60, from the DOE 2012 LED LCA). '
              'Silicon: die area × 2.0–2.1 kg CO₂e/cm².\nPackage: 20 g each, now the most uncertain term (5–150 g).')
    fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig(os.path.join(OUT, '6_per_part.png')); plt.close(fig)


if __name__ == '__main__':
    fig_methods(); fig_drivers(); fig_breakdown(); fig_m2_vs_m3(); fig_scenarios(); fig_unit()
    print('figures in', OUT)
