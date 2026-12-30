"""Overview PNGs: cost against reflux from the Aspen runs, and a sheet of the Aspen screenshots."""
import os, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from PIL import Image
from study import CASES, OUT
R = os.path.join(OUT, '..'); l = pd.read_csv(OUT+'/aspen/long_run.csv'); s = pd.read_csv(OUT+'/aspen/short_run.csv')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#bbb','text.color':'#191919','axes.labelcolor':'#666','xtick.color':'#666','ytick.color':'#666'})
fig, ax = plt.subplots(2, 3, figsize=(12.5, 7))
for a, c in zip(ax.flat, CASES.values()):
    g = l[(l.mixture == c['name']) & (l.P_top_bar == c['P'][c['base']])]; e = s[(s.mixture == c['name']) & (s.R_over_Rmin >= 1.19) & (s.R_over_Rmin < 2.6)]
    b = g.loc[g.TAC_3yr_payback.idxmin()]; u = 1e6 if g.TAC_3yr_payback.max() > 1.2e6 else 1e3
    a.plot(g.R_over_Rmin, g.TAC_3yr_payback/u, '-', color='#257de0', lw=2, label='New column: utilities + capital / 3')
    a.plot(e.R_over_Rmin, e.opex_per_yr/u, '-', color='#f47230', lw=2, label='Existing column: utilities only')
    f = e[e.flood_pct > 100]; a.plot(f.R_over_Rmin, f.opex_per_yr/u, 'x', color='#f47230', ms=8, mew=2, label='Above flooding, cannot run')
    a.plot(b.R_over_Rmin, b.TAC_3yr_payback/u, 'o', color='#257de0', ms=9, mec='white', mew=2)
    a.annotate(f'New column is cheapest at {b.R_over_Rmin:.2f} x Rmin, {int(b.N_stages)} stages', xy=(.03, .06), xycoords='axes fraction', fontsize=9)
    a.set_title(f"{c['name']}, {c['P'][c['base']]:.3g} bar", loc='left', fontsize=10.5, fontweight='bold'); a.set_ylim(0, max(g.TAC_3yr_payback.max(), e.opex_per_yr.max())/u*1.1); a.set_xlim(1, 2.7)
    a.yaxis.set_major_formatter((lambda v, _: f'${v:.1f}M') if u == 1e6 else (lambda v, _: f'${v:.0f}k')); a.grid(axis='y', color='#eee'); a.set_axisbelow(True); a.set_xlabel('Reflux ratio / minimum reflux ratio')
ax[0, 0].set_ylabel('Cost per year'); ax[1, 0].set_ylabel('Cost per year')
h, q = ax[0, 0].get_legend_handles_labels(); fig.legend(h, q, loc='upper right', ncol=3, frameon=False, bbox_to_anchor=(.99, .955))
fig.suptitle('Reflux ratio and yearly cost', x=.012, ha='left', fontsize=14, fontweight='bold'); fig.text(.012, .925, 'Column results: Aspen Plus V15. Costs: published correlations.', color='#666')
fig.tight_layout(rect=(0, 0, 1, .92)); fig.savefig(R+'/reflux_economics.png', dpi=130)
w, h = 760, 402; o = Image.new('RGB', (3*w+40, 6*(h+10)+10), 'white')
for i, k in enumerate(CASES):
    for j, n in enumerate(('flowsheet','Txy','yx')): o.paste(Image.open(f'{R}/screenshots/{k}_{n}.png').convert('RGB').resize((w, h), Image.LANCZOS), (10+j*(w+10), 10+i*(h+10)))
o.save(R+'/aspen_screenshots.png')
