import nbformat as nbf
nb = nbf.v4.new_notebook(); C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md("""
# 외국인 관광객 2천만 시대, 누가 언제 왔나
출입국관광통계(국적 × 연령대 × 월, 2010년 1월~2026년 10월)로 방한 외래관광객의 성장과 구성 변화를 시각화합니다.

**순서**: 데이터 불러오기 → 검증 → 가설 1~4(성장·국적·계절) → 연령대 분석(가설 5~6) → 결론
""")
code("""
import json, numpy as np, pandas as pd, matplotlib.pyplot as plt, matplotlib as mpl
from matplotlib import font_manager as fm
from scipy import stats
mpl.rcParams.update({'font.family': 'NanumBarunGothic', 'axes.unicode_minus': False, 'figure.dpi': 110,
    'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': '#c2c2c2', 'axes.labelcolor': '#666666',
    'xtick.color': '#666666', 'ytick.color': '#666666', 'axes.grid': True, 'grid.color': '#e7e7e7', 'grid.linewidth': .8,
    'axes.axisbelow': True, 'axes.titlesize': 13, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left', 'legend.frameon': False})
INK, INK2, GRAY = '#191919', '#666666', '#b9b9b9'
# 항목별 색 고정 (모든 차트에서 같은 국적 = 같은 색)
COL = {'중국': '#257de0', '일본': '#f47230', '대만': '#00b894', '미국': '#f2a600', '동남아 6개국': '#ee7fac', '기타': '#d4d4d4'}
SEA = ['태국', '베트남', '필리핀', '말레이시아', '싱가포르', '인도네시아']
AGES = ['0~10', '11~20', '21~30', '31~40', '41~50', '51~60', '61~70', '71~']
AGE_LB = dict(zip(AGES, ['10세 이하', '10대', '20대', '30대', '40대', '50대', '60대', '70대 이상']))
FIG = '../figures/' if __import__('os').path.exists('../figures') else 'figures/'
DATA = FIG.replace('figures/', 'data/'); OUT = FIG.replace('figures/', 'portfolio_data/')
ST = {}
def save(fig, name): fig.savefig(FIG + name, dpi=160, bbox_inches='tight', facecolor='white')
""")
md("""
## 1. 데이터 불러오기
- 출처: 한국문화관광연구원 관광지식정보시스템(know.tour.go.kr) 입국관광통계, 원자료는 법무부 출입국 기록
- `collect_know_tour.py`로 '연령별 국적별 입국'과 '성별 국적별 입국' 통계표를 월 단위로 수집
- 연령 구간이 0~10, 11~20, …, 71세 이상으로 나뉘어 있어 **'10대'는 11~20세, '20대'는 21~30세**를 뜻합니다
- 승무원은 연령이 기록되지 않아 따로 집계되며, 공식 총계(소계)에는 포함됩니다
""")
code("""
def load(path):
    d = pd.read_csv(path, dtype={'ym': str})
    d['nat'] = d.nat.str.replace(' ', ''); d['gb'] = d.gb.fillna('합계').str.replace(' ', '')
    d['y'] = d.ym.str[:4].astype(int); d['m'] = d.ym.str[4:].astype(int)
    return d
d = load(DATA + 'entry_age_nationality.csv'); g = load(DATA + 'entry_gender_nationality.csv')
# nat_cd 1 = 대륙 소계 행, 997 = 대륙별 '기타'·미상 → 국가 단위 분석에서 제외
country = d[~d.nat_cd.isin([1, 997]) & (d.nat != '교포')]
total_m = d[d.nat == '전체'].set_index('ym').n.sort_index()
print(d.shape, '국가 수', country.nat.nunique(), '기간', total_m.index.min(), '~', total_m.index.max())
d.head()
""")
md("## 2. 검증: 공식 발표 수치와 일치하는가")
code("""
annual = d[d.nat == '전체'].groupby('y').n.sum()
ytd = d[(d.nat == '전체') & (d.m <= 10)].groupby('y').n.sum()   # 1~10월 (2026년과 같은 기간 비교용)
check = pd.DataFrame({'연간': annual, '1~10월': ytd})
# 대륙 소계의 합 = 전체, 연령대 합 + 승무원 = 소계 인지 확인
cont = d[(d.nat_cd == 1) & (d.nat != '전체')]
assert (cont[cont.gb == '소계'].groupby('ym').n.sum() == total_m).all()
age_sum = cont[cont.gb.isin(AGES + ['승무원'])].groupby('ym').n.sum()
assert (age_sum == total_m).all()
check.style.format('{:,.0f}')
""")
md("2019년 1,750만 명, 2024년 1,637만 명, 2025년 1,894만 명으로 문화체육관광부·한국관광공사 발표와 같습니다. 2026년은 10월까지 1,927만 명으로 이미 2025년 연간 기록을 넘었습니다.")

