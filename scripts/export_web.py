"""노트북이 만든 집계(portfolio_data/*.csv)를 웹 페이지용 JSON(long 형식)으로 바꾼다."""
import json, pandas as pd, os
P = 'portfolio_data/'; W = P + 'web/'; os.makedirs(W, exist_ok=True)
SEA = ['태국', '베트남', '필리핀', '말레이시아', '싱가포르', '인도네시아']
def dump(name, df): df.to_json(W + name, orient='records', force_ascii=False)
st = json.load(open(P + 'stats.json')); json.dump([st], open(W + 'stats.json', 'w'), ensure_ascii=False)
t = pd.read_csv(P + 'trend_monthly.csv', dtype={'ym': str}); t['month'] = t.ym.str[:4] + '-' + t.ym.str[4:] + '-01'
dump('trend.json', t[['month', 'monthly', 'rolling12']].assign(rolling12=t.rolling12.round(0)))
m = pd.read_csv(P + 'mix_share.csv').melt('year', var_name='group', value_name='share'); dump('mix.json', m)
r = pd.read_csv(P + 'recovery.csv').rename(columns={'2019': 'y2019', '2026': 'y2026', '비율': 'ratio', '기여도': 'contrib'})
r['group'] = r.nat.map(lambda n: n if n in ['중국', '일본', '대만', '미국'] else ('동남아 6개국' if n in SEA else '기타'))
r['change_pct'] = ((r.ratio - 1) * 100).round(1); dump('recovery.json', r)
h = pd.read_csv(P + 'heatmap.csv').melt('year', var_name='month', value_name='n').dropna(); h['month'] = h.month.astype(int); h['n'] = h.n.astype(int)
dump('heatmap.json', h.sort_values(['year', 'month']))
k = pd.read_csv(P + 'rank.csv').melt('year', var_name='nat', value_name='rank'); k['rank'] = k['rank'].astype(int); dump('rank.json', k)
a = pd.read_csv(P + 'age.csv').rename(columns={'2019': 'n2019', '2026': 'n2026', '배율': 'ratio', '기여도': 'contrib', '비중19': 'sh2019', '비중26': 'sh2026', '비중변화(%p)': 'change_pp'})
dump('age.json', a.round(4))
pr = pd.read_csv(P + 'age_profile.csv').melt('nat', var_name='age', value_name='share'); pr['share'] = pr.share.round(1); dump('age_profile.json', pr)
f = pd.read_csv(P + 'female_share.csv').melt('year', var_name='group', value_name='share'); f['share'] = f.share.round(1); dump('female.json', f)
# 중국 10대 비중
d = pd.read_csv('data/entry_age_nationality.csv', dtype={'ym': str}); d['nat'] = d.nat.str.replace(' ', ''); d['gb'] = d.gb.fillna('').str.replace(' ', '')
d['y'] = d.ym.str[:4].astype(int); d['m'] = d.ym.str[4:].astype(int)
ages = ['0~10', '11~20', '21~30', '31~40', '41~50', '51~60', '61~70', '71~']
c = d[(d.nat == '중국') & (d.m <= 10) & d.gb.isin(ages)].pivot_table(index='y', columns='gb', values='n', aggfunc='sum')
ct = pd.DataFrame({'year': c.index, 'teen_share': (c['11~20'] / c.sum(axis=1) * 100).round(2).values, 'teen_n': c['11~20'].values})
dump('cn_teen.json', ct)
print(os.listdir(W))
