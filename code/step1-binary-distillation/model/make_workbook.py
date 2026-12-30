"""Build step1_binary_distillation.xlsx from the CSV files. Costs in the Aspen sheets are live formulas on the Assumptions sheet."""
import os, sys, numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.chart import ScatterChart, Reference, Series
from openpyxl.drawing.image import Image
from openpyxl.drawing.line import LineProperties
from openpyxl.drawing.text import ParagraphProperties, CharacterProperties
from openpyxl.chart.shapes import GraphicalProperties
import prices
from study import CASES, OUT, STEAM, COOL
from aspen_params import read
ROOT = os.path.abspath(os.path.join(OUT, '..')); dst = sys.argv[1]
rd = lambda n: pd.read_csv(os.path.join(OUT, n+'.csv'))
F = 'Arial'; f = lambda **k: Font(name=F, size=k.pop('size', 10), **k)
HF = PatternFill('solid', fgColor='1F3A5F'); PF = PatternFill('solid', fgColor='6B6B6B'); IN = PatternFill('solid', fgColor='FFF9DB'); BAND = PatternFill('solid', fgColor='EEF3F9')
thin = Side(style='thin', color='D0D0D0')
H = {'mixture':'Mixture','P_top_bar':'Pressure (bar)','P_bar':'Pressure (bar)','feed_spec':'Feed condition','Rmin':'Minimum reflux ratio','R_over_Rmin':'R / Rmin','N_stages':'Stages (incl. condenser and reboiler)',
 'feed_stage':'Feed stage','reflux_ratio':'Reflux ratio R','boilup_ratio':'Boilup ratio','T_top_C':'Top T (°C)','T_bottom_C':'Bottom T (°C)','xD':'Distillate x (light)','xB':'Bottoms x (light)','Q_cond_kW':'Condenser duty (kW)','Q_reb_kW':'Reboiler duty (kW)',
 'aspen_status':'Run status','flood_pct':'Percent of flooding','tray_eff':'Tray efficiency','actual_trays':'Actual trays','height_m':'Height (m)','diameter_m':'Diameter (m)','Ac_m2':'Condenser area (m²)','Ar_m2':'Reboiler area (m²)',
 'cooling_utility':'Cooling utility','heating_utility':'Heating utility','cost_shell':'Shell ($)','cost_trays':'Trays ($)','cost_exchangers':'Heat exchangers ($)','cost_vacuum':'Vacuum system ($)','capital':'Capital ($)','steam_per_yr':'Steam ($/yr)',
 'cooling_per_yr':'Cooling ($/yr)','opex_per_yr':'Utilities ($/yr)','TAC_3yr_payback':'Total annual cost ($/yr)','cum_cost_1yr':'Cost after 1 yr ($)','cum_cost_5yr':'Cost after 5 yr ($)','cum_cost_10yr':'Cost after 10 yr ($)','cum_cost_20yr':'Cost after 20 yr ($)',
 'PV_cost_20yr_10pct':'Present value of cost ($)','utility_cost_per_t_distillate':'Utilities per t distillate ($/t)','TAC_per_t_distillate':'Total annual cost per t distillate ($/t)','recovery_light':'Recovery of light component','within_flood_limit':'Below flooding?','meets_spec':'Meets purity spec?',
 'extra_utility_vs_design_per_yr':'Extra utilities vs design ($/yr)','feed_T_C':'Feed T (°C)','feed_q':'Feed quality q','P_bottom_bar':'Bottom pressure (bar)','status':'Run status','reflux_basis':'Reflux held or raised','rel_volatility':'Relative volatility','x':'x (light, liquid)','y':'y (light, vapor)','T_C':'T (°C)',
 'stage':'Stage','role':'Role','P_bar_':'Pressure (bar)','x_light':'x (light)','y_light':'y (light)','L_kmol_h':'Liquid flow (kmol/h)','V_kmol_h':'Vapor flow (kmol/h)','R_over_Rmin_target':'Target R / Rmin','reflux_ratio_needed':'Reflux ratio that meets the spec','study':'Study'}
