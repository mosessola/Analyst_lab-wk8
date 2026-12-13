"""
AnalystLab Africa - Week 8 | Track 1 Data Analytics | Tasks 1-5
Manufacturing Line Productivity, Downtime and Operational Efficiency
Run:  python mlp_analysis.py   (needs pandas, numpy, openpyxl)
"""
import pandas as pd, numpy as np, datetime as dt, os

SRC = 'Manufacturing_Line_Productivity.xlsx'
OUT = 'outputs'
os.makedirs(OUT, exist_ok=True)

# ---------------- TASK 1: load, inspect, clean, reshape, join ----------------
lp = pd.read_excel(SRC, 'Line productivity')
pr = pd.read_excel(SRC, 'Products')
fa = pd.read_excel(SRC, 'Downtime factors')
ld = pd.read_excel(SRC, 'Line downtime', header=1)       # row 0 is a "Downtime factor" banner
ld.columns = ['Batch'] + [int(c) for c in ld.columns[1:]]

checks = {
 'Batch rows (Line productivity)': len(lp),
 'Duplicate batch IDs': int(lp.Batch.duplicated().sum()),
 'Missing values in Line productivity': int(lp.isna().sum().sum()),
 'Batches in Line downtime': len(ld),
 'Batch IDs match across both tables': set(lp.Batch) == set(ld.Batch),
 'Products in fact table not in Products': sorted(set(lp.Product) - set(pr.Product)),
 'Factor IDs in downtime columns not in Downtime factors': sorted(set(ld.columns[1:]) - set(fa.Factor)),
 'Zero or negative downtime entries': int(((ld.iloc[:, 1:] <= 0).sum()).sum()),
 'Blank downtime cells (assumed = no downtime)': int(ld.iloc[:, 1:].isna().sum().sum()),
 'Batches with no downtime recorded at all': ld.loc[ld.iloc[:, 1:].isna().all(axis=1), 'Batch'].tolist(),
 'End Time stored as datetime (1900 placeholder date)': int(sum(isinstance(x, dt.datetime) for x in lp['End Time'])),
}

def to_time(x):
    return x.time() if isinstance(x, dt.datetime) else x
lp['Start Time'] = lp['Start Time'].map(to_time)
lp['End Time'] = lp['End Time'].map(to_time)
mins = lambda t: t.hour * 60 + t.minute
lp['Start Min'] = lp['Start Time'].map(mins)
lp['End Min'] = lp['End Time'].map(mins)
lp['Crosses Midnight'] = lp['End Min'] < lp['Start Min']
lp['Actual Duration (min)'] = (lp['End Min'] - lp['Start Min']) % 1440     # handles midnight crossing

# long format downtime: one row per batch & factor (blanks dropped = no downtime recorded)
dl = ld.melt(id_vars='Batch', var_name='Factor', value_name='Downtime (min)').dropna()
dl['Factor'] = dl['Factor'].astype(int)
dl = dl.merge(fa, on='Factor', how='left')
dl = dl.merge(lp[['Batch', 'Date', 'Product', 'Operator']], on='Batch', how='left')
dl = dl.merge(pr[['Product', 'Flavor', 'Size']], on='Product', how='left')
dl = dl.rename(columns={'Description': 'Downtime Factor'})
dl['Operator-Related'] = dl['Operator Error']
dl = dl.drop(columns='Operator Error').sort_values(['Batch', 'Factor']).reset_index(drop=True)

# batch-level table
tot = dl.groupby('Batch')['Downtime (min)'].sum().rename('Recorded Downtime (min)')
opd = dl[dl['Operator-Related'] == 'Yes'].groupby('Batch')['Downtime (min)'].sum().rename('Operator-Related Downtime (min)')
nf = dl.groupby('Batch')['Factor'].count().rename('Downtime Events')
b = (lp.merge(pr, on='Product', how='left')
       .merge(tot, on='Batch', how='left').merge(opd, on='Batch', how='left').merge(nf, on='Batch', how='left'))
for c in ['Recorded Downtime (min)', 'Operator-Related Downtime (min)', 'Downtime Events']:
    b[c] = b[c].fillna(0)
b = b.rename(columns={'Min batch time': 'Minimum Batch Time (min)'})
b['Excess Time (min)'] = b['Actual Duration (min)'] - b['Minimum Batch Time (min)']
b['Excess %'] = b['Excess Time (min)'] / b['Minimum Batch Time (min)']
b['Batch Efficiency %'] = b['Minimum Batch Time (min)'] / b['Actual Duration (min)'] * 100
b['Excess - Recorded Downtime (min)'] = b['Excess Time (min)'] - b['Recorded Downtime (min)']
b['Start Time'] = b['Start Time'].astype(str); b['End Time'] = b['End Time'].astype(str)
b = b.drop(columns=['Start Min', 'End Min'])

