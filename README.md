# OCI IR 알림

OCI홀딩스·OCI 관련 자동화 두 가지입니다.

- **DART 공시 알림** (`.github/workflows/dart.yml`): 평일 07:00~19:00, 10분마다 새 공시 확인 → 카카오톡 발송
- **OCI 수급 리포트** (`.github/workflows/daily.yml`): 평일 장 마감 후 투자자별 순매수 리포트를 웹페이지에 게시 → 담당자가 복사해 팀즈 공유 (아래 설명)

## 수급 리포트

평일 15:40(KST)에 OCI홀딩스(010060)·OCI(456040)의 투자자별 순매수(개인·외국인·기관·세부기관)를
KRX 정보데이터시스템(data.krx.co.kr)에서 조회하고, 두 종목의 표·20거래일 누적 차트를 **한 장 이미지**로 만들어
https://oci-ir.github.io/ 맨 위에 올립니다. 담당자는 15:45 이후 페이지에서 **[이미지 복사]** → 팀즈에 Ctrl+V.
(2026-12-03부터 수급 리포트 카톡 발송은 종료) GitHub Actions에서 돌아가므로 PC를 켜둘 필요가 없습니다.

```
15:25 GitHub Actions 시작 → 15:40까지 대기 → KRX 로그인·조회 (당일 데이터 나올 때까지 20초 간격 재시도)
→ data/history.csv 누적 → docs/img/ 이미지 생성(종목별 카드·차트 + {날짜}_board.png 한 장) → GitHub Pages 배포
※ 18:30까지 당일 데이터가 없으면 휴장일로 보고 건너뜀 / 5분마다 백업 실행(이미 만든 날은 즉시 종료)
```

## 1회 설정

### ① KRX 정보데이터시스템 계정
1. data.krx.co.kr → 회원가입 (**KRX 아이디/비밀번호로 가입**. 카카오·네이버 간편로그인 계정은 자동 로그인 불가)
2. 내 PC에서 확인: `python scripts/krx_check.py`
3. 이 계정은 자동화 전용으로 쓰는 것을 권장 (같은 계정으로 브라우저 로그인 중이면 중복 로그인으로 끊길 수 있음)

### ② GitHub 저장소
1. 이 폴더를 **Public** 저장소로 올림 (이미지 공개 주소가 필요해서 Public. 코드·시장 데이터만 올라가고 키는 시크릿에 저장)
2. Settings → Pages → Source: **GitHub Actions**
3. Settings → Secrets and variables → Actions 에 등록
   - `KRX_ID`, `KRX_PW`
   - `KAKAO_TOKEN_KEY`: 카카오 토큰 자동 연장용 암호화 열쇠(임의의 긴 문자열)

### ③ 카카오 앱 (developers.kakao.com)
1. 내 애플리케이션 → 애플리케이션 추가
2. 앱 설정 → 플랫폼 → **Web** 사이트 도메인: `https://<깃헙아이디>.github.io`
3. 제품 설정 → 카카오 로그인 → 활성화 ON, Redirect URI: `https://oci-ir.github.io/consent.html`
4. 카카오 로그인 → 동의항목: **카카오톡 메시지 전송**, **카카오 서비스 내 친구목록** 을 선택 동의로 설정
5. 앱 설정 → 팀 관리 → **받을 팀원을 팀원으로 초대** (비즈앱이 아니면 팀원에게만 친구 메시지 발송 가능)
6. 내 PC에서:
   ```
   python -m pip install -r requirements.txt
   python scripts/kakao_setup.py invite   # 출력된 링크를 팀원에게 전달 → 팀원이 카톡 로그인·동의
   python scripts/kakao_setup.py login    # 내 계정 동의 → 받을 팀원 선택 → GitHub 시크릿 자동 저장
   ```
   (팀원은 실장님과 **카톡 친구**여야 목록에 나옵니다. 팀원이 늦게 동의했으면 login을 다시 실행)

### ④ 테스트
Actions → "OCI 수급 리포트" → Run workflow → 페이지 확인.
지난 날짜도 `date`에 넣어 재현 가능.

## 운영
- DART 알림 받는 사람 추가/변경: 팀 관리에서 초대 → invite 링크 동의 → `kakao_setup.py login` 재실행
- 종목 추가: `src/config.py`의 `STOCKS`
- 이력: `data/history.csv` (일자·종목별 투자자 순매수 수량/금액(억원))
- 지난 리포트 페이지: `https://oci-ir.github.io/`
- 레이아웃 미리보기(가짜 데이터): `python scripts/sample_render.py`

## 참고
- 세부기관 구분(KRX 기준): 금융투자·투신·사모·연기금·보험·은행·기타금융 (합계=기관계), 기타법인 별도, 외국인=외국인+기타외국인
- KRX 당일 투자자별 데이터가 15:40에 나오지 않으면 나올 때까지 20초 간격으로 다시 조회해 만듭니다.
- GitHub 예약 실행은 수 분 늦을 수 있어 15:25에 시작해 15:40까지 대기합니다.
- 카카오 리프레시 토큰(유효 2개월)은 갱신될 때마다 암호화해서 `data/kakao_token.enc`에 저장하고 다음 실행 때 사용합니다(자동 연장).
- GitHub은 저장소 활동이 60일 없으면 예약 실행을 멈추는데, 매일 이력이 커밋되므로 해당 없음.