def fmt(c):
    if c.startswith(('cost_','capital','steam','cooling_per','opex','TAC_3','cum_','PV','extra')): return '$#,##0;-$#,##0;-'
    if '_per_t_' in c: return '$#,##0.00'
    if c in ('N_stages','feed_stage','actual_trays','stage'): return '0'
    if c.startswith(('xD','xB','x_','y_')) or c in ('x','y','recovery_light'): return '0.0000'
    if c.startswith(('T_','Q_','feed_T','L_k','V_k','flood')): return '#,##0.0'
    if c in ('P_top_bar','P_bar'): return '0.0###'
    return '0.000'

wb = Workbook(); wb.remove(wb.active)
A = "Assumptions"; REFS = {}
def title(ws, t, sub):
    ws['A1'] = t; ws['A1'].font = f(size=14, bold=True); ws['A2'] = sub; ws['A2'].font = f(color='555555'); ws.sheet_view.showGridLines = False
def sheet(name, d, t, sub, source, formulas=None, names=None):
    """Data table from row 4. formulas maps a column to a function(row, col letters) giving a formula."""
    ws = wb.create_sheet(name); title(ws, t, sub); cols = list(d.columns); let = {c: L(i+1) for i, c in enumerate(cols)}; py = source == 'python'
    ws.sheet_properties.tabColor = '6B6B6B' if py else '1F3A5F'
    for j, c in enumerate(cols, 1):
        h = (names or {}).get(c, H.get(c, c)); q = ws.cell(4, j, h); q.font = f(bold=True, color='FFFFFF'); q.fill = PF if py else HF; q.alignment = Alignment(wrap_text=True, vertical='center', horizontal='left' if d[c].dtype == object or str(d[c].dtype) == 'str' else 'center')
        w = max(11, min(34, d[c].astype(str).str.len().max()+2)) if not pd.api.types.is_numeric_dtype(d[c]) else 13; ws.column_dimensions[L(j)].width = w
    ws.row_dimensions[4].height = 44; font = f()
    fm = [fmt(c) for c in cols]
    for i, r in enumerate(d.itertuples(index=False), 5):
        for j, v in enumerate(r):
            c = cols[j]; q = ws.cell(i, j+1)
            if not py and c.startswith('cost_') and pd.notna(v) and v: q.value = f'={v/prices.ESC!r}*{A}!$B$9'      # 2006 dollars x multiplier
            elif formulas and c in formulas and pd.notna(v): q.value = formulas[c](i, let)
            elif isinstance(v, (bool, np.bool_)): q.value = 'yes' if v else 'no'
            elif pd.isna(v): continue
            else: q.value = v.item() if hasattr(v, 'item') else v
            q.font = font
            if not isinstance(v, str): q.number_format = fm[j]
    ws.freeze_panes = ws.cell(5, 2); ws.auto_filter.ref = f'A4:{L(len(cols))}{4+len(d)}'; REFS[name] = (let, d.reset_index(drop=True)); return ws

for n in ('Read me','Summary','Assumptions','Mixtures and models','Charts','Aspen screenshots'): wb.create_sheet(n)

# ---- assumptions
ws = wb['Assumptions']; title(ws, 'Assumptions', 'Blue cells are inputs. Change one and every cost in the Aspen sheets, the summary and the charts updates.')
rows = [('Operating hours per year', 8000, '#,##0', 'Typical 91% on-stream time'), ('Payback period for total annual cost (yr)', 3, '0', 'Total annual cost = capital / payback + yearly utilities'),
        ('Discount rate', .10, '0%', 'Used for present value only'), ('Project life for present value (yr)', 20, '0', ''), ('Equipment cost multiplier', prices.ESC, '0.00', 'Brings the 2006 equipment formulas to October 2026. See Cost year below')]
for i, r in enumerate(rows, 5):
    for j, v in enumerate((r[0], r[1], r[3])): ws.cell(i, j+1, v).font = f(color='0000FF') if j == 1 else f()
    ws.cell(i, 2).number_format = r[2]; ws.cell(i, 2).fill = IN