# ---------------- TASK 2: efficiency ----------------
def eff(g):
    return pd.Series({
        'Batches': len(g),
        'Total Actual (min)': g['Actual Duration (min)'].sum(),
        'Total Standard (min)': g['Minimum Batch Time (min)'].sum(),
        'Total Excess (min)': g['Excess Time (min)'].sum(),
        'Avg Actual (min)': g['Actual Duration (min)'].mean(),
        'Avg Excess (min)': g['Excess Time (min)'].mean(),
        'Median Excess (min)': g['Excess Time (min)'].median(),
        'Efficiency %': g['Minimum Batch Time (min)'].sum() / g['Actual Duration (min)'].sum() * 100,
        'Total Recorded Downtime (min)': g['Recorded Downtime (min)'].sum(),
        'Operator-Related Downtime (min)': g['Operator-Related Downtime (min)'].sum(),
    })
overall = eff(b).to_frame('Value')
by_product = b.groupby('Product').apply(eff, include_groups=False).reset_index()
by_operator = b.groupby('Operator').apply(eff, include_groups=False).reset_index()
by_op_prod = b.groupby(['Operator', 'Product']).apply(eff, include_groups=False).reset_index()

# flag batches that ran long: excess more than 1 SD above the mean excess
thr = b['Excess Time (min)'].mean() + b['Excess Time (min)'].std()
b['Long-Running Flag'] = np.where(b['Excess Time (min)'] > thr, 'Yes', 'No')
long_batches = b[b['Long-Running Flag'] == 'Yes'].sort_values('Excess Time (min)', ascending=False)

# ---------------- TASK 3: downtime ----------------
T = dl['Downtime (min)'].sum()
by_factor = (dl.groupby(['Factor', 'Downtime Factor', 'Operator-Related'])['Downtime (min)']
               .agg(['sum', 'count', 'mean']).reset_index()
               .rename(columns={'sum': 'Total Downtime (min)', 'count': 'Occurrences', 'mean': 'Avg per Occurrence (min)'}))
by_factor['% of Total Downtime'] = by_factor['Total Downtime (min)'] / T * 100
by_factor['% of Batches Affected'] = by_factor['Occurrences'] / len(b) * 100
by_factor = by_factor.sort_values('Total Downtime (min)', ascending=False).reset_index(drop=True)
by_factor['Cumulative %'] = by_factor['% of Total Downtime'].cumsum()
oe = dl.groupby('Operator-Related')['Downtime (min)'].agg(['sum', 'count']).reset_index()
oe['% of Total'] = oe['sum'] / T * 100
oe.columns = ['Operator-Related', 'Total Downtime (min)', 'Occurrences', '% of Total']
fac_x_prod = dl.pivot_table(index='Downtime Factor', columns='Product', values='Downtime (min)', aggfunc='sum', fill_value=0, margins=True, margins_name='Total')
fac_x_op = dl.pivot_table(index='Downtime Factor', columns='Operator', values='Downtime (min)', aggfunc='sum', fill_value=0, margins=True, margins_name='Total')
cnt_x_op = dl.pivot_table(index='Downtime Factor', columns='Operator', values='Batch', aggfunc='count', fill_value=0, margins=True, margins_name='Total')
cnt_x_prod = dl.pivot_table(index='Downtime Factor', columns='Product', values='Batch', aggfunc='count', fill_value=0, margins=True, margins_name='Total')

# ---------------- TASK 4: operators ----------------
op = by_operator.copy()
op['Downtime per Batch (min)'] = op['Total Recorded Downtime (min)'] / op['Batches']
op['Operator-Related per Batch (min)'] = op['Operator-Related Downtime (min)'] / op['Batches']
op['Operator-Related Share %'] = op['Operator-Related Downtime (min)'] / op['Total Recorded Downtime (min)'] * 100
mix = b.groupby(['Operator', 'Product']).size().unstack(fill_value=0)
oe_cat = dl[dl['Operator-Related'] == 'Yes'].pivot_table(index='Downtime Factor', columns='Operator', values='Downtime (min)', aggfunc='sum', fill_value=0, margins=True, margins_name='Total')
oe_cnt = dl[dl['Operator-Related'] == 'Yes'].pivot_table(index='Downtime Factor', columns='Operator', values='Batch', aggfunc='count', fill_value=0, margins=True, margins_name='Total')
# product-adjusted view: excess relative to minimum (%), so 2 L batches are not compared raw
op['Avg Excess % of Minimum'] = b.groupby('Operator')['Excess %'].mean().reindex(op['Operator']).values * 100

# ---------------- TASK 5: products ----------------
pp = by_product.merge(pr, on='Product')
pp['Excess % of Standard'] = pp['Total Excess (min)'] / pp['Total Standard (min)'] * 100
pp['Downtime per Batch (min)'] = pp['Total Recorded Downtime (min)'] / pp['Batches']
pp['Avg Excess % per Batch'] = b.groupby('Product')['Excess %'].mean().reindex(pp['Product']).values * 100