md("""
## 3. 가설 1. 2019년 최고치를 넘어선 구조적 성장이다
**검증 방법**: (1) 2026년과 2019년의 같은 기간(1~10월) 비교, (2) 2025~2026년 각 달이 2019년 같은 달을 넘었는지, (3) 코로나 전 성장 추세(2010~2019년 연평균 증가율)를 이어갔을 때와 비교
""")
code("""
roll = total_m.rolling(12).sum()
ST['ytd_2019'], ST['ytd_2026'] = int(ytd[2019]), int(ytd[2026])
ST['ytd_growth'] = ytd[2026] / ytd[2019] - 1
ST['annual_2019'], ST['annual_2025'] = int(annual[2019]), int(annual[2025])
ST['roll_last'] = int(roll.iloc[-1])
mt = d[d.nat == '전체'].pivot_table(index='y', columns='m', values='n')
beat = (mt.loc[[2025, 2026]] > mt.loc[2019]).sum(axis=1)
ST['months_beat_2025'], ST['months_beat_2026'] = int(beat[2025]), int(beat[2026])
cagr = (ytd[2019] / ytd[2010]) ** (1 / 9) - 1
trend_2026 = ytd[2019] * (1 + cagr) ** 7
ST['cagr_1019'], ST['trend_2026'] = cagr, int(trend_2026)
first20 = roll[roll >= 2e7].index.min()
ST['first_roll_20m'] = first20
print(f"1~10월: 2019 {ytd[2019]:,} → 2026 {ytd[2026]:,} ({ST['ytd_growth']:+.1%})")
print('2019년 같은 달을 넘은 달 수: 2025년', beat[2025], '/ 12, 2026년', beat[2026], '/ 10')
print(f'최근 12개월 누적: {roll.iloc[-1]:,.0f} (처음 2천만 넘은 달: {first20})')
print(f'코로나 전 추세(연 {cagr:.1%})를 이어갔다면 2026년 1~10월 {trend_2026:,.0f}명')
""")
code("""
fig, ax = plt.subplots(figsize=(10, 4.4))
x = pd.to_datetime(roll.index, format='%Y%m')
ax.plot(x, roll / 1e4, color=COL['중국'], lw=2)
ax.axhline(2000, color=INK2, lw=1, ls=(0, (4, 3)))
ax.text(x[13], 2030, '2천만 명', color=INK2, fontsize=9)
pk = roll.loc['201901':'201912'].idxmax()
ax.scatter(pd.to_datetime(pk, format='%Y%m'), roll[pk] / 1e4, s=40, color=INK2, zorder=3, edgecolor='white', lw=1.5)
ax.annotate(f"코로나 전 최고 {roll[pk]/1e4:,.0f}만", (pd.to_datetime(pk, format='%Y%m'), roll[pk] / 1e4), xytext=(-130, 10), textcoords='offset points', fontsize=9, color=INK)
ax.scatter(x[-1], roll.iloc[-1] / 1e4, s=50, color=COL['중국'], zorder=3, edgecolor='white', lw=1.5)
ax.annotate(f"{roll.iloc[-1]/1e4:,.0f}만\\n(2025.11~2026.10)", (x[-1], roll.iloc[-1] / 1e4), xytext=(-118, -4), textcoords='offset points', fontsize=9, color=INK, fontweight='bold')
ax.axvspan(pd.Timestamp('2020-02-01'), pd.Timestamp('2022-10-01'), color='#f3f3f3', zorder=0)
ax.text(pd.Timestamp('2020-03-01'), 200, '코로나19\\n입국 제한', fontsize=8.5, color=INK2)
ax.text(pd.Timestamp('2017-06-01'), 1060, '사드 갈등\\n(중국 단체관광 중단)', fontsize=8.5, color=INK2)
ax.set_ylim(0, 2400); ax.set_ylabel('최근 12개월 누적 방한객 (만 명)')
ax.set_title('최근 12개월 누적 방한객이 처음으로 2천만 명을 넘었다')
save(fig, 'fig1_trend.png'); plt.show()
""")
md(f"""
**결과: 채택.** 2026년 1~10월 방한객은 2019년 같은 기간보다 32% 많고, 2025년 하반기부터 대부분의 달이 2019년 같은 달 기록을 넘었습니다. 최근 12개월 누적은 2026년 4월에 처음 2천만 명을 넘었고, 10월 기준 2,238만 명입니다.
다만 코로나 전 추세(2010~2019년 연평균 7.9% 증가)를 그대로 이어갔다면 2026년 1~10월은 약 2,500만 명이었을 것으로, **최고 기록은 넘었지만 코로나로 잃은 성장 경로를 다 되찾은 것은 아닙니다.** (2010~2019년은 중국 단체관광 급증기라 추세가 높게 잡힌 점도 감안해야 합니다.)
""")