ws['A4'] = 'Economic basis'; ws['A4'].font = f(bold=True); ws['A11'] = 'Utility prices'; ws['A11'].font = f(bold=True); ws['B11'] = '$/GJ'; ws['B11'].font = f(bold=True)
CHK = 'https://pmc.ncbi.nlm.nih.gov/articles/PMC8851639/table/tbl3'; r0 = 12
U = [(s[0], s[2]) for s in STEAM]+[(c[0], c[4]) for c in COOL]
for i, (n, p) in enumerate(U, r0):
    ws.cell(i, 1, n).font = f(); q = ws.cell(i, 2, p); q.font = f(color='0000FF'); q.fill = IN; q.number_format = '0.000'
    ws.cell(i, 3, ('Looked up December 2026: US industrial gas at $%.2f/GJ (12-month average to July 2026, %s), %.1f%% boiler efficiency and 30%% for other costs (%s)' % (prices.GAS, prices.SOURCES['gas'], prices.BOILER*100, prices.SOURCES['steam']) if 'steam' in n
      else 'Looked up December 2026: electricity at %.2f cents/kWh (%s), tower water at $%.2f/t (%s), cooling plant power use from %s and %s' % (prices.ELEC_KWH*100, prices.SOURCES['power'], prices.WATER, prices.SOURCES['water'], prices.SOURCES['split'], prices.SOURCES['chiller'])+('. Assumes the same share of the ideal efficiency as a chiller' if n.startswith('Refr') else ''))).font = f()
r1 = r0+len(U)-1; UT = f'{A}!$A${r0}:$A${r1}'; UP = f'{A}!$B${r0}:$B${r1}'
ws.cell(r1+2, 1, 'Fixed in the sizing calculation (changing these needs a rerun)').font = f(bold=True)
for i, (a, b) in enumerate([
 ('Feed', '100 kmol/h'), ('Shell cost', '$17,640 x D^1.066 x H^0.802, with a pressure factor above 3.5 bar gauge, in 2006 dollars. Checked against '+CHK), ('Tray cost', '$229 x D^1.55 per tray, in 2006 dollars. Same source'), ('Heat exchanger cost', '$7,296 x area^0.65 each, in 2006 dollars. Same source'),
 ('Cost year', f"The formulas are taken as 2006 dollars: Luyben's matching compressor formula carries a 2006-level cost index ({prices.SOURCES['base']}). The plant cost index (CEPCI) averaged {prices.CEPCI_2006} in 2006 and is estimated at {prices.CEPCI_NOW:.0f} for October 2026, from about 800 in 2024, +1.6% for 2025 ({prices.SOURCES['cepci25']}) and +9.5% over a year earlier ({prices.SOURCES['cepci26']})"), ('Heat transfer', 'U = 0.852 kW/m²K condenser, 0.568 kW/m²K reboiler, temperature difference capped at 35 °C'),
 ('Diameter', '80% of flooding (Fair correlation), 0.61 m tray spacing'), ('Tray efficiency', "O'Connell correlation"), ('Vacuum system', 'Steam-jet ejector correlation, only below 0.95 bar. After Seider, not independently checked'), ('Pressure drop', 'Zero, except ethylbenzene / styrene at 0.3 kPa per stage')], r1+3):
    ws.cell(i, 1, a).font = f(); ws.cell(i, 2, b).font = f()
ws.column_dimensions['A'].width = 44; ws.column_dimensions['B'].width = 14; ws.column_dimensions['C'].width = 80

# ---- aspen tables
hrs = f'{A}!$B$5'; pay = f'{A}!$B$6'; dis = f'{A}!$B$7'; life = f'{A}!$B$8'
cap = lambda i, c: f"={c['cost_shell']}{i}+{c['cost_trays']}{i}+{c['cost_exchangers']}{i}" + (f"+{c['cost_vacuum']}{i}" if 'cost_vacuum' in c else '')
FX = dict(steam_per_yr=lambda i, c: f"={c['Q_reb_kW']}{i}*0.0036*{hrs}*INDEX({UP},MATCH({c['heating_utility']}{i},{UT},0))",
  cooling_per_yr=lambda i, c: f"={c['Q_cond_kW']}{i}*0.0036*{hrs}*INDEX({UP},MATCH({c['cooling_utility']}{i},{UT},0))",
  opex_per_yr=lambda i, c: f"={c['steam_per_yr']}{i}+{c['cooling_per_yr']}{i}", capital=cap,
  TAC_3yr_payback=lambda i, c: f"={c['capital']}{i}/{pay}+{c['opex_per_yr']}{i}",
  PV_cost_20yr_10pct=lambda i, c: f"={c['capital']}{i}+{c['opex_per_yr']}{i}*(1-(1+{dis})^-{life})/{dis}")
