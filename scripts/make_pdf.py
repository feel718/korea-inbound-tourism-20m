"""웹 페이지(page/index.html) 본문을 가져와 숫자를 채우고 차트를 PNG로 바꿔 PDF로 만든다."""
import re, json, sys
from weasyprint import HTML
ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
s = open(f'{ROOT}/page/index.html', encoding='utf-8').read()
body = s[s.index('<div class="pf" data-read'):s.index('<script>')]
st = json.load(open(f'{ROOT}/portfolio_data/stats.json'))
pct = lambda v: f"{v*100:.1f}%"; p0 = lambda v: f"{v*100:.0f}%"; f1 = lambda v: f"{v:.1f}"; f2 = lambda v: f"{v:.2f}"
i_ = lambda v: f"{int(round(v)):,}"; man = lambda v: f"{v/1e4:,.0f}"
S = {'s-ytd26': ('ytd_2026', i_), 's-growth': ('ytd_growth', p0), 's-tw': ('rec_대만', f2), 'k-roll': ('roll_last', man),
     'k-growth': ('ytd_growth', lambda v: '+' + pct(v)), 'k-ytd19': ('ytd_2019', man), 'k-teen26': ('age_sh26_11~20', pct), 'k-teen19': ('age_sh19_11~20', pct),
     'k-fem': ('fem_2026', pct), 'k-fem10': ('fem_2010', pct), 'h-growth': ('ytd_growth', pct), 'h-beat': ('months_beat_2025', i_),
     'h-e16': ('effn_2016', f1), 'h-e26': ('effn_2026', f1), 'h-e23': ('effn_2023', f1), 'h-tw': ('rec_대만', f2), 'h-us': ('rec_미국', f2),
     'h-sea': ('rec_sea', f2), 'h-th': ('rec_태국', f2), 'h-pt0': ('pt_pre', f2), 'h-pt1': ('pt_post', f2), 'h-c20': ('age_contrib_21~30', p0),
     'h-t19': ('age_sh19_11~20', pct), 'h-t26': ('age_sh26_11~20', pct), 'h-tcn': ('teen_inc_cn_share', p0), 'h-cv': ('age_cramer_v', lambda v: f"{v:.3f}"),
     'c-t19': ('cn_teen_sh_2019', pct), 'c-t26': ('cn_teen_sh_2026', pct)}
def fill(m):
    k = m.group(2)
    if k not in S: return m.group(0)
    f, fmt = S[k]; return f'<{m.group(1)}{m.group(3)}>{fmt(st[f])}</{m.group(1)}>'
body = re.sub(r'<(span|div)([^>]*?)data-draw="([^"]+)"([^>]*)>—</\1>', lambda m: fill(type('M', (), {'group': lambda self, i: [m.group(0), m.group(1), m.group(3), m.group(2) + m.group(4)][i]})()), body)
assert '>—<' not in body, re.findall(r'data-draw="[^"]+"[^>]*>—', body)[:5]
FIG = {'trend': 'fig1_trend', 'mix': 'fig2_mix', 'recovery': 'fig3_recovery', 'heat': 'fig4_heatmap', 'bump': 'fig5_bump',
       'female': 'fig8_gender'}
for k, f in FIG.items():
    body = re.sub(rf'<div class="pf-chart" data-draw="{k}"[^>]*></div>', f'<img class="pf-img" src="file://{ROOT}/figures/{f}.png">', body)
