import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

# load csv
df = pd.read_csv('cleaned_mgs_yields_2025_2026.csv')

# fix date format (dd/mm/yyyy in file)
df['date'] = pd.to_datetime(df['date'], format='%d/%m/%Y')

# keep only mgs just in case
mgs = df[df['instrument'].str.lower() == 'mgs'].copy()

# pivot to get tenures as columns
yields = mgs.pivot(index='date', columns='tenure', values='close')

# target dates
d_start = pd.Timestamp('2025-12-01')
d_end = pd.Timestamp('2026-11-30')

# slope = 10y - 3y
slope_start = yields.loc[d_start, '10y'] - yields.loc[d_start, '3y']
slope_end = yields.loc[d_end, '10y'] - yields.loc[d_end, '3y']

print(f'Slope 1 Dec 2025:  {slope_start:.2f}% ({slope_start*100:.0f} bps)')
print(f'Slope 30 Nov 2026: {slope_end:.2f}% ({slope_end*100:.0f} bps)')

# dashboard layout (2 charts + kpi text on top)
fig, axes = plt.subplots(2, 2, figsize=(13, 7), gridspec_kw={'height_ratios': [0.22, 1]})
fig.patch.set_facecolor('#f7f9fc')

# kpi cards using simple boxes
kpi_ax = fig.add_subplot(3, 1, 1)
kpi_ax.axis('off')
kpi_text = (
    f'1 Dec 2025 Slope (10Y - 3Y): {slope_start:.2f}% ({slope_start*100:.0f} bps)     |     '
    f'30 Nov 2026 Slope (10Y - 3Y): {slope_end:.2f}% ({slope_end*100:.0f} bps)     |     '
    f'Change: {(slope_end - slope_start)*100:+.0f} bps'
)
kpi_ax.text(
    0.5, 0.5, kpi_text,
    ha='center', va='center', fontsize=12, fontweight='bold',
    bbox=dict(boxstyle='round,pad=0.6', facecolor='white', edgecolor='#cbd5e1')
)

# hide the top row of the 2x2 grid so it doesn't overlap
for ax in axes[0]:
    ax.remove()

ax_curve = axes[1, 0]
ax_ts = axes[1, 1]

# 1. yield curve chart
tenures = ['3y', '5y', '7y', '10y']
labels = ['3Y', '5Y', '7Y', '10Y']

y_start = [yields.loc[d_start, t] for t in tenures]
y_end = [yields.loc[d_end, t] for t in tenures]

ax_curve.plot(labels, y_start, marker='o', label='1 Dec 2025')
ax_curve.plot(labels, y_end, marker='s', label='30 Nov 2026')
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
plt.tight_layout(rect=[0, 0, 1, 0.94])
plt.savefig('dashboard_student.png', dpi=150)
plt.show()