md("""
## 4. 가설 2. 특정 국가 의존이 줄고 국적이 다변화됐다
**검증 방법**: 연도별 국가 점유율로 **유효 국가 수**(1 ÷ 점유율 제곱합, 허핀달 지수의 역수)를 계산. 모든 방문객이 N개국에서 똑같이 온다면 값이 N이 되므로, 값이 클수록 고르게 분산된 것입니다.
""")
code("""
cy = country[country.gb == '소계'].pivot_table(index='y', columns='nat', values='n', aggfunc='sum')
share = cy.div(annual, axis=0)
eff_n = 1 / (share ** 2).sum(axis=1)
grp = pd.DataFrame({k: share[k] for k in ['중국', '일본', '대만', '미국']})
grp['동남아 6개국'] = share[SEA].sum(axis=1); grp['기타'] = 1 - grp.sum(axis=1)
ST.update(cn_share_2016=share.loc[2016, '중국'], cn_share_2019=share.loc[2019, '중국'], cn_share_2026=share.loc[2026, '중국'],
          effn_2016=eff_n[2016], effn_2019=eff_n[2019], effn_2023=eff_n[2023], effn_2026=eff_n[2026])
pd.DataFrame({'중국 점유율': share['중국'], '유효 국가 수': eff_n}).round(3).T
""")
code("""
fig, ax = plt.subplots(figsize=(10, 4.6))
yrs = grp.index.values; bottom = np.zeros(len(yrs))
for k in grp.columns:
    ax.bar(yrs, grp[k] * 100, bottom=bottom, color=COL[k], width=.82, edgecolor='white', lw=1, label=k)
    bottom += grp[k].values * 100
for k, yv in [('중국', 2016), ('중국', 2026), ('대만', 2026)]:
    pass
ax.set_ylim(0, 100); ax.set_xticks(yrs); ax.set_xticklabels([str(v)[2:] if v % 2 else str(v) for v in yrs], fontsize=8.5)
ax.set_ylabel('국적별 비중 (%)'); ax.grid(axis='x', visible=False)
ax.legend(ncol=6, loc='upper left', bbox_to_anchor=(0, -0.08), fontsize=9)
ax.text(2016, 47.5, f"{share.loc[2016,'중국']:.0%}", ha='center', color='white', fontsize=8.5, fontweight='bold')
ax.text(2026, 32.5, f"{share.loc[2026,'중국']:.0%}", ha='center', color='white', fontsize=8.5, fontweight='bold')
ax.set_title('중국 비중은 2016년 정점 아래지만 다시 커지는 중')
save(fig, 'fig2_mix.png'); plt.show()
""")
md("""
**결과: 부분 채택.** 유효 국가 수는 2016년 4.1개국(중국 47%), 2019년 5.9개국에서 2026년 6.5개국으로 늘어 사드 이전보다 분산됐고, 대만 비중(2016년 4.8%→2026년 10.7%)이 두 배 넘게 커졌습니다. 하지만 2023년 9.7개국을 고점으로 다시 줄고 있고, 중국 비중도 2023년 18%에서 2026년 31%로 회복 중입니다. 2025년 9월 중국 단체관광객 무비자 입국 시행 이후 이 흐름이 더 뚜렷해졌습니다.
""")

