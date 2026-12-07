# 숨은장학금

잘 알려지지 않은 대학생 민간 장학금을 모집 시기, 지역, 지원 성격별로 찾아보는 정적 웹사이트예요.

## 구조

- `data/scholarships.csv`: 장학금 데이터. 사이트의 모든 내용이 여기서 나와요.
- `site/index.html`, `site/detail.html`, `site/style.css`: 목록 페이지, 상세 페이지 틀, 공통 스타일
- `build.py`: CSV를 읽어 `dist/`에 목록 페이지, 장학금별 상세 페이지, `sitemap.xml`, `robots.txt`를 만들어요.
- `.github/workflows/deploy.yml`: `main`에 올리면 자동으로 사이트를 만들어 GitHub Pages에 배포해요.

## 장학금 추가·수정

1. `data/scholarships.csv`에 행을 추가하거나 고쳐요. `다음모집예상` 칸에 "8~9월"처럼 월을 적으면 모집 시기 그래프와 정렬에 반영돼요.
   `학교종류` 칸은 비워 두면 '학교 제한 없음'이고, `4년제` / `4년제·전문대`(사이버·방송대 제외) / `전체`(사이버·방송대까지 명시) / `지정 대학` / `고교` 중 하나를 적어요. `학교조건` 칸에는 화면에 보일 설명을 적어요.
2. `main`에 커밋하면 몇 분 안에 사이트에 반영돼요.

내 컴퓨터에서 확인하려면:

```
python3 build.py
python3 -m http.server -d dist
```