for n in (1, 5, 10, 20): FX[f'cum_cost_{n}yr'] = (lambda n: lambda i, c: f"={c['capital']}{i}+{n}*{c['opex_per_yr']}{i}")(n)
drop = ['utility_cost_per_t_distillate','TAC_per_t_distillate','recovery_light']
def ord_(d): o = {c['name']: i for i, c in enumerate(CASES.values())}; return d.sort_values('mixture', key=lambda s: s.map(o), kind='stable').reset_index(drop=True)
def tab(n): d = ord_(rd('aspen/'+n)).drop(columns=drop, errors='ignore'); return d[[c for c in d if c != 'aspen_status']+['aspen_status']]
LR, SR, PD, PR = tab('long_run'), tab('short_run'), tab('pressure_feed_design'), tab('pressure_feed_fixedR')
SR = SR.drop(columns=['feed_spec']+[c for c in SR if c.startswith('cost_') or c in ('capital','tray_eff','height_m','diameter_m')], errors='ignore')
LR = LR.drop(columns=['feed_spec','flood_pct'])
src = 'Column results: Aspen Plus V15 (RadFrac). Sizes and costs: correlations on the Assumptions sheet applied to the Aspen results.'
sheet('Aspen long run', LR, 'Long run: a new column designed for each reflux ratio', 'Aspen finds the reflux that meets both purity specs for each stage count. Saturated-liquid feed. '+src, 'aspen', FX)
base = {c['name']: c['P'][c['base']] for c in CASES.values()}
let, d = None, None
sheet('Aspen pressure and feed', PD, 'Pressure and feed temperature sweep at constant product purity', 'Base column (stages and feed stage fixed). Aspen finds the reflux that still meets the specs. '+src, 'aspen', FX)
let, d = REFS['Aspen pressure and feed']; brow = {m: d.index[(d.mixture == m) & (d.P_top_bar == base[m]) & (d.feed_spec == 'q=1.0')][0]+5 for m in base}
SX = dict(FX); SX['extra_utility_vs_design_per_yr'] = lambda i, c: f"={c['opex_per_yr']}{i}-'Aspen pressure and feed'!{let['opex_per_yr']}${brow[SR.mixture[i-5]]}"
sheet('Aspen short run', SR, 'Short run: the base column is already built and only the reflux changes', 'Trays, diameter and exchangers are fixed, so more reflux buys purity with utilities until the column floods. '+src, 'aspen', SX)
sheet('Aspen fixed reflux', PR, 'Pressure and feed temperature sweep at constant reflux', 'Same column and same reflux ratio (1.2 x Rmin at base pressure). Purity is free to move. Where the vapor in the feed is more than that reflux can handle, the reflux was raised to near the lowest that runs. '+src, 'aspen', FX)
sheet('Aspen stages vs reflux', ord_(rd('aspen/stages_vs_reflux_grid')), 'Every Aspen design that met the purity spec', 'Stage count, feed stage and the reflux Aspen needed. Source: Aspen Plus V15.', 'aspen')
sheet('Aspen tray profiles', ord_(rd('aspen/tray_profiles')), 'Stage-by-stage profiles at base pressure', 'Stage 1 is the condenser. Source: Aspen Plus V15.', 'aspen')
sheet('Aspen equilibrium', ord_(rd('aspen/vle')), 'Equilibrium data behind the T-xy and y-x graphs', 'Bubble-point flashes at five pressures per mixture. x and y are mole fractions of the lighter component. Source: Aspen Plus V15.', 'aspen')
cm = ord_(rd('aspen/aspen_vs_python')); nm = {}
for q, t in (('xD','Distillate x'),('xB','Bottoms x'),('T_top_C','Top T (°C)'),('T_bottom_C','Bottom T (°C)'),('Q_cond_kW','Condenser duty (kW)'),('Q_reb_kW','Reboiler duty (kW)')): nm[q+'_aspen'] = t+', Aspen'; nm[q+'_python'] = t+', Python'
cm['study'] = cm.study.map({'pressure_feed_fixedR':'pressure and feed','reflux_trays_longrun':'long run','reflux_existing_column':'short run'})
sheet('Aspen vs Python', cm, 'Same column solved by both programs', '675 columns with identical stages, feed, pressure and reflux. Differences come from the two sets of interaction parameters.', 'aspen', names=nm)
psub = 'Source: independent Python column model (not Aspen), with its own interaction parameters. Kept as a cross-check.'
pl = rd('reflux_trays_longrun').drop(columns=drop+['flood_pct','feed_T_C','feed_q'], errors='ignore'); ps = rd('reflux_existing_column'); ps = ps[[c for c in ps if c in SR.columns]]; pp = rd('pressure_feed_design').drop(columns=drop+['flood_pct'], errors='ignore')
sheet('Python long run', ord_(pl), 'Long run, Python model', psub, 'python'); sheet('Python short run', ord_(ps), 'Short run, Python model', psub, 'python'); sheet('Python pressure and feed', ord_(pp), 'Pressure and feed sweep at constant purity, Python model', psub, 'python')