# 연령대 두 쌍은 matplotlib에서 한 장으로 그렸으므로 첫 카드에 그림, 둘째 카드는 제거
body = re.sub(r'<div class="pf-two">\s*<div class="pf-card pf-chart-card" id="chart-age-n".*?</div>\s*</div>\s*</div>', f'<div class="pf-card pf-chart-card"><h3>20대가 가장 많고 증가분도 가장 많이 보탰지만, 비중이 가장 커진 건 10대</h3><p class="pf-chart-note">연령대별 방한객(만 명)과 비중 변화(%p), 2019년 vs 2026년 1~10월</p><img class="pf-img" src="file://{ROOT}/figures/fig6_age.png"></div>', body, count=1, flags=re.S)
body = re.sub(r'<div class="pf-two">\s*<div class="pf-card pf-chart-card" id="chart-profile".*?</div>\s*</div>\s*</div>', f'<div class="pf-card pf-chart-card"><h3>나라마다 다른 연령 구성, 중국 10대 비중은 2019년의 2배로</h3><p class="pf-chart-note">국적별 연령대 비중(%, 2026년 1~10월)과 중국 방한객 중 10대 비중 추이</p><img class="pf-img" src="file://{ROOT}/figures/fig7_age_nat.png"></div>', body, count=1, flags=re.S)
body = re.sub(r'<div class="pf-legend"[^>]*>.*?</div>\n', '', body)
# PNG에 제목이 들어 있으므로 그림 카드의 h3 제목은 뺀다
body = re.sub(r'(<div class="pf-card pf-chart-card"[^>]*>)\s*<h3>.*?</h3>(\s*<p class="pf-chart-note">.*?</p>\s*<img)', r'\1\2', body, flags=re.S)
body = body.replace('<details>', '<div class="pf-appendix">').replace('</details>', '</div>').replace('<summary>분석에 쓴 방법 풀이</summary>', '<h3>분석에 쓴 방법 풀이</h3>')
assert 'class="pf-chart"' not in body, re.findall(r'class="pf-chart"[^>]*', body)
css = '''
@page { size: A4; margin: 16mm 15mm; @bottom-center { content: counter(page) " / " counter(pages); font-size: 8pt; color: #888; } }
body { font-family: "NanumBarunGothic", sans-serif; color: #191919; font-size: 9.6pt; line-height: 1.6; }
.pf-kicker { font-size: 8.5pt; color: #666; }
.pf-title { font-size: 22pt; line-height: 1.25; margin: 4px 0 8px; font-weight: 700; }
.pf-lede { font-size: 11pt; margin: 0 0 8px; }
.pf-meta { display: flex; flex-wrap: wrap; gap: 4px 16px; font-size: 8.5pt; color: #666; } .pf-meta b { color: #191919; }
h2 { font-size: 13.5pt; margin: 18px 0 6px; border-bottom: 1.5px solid #257de0; padding-bottom: 3px; break-after: avoid; }
h3 { font-size: 10.5pt; margin: 0 0 4px; break-after: avoid; }
.pf-card { border: 1px solid #ddd; border-radius: 6px; padding: 10px 12px; background: #fafafa; break-inside: avoid; margin-bottom: 8px; }
.pf-summary { margin-top: 12px; border-left: 4px solid #257de0; } .pf-summary h2 { border: none; margin-top: 0; }
.pf-summary ol { margin: 4px 0 0; padding-left: 1.3em; }
.pf-kpis { display: flex; gap: 8px; margin-top: 10px; } .pf-kpis .pf-card { flex: 1; padding: 8px 10px; }
.pf-kpi-label { font-size: 7.8pt; color: #666; } .pf-kpi-value { font-size: 17pt; font-weight: 700; margin: 2px 0; } .pf-kpi-sub { font-size: 7.5pt; color: #666; }
table { border-collapse: collapse; width: 100%; font-size: 8.8pt; }
th, td { text-align: left; padding: 5px 7px; border-bottom: 1px solid #e3e3e3; vertical-align: top; }
th { color: #666; font-size: 8pt; background: #f3f6fa; } tr { break-inside: avoid; } td.pf-k { white-space: nowrap; font-weight: 700; }
.pf-badge { display: inline-block; padding: 1px 6px; border-radius: 99px; font-size: 7.8pt; white-space: nowrap; border: 1px solid currentColor; }
.pf-ok { color: #0a7d24; } .pf-warn { color: #b26b00; } .pf-bad { color: #c62828; }
.pf-muted, .pf-section-lede { color: #555; }
.pf-chart-card { margin-top: 10px; } .pf-chart-note { font-size: 8pt; color: #666; margin: 0 0 4px; }
.pf-img { width: 100%; display: block; }
.pf-cap { font-size: 8.6pt; margin: 6px 0 0; } .pf-cap b { font-weight: 700; }
.pf-two, .pf-steps { display: flex; gap: 8px; } .pf-two > .pf-card, .pf-steps > .pf-card { flex: 1; }
.pf-steps p { font-size: 8.5pt; }
.pf-appendix { margin-top: 8px; } dt { font-weight: 700; margin-top: 4px; } dd { margin: 0 0 0 0; color: #555; }
code { font-size: 8.5pt; }
'''
html = f'<html lang="ko"><head><meta charset="utf-8"><style>{css}</style></head><body>{body}</body></html>'
out = f'{ROOT}/외국인_관광객_2천만_분석_포트폴리오.pdf'
HTML(string=html, base_url=ROOT).write_pdf(out); print(out)