md("""
## 5. 가설 3. 성장은 일본·대만·미국·동남아가 이끌었다
**검증 방법**: 2026년 1~10월 방한객이 많은 상위 20개국의 **2019년 같은 기간 대비 비율**과, 2019→2026 증가분 중 각국이 차지하는 **기여도**를 계산. 개별·단체 관광 구분은 통계에 없어 국적 단위로 검증합니다.
""")
code("""
c10 = country[(country.gb == '소계') & (country.m <= 10)].pivot_table(index='nat', columns='y', values='n', aggfunc='sum')
top = c10[2026].sort_values(ascending=False).head(20).index
rec = pd.DataFrame({'2019': c10.loc[top, 2019], '2026': c10.loc[top, 2026]})
rec['비율'] = rec['2026'] / rec['2019']
inc = ytd[2026] - ytd[2019]
rec['기여도'] = (rec['2026'] - rec['2019']) / inc
rec = rec.sort_values('비율')
for k in ['중국', '일본', '대만', '미국', '태국']: ST[f'rec_{k}'] = rec.loc[k, '비율']
for k in ['중국', '일본', '대만', '미국']: ST[f'contrib_{k}'] = rec.loc[k, '기여도']
sea = c10.loc[SEA, [2019, 2026]].sum(); ST['rec_sea'] = sea[2026] / sea[2019]
rec.sort_values('기여도', ascending=False).style.format({'2019': '{:,.0f}', '2026': '{:,.0f}', '비율': '{:.2f}', '기여도': '{:.1%}'})
""")
code("""
def gcol(n): return COL.get(n, COL['동남아 6개국'] if n in SEA else GRAY)
fig, ax = plt.subplots(figsize=(8.5, 6.4))
yy = np.arange(len(rec))
ax.barh(yy, (rec['비율'] - 1) * 100, color=[gcol(n) for n in rec.index], height=.68)
ax.axvline(0, color='#c2c2c2', lw=1)
ax.set_yticks(yy); ax.set_yticklabels(rec.index, fontsize=9.5)
for i, (n, r) in enumerate(rec.iterrows()):
    v = (r['비율'] - 1) * 100
    ax.text(v + (2 if v >= 0 else -2), i, f"{v:+.0f}%", va='center', ha='left' if v >= 0 else 'right', fontsize=8.5, color=INK)
ax.set_xlabel('2019년 1~10월 대비 2026년 1~10월 증감률 (%)'); ax.grid(axis='y', visible=False)
ax.set_xlim(-50, 112)
ax.set_title('대만·싱가포르·서구권이 크게 늘고, 태국·말레이시아는 줄었다')
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=COL[k]) for k in ['중국', '일본', '대만', '미국', '동남아 6개국']] + [Patch(color=GRAY)],
          labels=['중국', '일본', '대만', '미국', '동남아 6개국', '기타 국가'], loc='lower right', fontsize=8.5)
save(fig, 'fig3_recovery.png'); plt.show()
""")
md("""
**결과: 부분 채택.** 대만(+93%)과 미국(+58%)은 크게 늘었고, 증가분 468만 명 가운데 중국 23%, 일본 16%, 대만 21%, 미국 11%를 차지했습니다. 대만 한 나라가 중국과 맞먹는 몫을 더했다는 점이 눈에 띕니다. 반면 동남아는 나라별로 엇갈렸습니다. 싱가포르(+83%)·인도네시아(+69%)는 늘었지만 태국(−35%)과 말레이시아(−10%)는 2019년보다 적어, 동남아 6개국 합계는 +15%로 전체 증가율(+32%)의 절반에 그쳤습니다. 태국은 전자여행허가(K-ETA) 입국 거절 논란 이후 감소가 이어진 시기와 겹칩니다.
""")

md("""
## 6. 가설 4. 계절 편차가 줄어 비수기가 사라지고 있다
**검증 방법**: 연×월 히트맵으로 패턴을 보고, 연도마다 **가장 많은 달 ÷ 가장 적은 달** 비율과 **월별 변동계수**(표준편차 ÷ 평균)를 2010~2019년과 2024~2025년으로 나눠 비교. 코로나 기간(2020~2023)은 제외합니다.
""")
code("""
pt = (mt.max(axis=1) / mt.min(axis=1)); cv = mt.std(axis=1) / mt.mean(axis=1)
pre, post = list(range(2010, 2020)), [2024, 2025]
ST.update(pt_pre=pt[pre].mean(), pt_post=pt[post].mean(), cv_pre=cv[pre].mean(), cv_post=cv[post].mean())
# 2024~2025가 2010~2019의 분포 안에 있는지 (순위)
print(pd.DataFrame({'최대/최소': pt, '변동계수': cv}).loc[pre + post].round(2).T)
print(f"최대/최소 평균: 코로나 전 {pt[pre].mean():.2f} vs 최근 {pt[post].mean():.2f}")
print(f"변동계수 평균: 코로나 전 {cv[pre].mean():.3f} vs 최근 {cv[post].mean():.3f}")
""")
code("""
fig, ax = plt.subplots(figsize=(9, 6))
H = (mt / 1e4)
im = ax.imshow(H.values, aspect='auto', cmap=mpl.colors.LinearSegmentedColormap.from_list('b', ['#f5f9fe', '#cce3fd', '#84b9f3', '#338ced', '#1b64be', '#0e3d7e']))
ax.set_xticks(range(12)); ax.set_xticklabels([f'{m}월' for m in range(1, 13)], fontsize=9)
ax.set_yticks(range(len(H))); ax.set_yticklabels(H.index, fontsize=9); ax.grid(False)
for i in range(H.shape[0]):
    for j in range(H.shape[1]):
        v = H.values[i, j]
        if not np.isnan(v): ax.text(j, i, f'{v:.0f}', ha='center', va='center', fontsize=7.2, color='white' if v > 120 else INK)
for s in ax.spines.values(): s.set_visible(False)
cb = fig.colorbar(im, ax=ax, shrink=.6, pad=.02); cb.set_label('월 방한객 (만 명)', color=INK2); cb.outline.set_visible(False)
ax.set_title('3월부터 10월까지 성수기, 1~2월 비수기 패턴은 그대로다')
save(fig, 'fig4_heatmap.png'); plt.show()
""")
md("""
**결과: 기각.** 가장 많은 달과 적은 달의 차이는 코로나 전 평균 1.64배, 2024~2025년 평균 1.72배로 오히려 약간 컸습니다. 히트맵에서도 1~2월이 가장 적고 여름과 가을이 많은 패턴이 그대로입니다. 전체 규모는 커졌지만 비수기 문제는 남아 있습니다.
""")