# ---- mixtures
ws = wb['Mixtures and models']; title(ws, 'Mixtures and thermodynamic models', 'Interaction parameters are the ones Aspen loaded from its APV150 databanks. Component 1 is the lighter one.')
hd = ['Mixture','What it shows','Property method','Feed x (light)','Distillate spec','Bottoms spec','Base pressure (bar)','Pressures run (bar)','a12','a21','b12 (K)','b21 (K)','alpha','Peng-Robinson kij','Parameters fitted from (°C)','Parameters fitted to (°C)']
def head(ws, r, hd):
    for j, h in enumerate(hd, 1): q = ws.cell(r, j, h); q.font = f(bold=True, color='FFFFFF'); q.fill = HF; q.alignment = Alignment(wrap_text=True, vertical='center')
    ws.row_dimensions[r].height = 44
head(ws, 4, hd)
for i, (k, c) in enumerate(CASES.items(), 5):
    p = read(os.path.join(ROOT, 'aspen/par_reports', k+'_par.rep'), 'NRTL' if k != 'PP' else 'PRKBV'); n = k != 'PP'
    v = [c['name'], c['scenario'], 'NRTL' if n else 'Peng-Robinson', c['z'], c['xD'], c['xB'], c['P'][c['base']], ', '.join(f'{x:g}' for x in c['P'])]+([p[1][0], p[1][1], p[2][0], p[2][1], p[3][0], None, p[7][0]-273.15, p[8][0]-273.15] if n else [None]*5+[p[1][0], None, None])
    for j, x in enumerate(v, 1): q = ws.cell(i, j, x); q.font = f(); q.alignment = Alignment(wrap_text=True, vertical='top')
    for j in (15, 16): ws.cell(i, j).number_format = '0'
for j, w in enumerate([24,40,16,11,11,11,12,22,10,10,11,11,8,14,14,14], 1): ws.column_dimensions[L(j)].width = w
ws['A13'] = 'Minimum reflux ratio'; ws['A13'].font = f(bold=True); head(ws, 14, ['Mixture','Pressure (bar)','Rmin, Aspen','Rmin, Python']); rm = rd('aspen/rmin')
for i, r in enumerate(rm.itertuples(), 15):
    for j, x in enumerate((r.mixture, r.P_top_bar, r.Rmin_aspen, r.Rmin_python), 1): q = ws.cell(i, j, x); q.font = f(); q.number_format = '0.000' if j > 2 else '0.0###'; q.alignment = Alignment(horizontal='left' if j == 1 else 'right')
ws.cell(46, 1, 'Aspen Rmin is the lowest reflux that met the spec in very tall Aspen columns, so it sits at or slightly above the true minimum.').font = f(color='555555')

