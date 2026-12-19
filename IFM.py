import matplotlib.dates as mdates
import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
import pandas as pd

# load csv
df = pd.read_csv('cleaned_mgs_yields_2025_2026.csv')

# normalize date and text columns
df['date'] = pd.to_datetime(df['date'], format='%d/%m/%Y')
df['tenure'] = df['tenure'].astype(str).str.strip().str.lower()

# keep only mgs just in case
mgs = df[df['instrument'].astype(str).str.strip().str.lower() == 'mgs'].copy()

# pivot safely (handles duplicates if any) and sort by date
yields = (
    mgs.pivot_table(index='date', columns='tenure', values='close', aggfunc='last')
    .sort_index()
)

# target dates (snap to nearest available trading date on or before if exact date is absent)
d_start_req = pd.Timestamp('2025-12-01')
d_end_req = pd.Timestamp('2026-11-30')
d_start = yields.index[yields.index <= d_start_req].max()
d_end = yields.index[yields.index <= d_end_req].max()

# slope = 10y - 3y
slope_start = yields.loc[d_start, '10y'] - yields.loc[d_start, '3y']
slope_end = yields.loc[d_end, '10y'] - yields.loc[d_end, '3y']

print(f'Slope ({d_start:%d %b %Y}): {slope_start:.2f}% ({slope_start*100:.0f} bps)')
print(f'Slope ({d_end:%d %b %Y}): {slope_end:.2f}% ({slope_end*100:.0f} bps)')

# single GridSpec layout: full-width KPI row on top, 2 charts below
fig = plt.figure(figsize=(13, 7))
fig.patch.set_facecolor('#f7f9fc')
gs = gridspec.GridSpec(2, 2, height_ratios=[0.22, 1], hspace=0.35, wspace=0.25)

kpi_ax = fig.add_subplot(gs[0, :])
kpi_ax.axis('off')
kpi_text = (
    f'{d_start:%d %b %Y} Slope (10Y - 3Y): {slope_start:.2f}% ({slope_start*100:.0f} bps)     |     '
    f'{d_end:%d %b %Y} Slope (10Y - 3Y): {slope_end:.2f}% ({slope_end*100:.0f} bps)     |     '
    f'Change: {(slope_end - slope_start)*100:+.0f} bps'
)
kpi_ax.text(
    0.5, 0.5, kpi_text,
    ha='center', va='center', fontsize=11.5, fontweight='bold',
    bbox=dict(boxstyle='round,pad=0.6', facecolor='white', edgecolor='#cbd5e1')
)

ax_curve = fig.add_subplot(gs[1, 0])
ax_ts = fig.add_subplot(gs[1, 1])

# 1. yield curve chart
tenures = ['3y', '5y', '7y', '10y']
labels = ['3Y', '5Y', '7Y', '10Y']

y_start = [yields.loc[d_start, t] for t in tenures]
y_end = [yields.loc[d_end, t] for t in tenures]

ax_curve.plot(labels, y_start, marker='o', label=f'{d_start:%d %b %Y}')
ax_curve.plot(labels, y_end, marker='s', label=f'{d_end:%d %b %Y}')
ax_curve.set_title('MGS Yield Curve')
ax_curve.set_xlabel('Tenure')
ax_curve.set_ylabel('Yield (%)')
ax_curve.grid(True, linestyle='--', alpha=0.5)
ax_curve.legend()

# 2. time series chart (3y and 10y)
ts_df = yields.loc[d_start:d_end, ['3y', '10y']].dropna()
ax_ts.plot(ts_df.index, ts_df['3y'], label='3Y MGS')
ax_ts.plot(ts_df.index, ts_df['10y'], label='10Y MGS')
ax_ts.set_title('3Y vs 10Y MGS Yields Over Time')
ax_ts.set_xlabel('Date')
ax_ts.set_ylabel('Yield (%)')
ax_ts.xaxis.set_major_formatter(mdates.DateFormatter('%b %y'))
ax_ts.grid(True, linestyle='--', alpha=0.5)
ax_ts.legend()

fig.suptitle('MGS Yield Dashboard (Dec 2025 - Nov 2026)', fontsize=15, fontweight='bold')
plt.savefig('dashboard_student.png', dpi=150, bbox_inches='tight')
plt.show()