md("""
## 7. 국적 순위의 변화 (범프 차트)
2019~2026년 상위 국가의 순위를 연결해, 중국·일본 양강 아래에서 순위가 어떻게 바뀌었는지 봅니다.
""")
code("""
rank = cy.rank(axis=1, ascending=False)
show = ['중국', '일본', '대만', '미국', '홍콩', '필리핀', '베트남', '태국', '싱가포르', '인도네시아', '러시아(연방)', '말레이시아']
fig, ax = plt.subplots(figsize=(10, 5.6))
segs = [list(range(2010, 2020)), list(range(2023, 2027))]   # 코로나 기간(2020~2022)은 순위가 크게 흔들려 끊어서 표시
for n in show:
    c = COL.get(n, GRAY); hl = n in COL
    for yrs in segs:
        r = rank.loc[yrs, n].clip(upper=13)
        ax.plot(yrs, r, color=c, lw=2.4 if hl else 1.2, marker='o', ms=6 if hl else 4, mec='white', mew=1.2, zorder=3 if hl else 2)
    r26 = rank.loc[2026, n]; r10 = rank.loc[2010, n]
    ax.text(2026.3, min(r26, 13), f"{n} {int(r26)}위", va='center', fontsize=9, color=INK if hl else INK2, fontweight='bold' if hl else 'normal')
    if r10 <= 12: ax.text(2009.7, r10, n, va='center', ha='right', fontsize=8.5, color=INK2)
ax.axhspan(12.5, 13.5, color='#f6f6f6', zorder=0); ax.text(2009.7, 13, '12위 밖', va='center', ha='right', fontsize=8.5, color=INK2)
ax.text(2021, 7, '코로나 기간\\n(표시 생략)', ha='center', va='center', fontsize=8.5, color=INK2)
ax.set_ylim(13.6, 0.5); ax.set_yticks(range(1, 13)); xt = list(range(2010, 2020)) + list(range(2023, 2027))
ax.set_xticks(xt); ax.set_xticklabels([str(v)[2:] for v in xt], fontsize=8.5)
ax.set_xlim(2008.2, 2028.6); ax.grid(axis='x', visible=False); ax.set_ylabel('방한객 순위')
for sp in ['left', 'bottom']: ax.spines[sp].set_visible(False)
ax.set_title('상위 5개국 순위는 굳어졌고, 태국은 6위에서 10위로 밀렸다')
save(fig, 'fig5_bump.png'); plt.show()
""")