# ---------------- reconciliation: excess vs recorded downtime ----------------
rec = pd.DataFrame({
 'Metric': ['Total excess time (min)', 'Total recorded downtime (min)', 'Difference (excess - recorded)',
            'Batches where excess = recorded', 'Batches where recorded > excess', 'Batches where excess > recorded',
            'Correlation (excess vs recorded downtime)'],
 'Value': [b['Excess Time (min)'].sum(), b['Recorded Downtime (min)'].sum(),
           b['Excess Time (min)'].sum() - b['Recorded Downtime (min)'].sum(),
           int((b['Excess - Recorded Downtime (min)'] == 0).sum()), int((b['Excess - Recorded Downtime (min)'] < 0).sum()),
           int((b['Excess - Recorded Downtime (min)'] > 0).sum()),
           round(b['Excess Time (min)'].corr(b['Recorded Downtime (min)']), 3)]})

if __name__ == '__main__':
    pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
    for k, v in checks.items(): print(k, ':', v)
    print(overall.round(2)); print(by_product.round(2)); print(by_operator.round(2)); print(by_op_prod.round(1))
    print('thr', thr); print(long_batches[['Batch','Product','Operator','Actual Duration (min)','Minimum Batch Time (min)','Excess Time (min)','Excess %','Recorded Downtime (min)']].round(2))
    print(by_factor.round(1)); print(oe.round(1)); print(op.round(2)); print(mix); print(oe_cat); print(oe_cnt); print(pp.round(1))
    print(fac_x_prod); print(fac_x_op); print(rec)
    print(b[['Batch','Actual Duration (min)','Excess Time (min)','Recorded Downtime (min)','Excess - Recorded Downtime (min)']].to_string())


# ---------------- export ----------------
def export():
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    prep = pd.DataFrame({'Check': list(checks.keys()), 'Result': [str(v) for v in checks.values()]})
    notes = pd.DataFrame({'Data preparation step': [
        '1. Loaded the four sheets. Line downtime has a "Downtime factor" banner in row 1, so the header was read from row 2.',
        '2. Line downtime is wide (factor IDs 1-12 as columns). Unpivoted to one row per Batch and Factor.',
        '3. Blank downtime cells (395 of 456) are treated as NO downtime recorded for that factor. Assumption, not confirmed by source. Blank rows were dropped in the long table.',
        '4. Batches 422116, 422132 and 422136 have no downtime in any factor. They are kept in the batch table with 0 downtime and are exactly at minimum batch time.',
        '5. Batch 422148 ends after midnight. Its End Time is stored with a 1900-01-01 placeholder date. Duration uses (End - Start) mod 1440 minutes, giving 130 min.',
        '6. Joins: Line productivity -> Products on Product; Line downtime (long) -> Downtime factors on Factor; downtime -> batches on Batch. All keys matched, no orphan IDs.',
        '7. Efficiency % = total standard time / total actual time x 100 (numerator and denominator as specified in the brief).',
        '8. Long-running batches: excess time greater than mean excess + 1 standard deviation (about 59.7 min).',
        '9. Recorded downtime is NOT added to actual duration: elapsed time already includes it (see Reconciliation).']})
    sheets = [
      ('Data Prep Checks', prep), ('Prep Notes', notes), ('Clean Batches', b), ('Downtime Long', dl),
      ('Overall', overall.reset_index().rename(columns={'index': 'Metric'})), ('Eff by Product', by_product),
      ('Eff by Operator', by_operator), ('Eff by Op x Product', by_op_prod), ('Long-Running Batches', long_batches),
      ('Reconciliation', rec), ('Downtime by Factor', by_factor), ('Operator-Related vs Not', oe),
      ('Factor x Product (min)', fac_x_prod.reset_index()), ('Factor x Product (n)', cnt_x_prod.reset_index()),
      ('Factor x Operator (min)', fac_x_op.reset_index()), ('Factor x Operator (n)', cnt_x_op.reset_index()),
      ('Operator Scorecard', op), ('Operator Product Mix', mix.reset_index()),
      ('Op Error Mins', oe_cat.reset_index()), ('Op Error Counts', oe_cnt.reset_index()), ('Product Scorecard', pp)]
    path = f'{OUT}/MLP_Cleaned_and_Analysis.xlsx'
    with pd.ExcelWriter(path, engine='openpyxl') as w:
        for name, d in sheets:
            d.to_excel(w, sheet_name=name, index=False)
            ws = w.sheets[name]
            for c in ws[1]:
                c.font = Font(name='Arial', bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='1F4E79')
                c.alignment = Alignment(wrap_text=True, vertical='center')
            for row in ws.iter_rows(min_row=2):
                for c in row:
                    c.font = Font(name='Arial', size=10)
                    if isinstance(c.value, float): c.number_format = '0.0' if abs(c.value) < 1e6 else '0'
                    if c.column_letter and hasattr(c.value, 'year'): c.number_format = 'yyyy-mm-dd'
            for i, col in enumerate(ws.columns, 1):
                m = max(len(str(c.value)) if c.value is not None else 0 for c in col)
                ws.column_dimensions[get_column_letter(i)].width = min(max(12, m + 2), 90 if name == 'Prep Notes' else 40)
            ws.freeze_panes = 'A2'
    b.to_csv(f'{OUT}/clean_batches.csv', index=False)
    dl.to_csv(f'{OUT}/downtime_long.csv', index=False)
    by_factor.to_csv(f'{OUT}/downtime_by_factor.csv', index=False)
    print('exported', path)

if __name__ == '__main__':
    export()