# ---- summary
ws = wb['Summary']; title(ws, 'Summary', 'Base pressure, saturated-liquid feed of 100 kmol/h. Column results from Aspen Plus V15; costs from the Assumptions sheet. All cells are formulas.')
hd = ['Mixture','Pressure (bar)','Rmin','Base stages','Base feed stage','Base reflux ratio','Actual trays','Diameter (m)','Reboiler duty (kW)','Capital ($)','Utilities ($/yr)','Total annual cost ($/yr)']
ws['A4'] = 'Base column (about 1.2 x Rmin)'; ws['A4'].font = f(bold=True); head(ws, 5, hd)
bl = REFS['Aspen pressure and feed'][0]; PS = "'Aspen pressure and feed'!"
for i, m in enumerate(base, 6):
    b = brow[m]
    for j, c in enumerate(['mixture','P_top_bar','Rmin','N_stages','feed_stage','reflux_ratio','actual_trays','diameter_m','Q_reb_kW','capital','opex_per_yr','TAC_3yr_payback'], 1):
        q = ws.cell(i, j, f'={PS}{bl[c]}{b}'); q.font = f(color='008000'); q.number_format = 'General' if j == 1 else fmt(c)
ll, ld = REFS['Aspen long run']; LS = "'Aspen long run'!"; rng = {}
for m in base:
    ix = ld.index[(ld.mixture == m) & (ld.P_top_bar == base[m])]; assert (np.diff(ix) == 1).all(); rng[m] = (ix[0]+5, ix[-1]+5)
ws['A14'] = 'Long run: the R / Rmin that gives the lowest cost, by how long you count the utility bill'; ws['A14'].font = f(bold=True)
hd = ['Mixture','Capital only','1 year','3-yr payback','5 years','10 years','20 years','Lowest total annual cost ($/yr)','Stages at that point','Total annual cost at the highest reflux run ($/yr)']; head(ws, 15, hd)
for i, m in enumerate(base, 16):
    a, b = rng[m]; R = lambda c: f"{LS}${ll[c]}${a}:${ll[c]}${b}"
    ws.cell(i, 1, m).font = f()
    for j, c in enumerate(['capital','cum_cost_1yr','TAC_3yr_payback','cum_cost_5yr','cum_cost_10yr','cum_cost_20yr'], 2): ws.cell(i, j, f"=INDEX({R('R_over_Rmin')},MATCH(MIN({R(c)}),{R(c)},0))").number_format = '0.00'
    ws.cell(i, 8, f"=MIN({R('TAC_3yr_payback')})").number_format = '$#,##0'; ws.cell(i, 9, f"=INDEX({R('N_stages')},MATCH(H{i},{R('TAC_3yr_payback')},0))").number_format = '0'; ws.cell(i, 10, f"={LS}{ll['TAC_3yr_payback']}{b}").number_format = '$#,##0'
    for j in range(2, 11): ws.cell(i, j).font = f()
ws['A24'] = 'Short run: raising the reflux of the base column after it is built'; ws['A24'].font = f(bold=True)
hd = ['Mixture','Extra utilities at 1.5 x Rmin ($/yr)','Distillate x at 1.5 x Rmin','Percent of flooding at 1.5 x Rmin','R / Rmin where the column floods','Extra utilities as % of design','Extra utilities at 1.5 x Rmin, trays free to change ($/yr)']; head(ws, 25, hd[:6])
sl, sd = REFS['Aspen short run']; SS = "'Aspen short run'!"
for i, m in enumerate(base, 26):
    ix = sd.index[sd.mixture == m]; a, b = ix[0]+5, ix[-1]+5; e = ix[np.argmin(np.abs(sd.R_over_Rmin[ix]-1.5))]+5; R = lambda c: f"{SS}${sl[c]}${a}:${sl[c]}${b}"; fl, rr = R('flood_pct'), R('R_over_Rmin'); mt = f'MATCH(100,{fl},1)'
    vals = [m, f"={SS}{sl['extra_utility_vs_design_per_yr']}{e}", f"={SS}{sl['xD']}{e}", f"={SS}{sl['flood_pct']}{e}",
            f"=INDEX({rr},{mt})+(100-INDEX({fl},{mt}))*(INDEX({rr},{mt}+1)-INDEX({rr},{mt}))/(INDEX({fl},{mt}+1)-INDEX({fl},{mt}))", f"=B{i}/K{i-20}"]
    for j, (v, n) in enumerate(zip(vals, ['General','$#,##0','0.0000','0.0','0.00','0%']), 1): q = ws.cell(i, j, v); q.font = f(); q.number_format = n