md("""
## 8. 연령대 분석
### 가설 5. 2030세대가 성장을 이끌었다
### 가설 6. 10대 방문객 비중이 커졌다
**검증 방법**: 승무원을 뺀 연령대별 방한객을 2019년과 2026년 1~10월로 비교. 증가 배율, 증가분 기여도, 비중 변화를 보고 카이제곱 검정으로 구성 변화를 확인합니다. 표본이 수천만 명이라 아주 작은 차이도 유의하게 나오므로, 판단은 **비중 변화의 크기(%p)**로 합니다.
""")
code("""
ac = cont[(cont.m <= 10) & cont.gb.isin(AGES)].pivot_table(index='y', columns='gb', values='n', aggfunc='sum')[AGES]
ash = ac.div(ac.sum(axis=1), axis=0)
a19, a26 = ac.loc[2019], ac.loc[2026]
age = pd.DataFrame({'2019': a19, '2026': a26, '배율': a26 / a19, '기여도': (a26 - a19) / (a26 - a19).sum(),
                    '비중19': ash.loc[2019], '비중26': ash.loc[2026]})
age['비중변화(%p)'] = (age['비중26'] - age['비중19']) * 100
age.index = [AGE_LB[a] for a in age.index]
chi2, p, *_ = stats.chi2_contingency(np.vstack([a19.values, a26.values]))
cramer = np.sqrt(chi2 / (a19.sum() + a26.sum()) / 1)
ST.update(age_chi2_p=float(p), age_cramer_v=float(cramer))
for a in AGES: ST[f'age_ratio_{a}'] = float(a26[a] / a19[a]); ST[f'age_sh19_{a}'] = float(ash.loc[2019, a]); ST[f'age_sh26_{a}'] = float(ash.loc[2026, a]); ST[f'age_contrib_{a}'] = float(age.loc[AGE_LB[a], '기여도'])
print(f'카이제곱 p값 {p:.2g}, 크라메르 V {cramer:.3f} (0.1 미만이면 변화 폭이 작은 편)')
age.style.format({'2019': '{:,.0f}', '2026': '{:,.0f}', '배율': '{:.2f}', '기여도': '{:.1%}', '비중19': '{:.1%}', '비중26': '{:.1%}', '비중변화(%p)': '{:+.1f}'})
""")
code("""
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={'width_ratios': [1.1, 1]})
ax = axes[0]; lb = [AGE_LB[a] for a in AGES]; xx = np.arange(len(AGES))
ax.bar(xx - .2, age['2019'] / 1e4, width=.38, color=GRAY, label='2019년 1~10월')
ax.bar(xx + .2, age['2026'] / 1e4, width=.38, color=COL['중국'], label='2026년 1~10월')
ax.set_xticks(xx); ax.set_xticklabels(lb, fontsize=9); ax.grid(axis='x', visible=False); ax.set_ylabel('방한객 (만 명)')
for i, a in enumerate(AGES): ax.text(i + .2, age['2026'].iloc[i] / 1e4 + 8, f"×{age['배율'].iloc[i]:.2f}", ha='center', fontsize=8, color=INK)
ax.legend(fontsize=9, loc='upper right'); ax.set_title('20대가 가장 많고, 증가분도 가장 많이 보탰다', fontsize=12)
ax = axes[1]
dv = age['비중변화(%p)'].values
ax.barh(xx, dv, color=[COL['중국'] if v > 0 else GRAY for v in dv], height=.62)
ax.axvline(0, color='#c2c2c2', lw=1); ax.set_yticks(xx); ax.set_yticklabels(lb, fontsize=9); ax.invert_yaxis(); ax.grid(axis='y', visible=False)
for i, v in enumerate(dv): ax.text(v + (.06 if v >= 0 else -.06), i, f'{v:+.1f}%p', va='center', ha='left' if v >= 0 else 'right', fontsize=8.5)
ax.set_xlim(-2.6, 2.6); ax.set_xlabel('비중 변화 (2019→2026, %p)'); ax.set_title('비중이 가장 커진 연령대는 10대', fontsize=12)
fig.tight_layout(); save(fig, 'fig6_age.png'); plt.show()
""")
md("""
**가설 5 결과: 부분 채택.** 20대는 2026년 방한객의 27.6%로 가장 큰 연령대이고 증가분의 31%를 보태 성장의 가장 큰 축이었습니다. 하지만 20대와 30대를 합친 비중은 2019년 49.5%, 2026년 49.4%로 그대로여서, **2030세대 쏠림이 심해진 것은 아닙니다.** 다른 연령대도 비슷한 속도로 늘었습니다.

**가설 6 결과: 채택.** 10대(11~20세) 비중은 7.1%에서 8.9%로 연령대 중 가장 많이 커졌고(+1.8%p), 인원은 1.65배가 됐습니다. 반대로 50대 비중은 13.4%에서 11.7%로 줄었습니다. 70대 이상도 1.86배로 늘었지만 규모가 작습니다.
""")
md("""
### 누가 10대를 키웠나: 국적 × 연령대
""")
code("""
cc = country[(country.m <= 10) & country.gb.isin(AGES)]
p19 = cc[cc.y == 2019].pivot_table(index='nat', columns='gb', values='n', aggfunc='sum')[AGES]
p26 = cc[cc.y == 2026].pivot_table(index='nat', columns='gb', values='n', aggfunc='sum')[AGES]
teen_inc = (p26['11~20'] - p19['11~20']).sort_values(ascending=False)
ST['teen_inc_total'] = int((a26 - a19)['11~20']); ST['teen_inc_cn'] = int(teen_inc['중국']); ST['teen_inc_cn_share'] = teen_inc['중국'] / (a26 - a19)['11~20']
cn_teen = cc[(cc.nat == '중국')].pivot_table(index='y', columns='gb', values='n', aggfunc='sum')[AGES]
cn_teen_sh = cn_teen['11~20'] / cn_teen.sum(axis=1)
ST['cn_teen_sh_2019'], ST['cn_teen_sh_2026'] = cn_teen_sh[2019], cn_teen_sh[2026]
print(teen_inc.head(8))
TOPN = ['중국', '일본', '대만', '미국', '홍콩', '필리핀', '베트남', '싱가포르', '인도네시아', '태국', '몽골', '프랑스']
prof = p26.loc[TOPN].div(p26.loc[TOPN].sum(axis=1), axis=0) * 100
prof.columns = [AGE_LB[a] for a in AGES]; prof.round(1)
""")
code("""
fig, axes = plt.subplots(1, 2, figsize=(12, 5), gridspec_kw={'width_ratios': [1.35, 1]})
ax = axes[0]
im = ax.imshow(prof.values, aspect='auto', cmap=mpl.colors.LinearSegmentedColormap.from_list('b', ['#f5f9fe', '#cce3fd', '#84b9f3', '#338ced', '#1b64be', '#0e3d7e']), vmin=0, vmax=35)
ax.set_xticks(range(8)); ax.set_xticklabels(prof.columns, fontsize=8.5); ax.set_yticks(range(len(TOPN))); ax.set_yticklabels(TOPN, fontsize=9); ax.grid(False)
for i in range(prof.shape[0]):
    for j in range(8):
        v = prof.values[i, j]; ax.text(j, i, f'{v:.0f}', ha='center', va='center', fontsize=8, color='white' if v > 22 else INK)
for s in ax.spines.values(): s.set_visible(False)
ax.set_title('국적별 연령 구성 (2026년 1~10월, %)', fontsize=12)
ax = axes[1]
yrs = [y for y in range(2010, 2027) if y not in (2020, 2021, 2022)]
for seg in [list(range(2010, 2020)), list(range(2023, 2027))]:
    ax.plot(seg, cn_teen_sh[seg] * 100, color=COL['중국'], lw=2, marker='o', ms=6, mec='white', mew=1.2)
ax.set_xticks(yrs); ax.set_xticklabels([str(y)[2:] for y in yrs], fontsize=8.5); ax.set_ylim(0, 11); ax.set_ylabel('중국 방한객 중 10대 비중 (%)')
ax.annotate(f"{cn_teen_sh[2026]*100:.1f}%", (2026, cn_teen_sh[2026] * 100), xytext=(-34, 6), textcoords='offset points', fontsize=9, fontweight='bold')
ax.annotate(f"{cn_teen_sh[2019]*100:.1f}%", (2019, cn_teen_sh[2019] * 100), xytext=(-10, -16), textcoords='offset points', fontsize=9)
ax.text(2010, .6, '코로나 기간(2020~2022) 제외', fontsize=8, color=INK2)
ax.set_title('중국 방한객 중 10대 비중, 2019년의 2배로', fontsize=12)
fig.tight_layout(); save(fig, 'fig7_age_nat.png'); plt.show()
""")
md("""
10대 증가분 63만 명의 54%가 중국에서 나왔습니다. 중국 방한객 중 10대 비중은 2019년 4.2%에서 2026년 9.3%로 뛰어, 2010년 이후 가장 높습니다. 수학여행·교류 같은 청소년 단체 방문이 늘어난 것으로 보이며, 연령 구성만으로는 방문 목적을 확정할 수 없어 추가 확인이 필요합니다. 일본은 20대 비중(32%)이 가장 높고 50대 이상도 많은 '양봉형', 미국은 연령이 고르게 퍼진 구조, 필리핀·태국은 30대 중심입니다.
""")
md("### 덧붙여 본 성별: 여성 비중")
code("""
gc = g[(g.nat_cd == 1) & (g.nat != '전체') & (g.m <= 10)].pivot_table(index='y', columns='gb', values='n', aggfunc='sum')
fem = gc['여성'] / (gc['남성'] + gc['여성'])
ST['fem_2010'], ST['fem_2019'], ST['fem_2026'] = fem[2010], fem[2019], fem[2026]
gn = g[(g.m <= 10) & g.nat.isin(['중국', '일본', '대만', '미국'])].pivot_table(index=['nat', 'y'], columns='gb', values='n', aggfunc='sum')
femn = (gn['여성'] / (gn['남성'] + gn['여성'])).unstack(0)
fig, ax = plt.subplots(figsize=(9, 3.8))
yrs = [y for y in range(2010, 2027) if y not in (2020, 2021, 2022)]
SEGS = [list(range(2010, 2020)), list(range(2023, 2027))]
LBY = {'중국': 69.6, '일본': 66.6, '대만': 63.6}   # 끝 라벨이 겹치지 않게 위치 조정
for n in ['중국', '일본', '대만', '미국']:
    for seg in SEGS: ax.plot(seg, femn.loc[seg, n] * 100, color=COL[n], lw=2, marker='o', ms=5, mec='white', mew=1)
    ax.text(2026.3, LBY.get(n, femn.loc[2026, n] * 100), f"{n} {femn.loc[2026, n]*100:.0f}%", va='center', fontsize=9)
for seg in SEGS: ax.plot(seg, fem[seg] * 100, color=INK, lw=1.4, ls=(0, (4, 3))); ax.text(2026.3, fem[2026] * 100 - 1.5, f'전체 {fem[2026]*100:.0f}%', va='center', fontsize=9, color=INK)
ax.axhline(50, color='#c2c2c2', lw=1); ax.set_ylim(35, 75); ax.set_xticks(yrs); ax.set_xticklabels([str(y)[2:] for y in yrs], fontsize=8.5)
ax.set_xlim(2009.5, 2028.4); ax.set_ylabel('여성 비중 (%, 승무원 제외)'); ax.grid(axis='x', visible=False)
ax.set_title('방한객 10명 중 6명이 여성, 미국도 절반을 넘었다')
save(fig, 'fig8_gender.png'); plt.show()
print(f"여성 비중: 2010 {fem[2010]:.1%} → 2019 {fem[2019]:.1%} → 2026 {fem[2026]:.1%}")
""")

