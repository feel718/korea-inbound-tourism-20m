"""한국관광데이터랩 지식정보(know.tour.go.kr) 입국관광통계 수집기.

'연령별 국적별 입국' 통계표를 월 단위로 받아 long 형식 CSV로 저장한다.
인증키 없이 공개 조회 화면이 쓰는 XML 엔드포인트를 그대로 호출한다.
"""
import sys, time, xml.etree.ElementTree as ET
import requests, pandas as pd

URL = "https://know.tour.go.kr/stat/entryTourStatDis_DataXML.do"

def fetch_year(sess, division, year, end_month=12):
    data = dict(searchDivision=division, searchDateDivision="MONTH",
                searchStartYear=year, searchStartMonth="01",
                searchEndYear=year, searchEndMonth=f"{end_month:02d}",
                mergyYN="N", advancedSearchYn="N", searchType="")
    r = sess.post(URL, data=data, timeout=180)
    r.raise_for_status()
    root = ET.fromstring(r.content)
    out = []
    for row in root.iter("row"):
        d = {c.tag: (c.text or "").strip() for c in row}
        for k, v in d.items():
            if k.startswith("CUR_") and len(k) == 10:
                out.append(dict(nat=d.get("NAT_NM"), nat_cd=d.get("TS_ENT_NAT_CD"),
                                gb=d.get("GB") or d.get("TS_SEX"), ym=k[4:], n=int(v.replace(",", "") or 0)))
    return out

def main(division="entryAgeNationality", start=2010, end=2026, end_month=10,
         out="data/entry_age_nationality.csv"):
    sess = requests.Session()
    sess.get("https://know.tour.go.kr/stat/tourStatSearchDis19Re.do", timeout=30)
    rows = []
    for y in range(start, end + 1):
        em = end_month if y == end else 12
        part = fetch_year(sess, division, y, em)
        print(y, len(part), file=sys.stderr)
        rows += part
        time.sleep(1)
    df = pd.DataFrame(rows)
    df.to_csv(out, index=False, encoding="utf-8-sig")
    print(out, df.shape)

if __name__ == "__main__":
    # 연령별 국적별(GB=연령대), 성별 국적별(TS_SEX=성별)
    main("entryAgeNationality", out="data/entry_age_nationality.csv")
    main("entryGenderNationality", out="data/entry_gender_nationality.csv")