notes = ['How to read this', 'With only the purchase price in view, the cheapest column runs at a high reflux with few trays. As years of steam are added, the cheapest reflux falls toward the minimum and more trays pay for themselves.',
 'Once the column is built, extra reflux only adds utility cost and purity, and the column floods at about 1.5 to 1.7 x Rmin because it was sized at 80% of flooding.']
for i, t in enumerate(notes, 34): ws.cell(i, 1, t).font = f(bold=i == 34)
for j in range(1, 13): ws.column_dimensions[L(j)].width = 24 if j == 1 else 15
for r in range(6, 12): ws.cell(r, 1).fill = BAND; ws.cell(r+10, 1).fill = BAND; ws.cell(r+20, 1).fill = BAND

# ---- charts
ws = wb['Charts']; title(ws, 'Reflux ratio and cost, from the Aspen runs', 'Left: long run, a new column for each reflux. Right: short run, the base column with only the reflux changed.')
def line(ch, sh, x, y, a, b, name, col):
    s = Series(Reference(wb[sh], min_col=y, min_row=a, max_row=b), Reference(wb[sh], min_col=x, min_row=a, max_row=b), title=name); s.graphicalProperties.line.solidFill = col; s.graphicalProperties.line.width = 25400; s.marker.symbol = 'circle'; s.marker.size = 6; s.marker.graphicalProperties.solidFill = col; s.marker.graphicalProperties.line.solidFill = col; s.smooth = False; ch.series.append(s)
def mk(t, y, nf, xmax):
    ch = ScatterChart(); ch.style = 2; ch.title = t; ch.x_axis.title = 'R / Rmin'; ch.y_axis.title = y; ch.height = 8.2; ch.width = 15.5; ch.roundedCorners = False; ch.legend.position = 'b'
    ch.legend.overlay = False; ch.title.overlay = False; ch.x_axis.title.overlay = False; ch.y_axis.title.overlay = False; ch.x_axis.delete = False; ch.y_axis.delete = False
    ch.x_axis.number_format = '0.0'; ch.y_axis.number_format = nf; ch.x_axis.scaling.max = xmax; ch.x_axis.majorGridlines = None; ch.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill='E3E3E3', w=6350))
    ch.title.tx.rich.p[0].pPr = ParagraphProperties(defRPr=CharacterProperties(sz=1200, b=True)); ch.title.tx.rich.p[0].r[0].rPr = CharacterProperties(sz=1200, b=True); return ch
from openpyxl.utils import column_index_from_string as ci
for i, m in enumerate(base):
    a, b = rng[m]; ch = mk(m+': yearly cost of a new column', '$/yr', '$#,##0', 3); ch.x_axis.scaling.min = 1
    # utilities and total annual cost; the gap between them is annualised capital
    line(ch, 'Aspen long run', ci(ll['R_over_Rmin']), ci(ll['TAC_3yr_payback']), a, b, 'Total annual cost', '257DE0'); line(ch, 'Aspen long run', ci(ll['R_over_Rmin']), ci(ll['opex_per_yr']), a, b, 'Utilities only', 'F47230'); ws.add_chart(ch, f'A{4+i*18}')
    ix = sd.index[(sd.mixture == m) & (sd.R_over_Rmin <= 2.01)]; ch = mk(m+': extra utilities, existing column', '$/yr vs design', '$#,##0', 2); ch.x_axis.scaling.min = .8; ch.x_axis.tickLblPos = 'low'; ch.legend = None
    line(ch, 'Aspen short run', ci(sl['R_over_Rmin']), ci(sl['extra_utility_vs_design_per_yr']), ix[0]+5, ix[-1]+5, 'Extra utilities', '257DE0'); ws.add_chart(ch, f'J{4+i*18}')