md("## 9. 웹 페이지·PDF용 집계 저장")
code("""
import os; os.makedirs(OUT, exist_ok=True)
pd.DataFrame({'ym': roll.index, 'monthly': total_m.values, 'rolling12': roll.values}).to_csv(OUT + 'trend_monthly.csv', index=False)
(grp * 100).round(2).rename_axis('year').reset_index().to_csv(OUT + 'mix_share.csv', index=False)
rec.rename_axis('nat').reset_index().to_csv(OUT + 'recovery.csv', index=False)
mt.rename_axis('year').reset_index().to_csv(OUT + 'heatmap.csv', index=False)
rank.loc[2010:, show].rename_axis('year').reset_index().to_csv(OUT + 'rank.csv', index=False)
age.rename_axis('age').reset_index().to_csv(OUT + 'age.csv', index=False)
prof.rename_axis('nat').reset_index().to_csv(OUT + 'age_profile.csv', index=False)
pd.DataFrame({'year': fem.index, '전체': fem.values * 100}).merge((femn * 100).reset_index().rename(columns={'y': 'year'}), on='year').to_csv(OUT + 'female_share.csv', index=False)
json.dump({k: (v.item() if hasattr(v, 'item') else v) for k, v in ST.items()}, open(OUT + 'stats.json', 'w'), ensure_ascii=False, indent=1)
ST
""")
md("""
## 10. 결론
| # | 가설 | 결과 | 근거 |
|---|---|---|---|
| H1 | 2019년 최고치를 넘은 구조적 성장 | ✅ 채택 | 1~10월 +32%, 최근 12개월 누적 첫 2천만 돌파 (코로나 전 추세선에는 아직 못 미침) |
| H2 | 국적 다변화 | 🔶 부분 채택 | 유효 국가 수 4.1(2016)·5.9(2019)→6.5(2026), 하지만 2023년 9.7 이후 다시 중국 쏠림 |
| H3 | 일본·대만·미국·동남아가 성장 견인 | 🔶 부분 채택 | 대만 +93%, 미국 +58%. 동남아는 싱가포르·인니 증가, 태국 −35% |
| H4 | 계절 편차 감소 | ❌ 기각 | 최대/최소 월 비율 1.64배→1.72배 |
| H5 | 2030세대가 성장 주도 | 🔶 부분 채택 | 20대 기여도 31%로 1위, 그러나 2030 비중은 49.5%→49.4%로 그대로 |
| H6 | 10대 비중 증가 | ✅ 채택 | 7.1%→8.9%, 10대 증가분의 54%가 중국 |
""")
nb['cells'] = C
nb.metadata['kernelspec'] = {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'}
nbf.write(nb, 'tourism_20m_analysis.ipynb')