# ---- screenshots
ws = wb['Aspen screenshots']; title(ws, 'Aspen Plus V15 screenshots', 'Flowsheets show the first-pass columns (23, 20, 34, 25, 46 and 172 stages), before they were resized to the Summary base columns. The equilibrium graphs are not affected. Full-size files are in the screenshots folder.')
for i, (k, c) in enumerate(CASES.items()):
    r = 4+i*22; ws.cell(r, 1, c['name']).font = f(bold=True, size=12)
    for j, s in enumerate(('flowsheet','Txy','yx')):
        im = Image(os.path.join(ROOT, 'screenshots', f'{k}_{s}.png')); im.width, im.height = 760, 402; ws.add_image(im, f'{L(1+j*12)}{r+1}')

# ---- read me
ws = wb['Read me']; title(ws, 'Step 1: binary distillation of six mixtures', 'Data set for the interactive separation page')
T = [('What is here', None), ('Summary', 'Base column, cheapest reflux in the long run and cost of extra reflux in the short run, per mixture'), ('Assumptions', 'Prices and economic basis. Edit the blue cells'), ('Mixtures and models','Specs, property methods, Aspen interaction parameters, minimum reflux'), ('Charts','Cost against reflux ratio for each mixture'), ('Aspen screenshots','Equilibrium graphs and first-pass column flowsheets from the Aspen window. The Summary columns were resized afterwards'),
 ('Aspen ... sheets (blue tabs)','Results from Aspen Plus V15 RadFrac columns and flashes'), ('Python ... sheets (gray tabs)','Results from an independent Python column model, kept as a cross-check. Not Aspen'), ('', None),
 ('How the runs were made', None), ('Column','Total condenser is stage 1, kettle reboiler is the last stage, feed on-stage. Distillate rate fixed by the mass balance, so meeting the distillate spec also meets the bottoms spec'),
 ('Property methods','NRTL for the five liquid mixtures, Peng-Robinson for propylene / propane'), ('Short run','The column is built. Trays, diameter and exchangers are fixed and only the reflux changes'), ('Long run','Trays, feed stage and diameter are chosen for each reflux ratio, and cost is counted over the years'), ('', None),
 ('Limits to keep in mind', None),
 ('Costs','Good for comparing designs with each other. Equipment costs are published 2006 correlations brought to October 2026 with an estimated plant cost index. Utility prices were looked up in December 2026 and cover operating cost only, see Assumptions'),
 ('High pressures','Aspen fitted its NRTL parameters over limited temperatures (see Mixtures and models). Acetone / chloroform from 2 bar, ethanol / water and methanol / water from 2 bar, benzene / toluene from 2 bar at the bottom of the column, and ethylbenzene / styrene from 0.2 bar run hotter than that range, so those rows are extrapolations'),
 ('Ethanol / water at 5 bar','Aspen puts the azeotrope at 0.842 ethanol there, almost at the 0.84 spec, so reflux rises steeply. The Python model does not show this'),
 ('Ethylbenzene / styrene','Cost alone favors higher pressure, but the calculation has no penalty for styrene polymerizing in a hotter bottom. That is why the base case stays at 0.1 bar'),
 ('Raised reflux', f"{int((PR.reflux_basis != 'held').sum())} rows on the fixed-reflux sheet cannot run at the common reflux, because the feed brings in more vapor than the overhead at that reflux. All are methanol / water or ethanol / water with vapor-rich feeds. They show a reflux close to the lowest that runs instead, with boilup at 5% of the bottoms flow, and are marked in the Reflux held or raised column"),
 ('Sizing','Aspen gives duties, temperatures, compositions and flows. Diameter, tray efficiency and flooding are calculated outside Aspen from those')]
for i, (a, b) in enumerate(T, 4):
    ws.cell(i, 1, a).font = f(bold=b is None); ws.cell(i, 1).alignment = Alignment(vertical='top', wrap_text=True)
    if b: ws.cell(i, 2, b).font = f(); ws.cell(i, 2).alignment = Alignment(wrap_text=True, vertical='top')
ws.column_dimensions['A'].width = 32; ws.column_dimensions['B'].width = 110
for w in wb: w.page_setup.orientation = 'landscape'; w.page_setup.fitToWidth = 1; w.page_setup.fitToHeight = 0; w.sheet_properties.pageSetUpPr.fitToPage = True
wb.save(dst); print([ (w.title, w.max_row) for w in wb])
