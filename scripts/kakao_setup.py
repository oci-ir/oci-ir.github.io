"""카카오 초기 설정 도우미 (내 PC에서 한 번만 실행).

  python scripts/kakao_setup.py login    # 내 계정 로그인 → 토큰 발급 → 받을 팀원 선택 → GitHub 시크릿 저장
  python scripts/kakao_setup.py invite   # 팀원에게 보낼 동의 링크 출력
  (팀원이 동의한 뒤 받는 사람을 다시 고르려면 login을 한 번 더 실행)
"""
import getpass
import json
import subprocess
import sys
import urllib.parse
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
try:  # 회사망 SSL 검사 대응
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass
import kakao  # noqa: E402

CFG = Path(__file__).resolve().parent / ".kakao_local.json"  # 시크릿 아님(키·URL만), gitignore 처리
SCOPE = "talk_message,friends"


def gh_secret(name: str, value: str):
    subprocess.run(["gh", "secret", "set", name], input=value.encode(), check=True)
    print(f"  ✓ GitHub 시크릿 {name} 저장")


def cfg() -> dict:
    c = json.loads(CFG.read_text(encoding="utf-8")) if CFG.exists() else {}
    if not c.get("rest_key"):
        c["rest_key"] = input("카카오 REST API 키: ").strip()
    if not c.get("redirect_uri"):
        repo = subprocess.run(["gh", "repo", "view", "--json", "owner,name", "-q",
                               '.owner.login + "/" + .name'], capture_output=True, text=True).stdout.strip()
        guess = f"https://{repo.split('/')[0]}.github.io/{repo.split('/')[1]}/consent.html" if "/" in repo else ""
        c["redirect_uri"] = input(f"Redirect URI [{guess}]: ").strip() or guess
    CFG.write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")
    return c


def auth_url(c: dict) -> str:
    return "https://kauth.kakao.com/oauth/authorize?" + urllib.parse.urlencode({
        "client_id": c["rest_key"], "redirect_uri": c["redirect_uri"],
        "response_type": "code", "scope": SCOPE})


def pick_friends(access: str):
    fr = kakao.friends(access)
    if not fr:
        print("\n받을 수 있는 친구가 아직 없어요. 팀원이 동의 링크(invite)를 누른 뒤 login을 다시 실행하세요.")
        return
    print("\n받는 사람 후보 (앱에 동의한 카톡 친구):")
    for i, f in enumerate(fr, 1):
        print(f"  {i}. {f.get('profile_nickname')}")
    sel = input("보낼 번호를 쉼표로 (전체=all): ").strip()
    idx = range(1, len(fr) + 1) if sel == "all" else [int(x) for x in sel.split(",") if x.strip()]
    uuids = [fr[i - 1]["uuid"] for i in idx]
    gh_secret("KAKAO_RECEIVER_UUIDS", ",".join(uuids))
    print("  받는 사람: " + ", ".join(fr[i - 1].get("profile_nickname", "?") for i in idx))


def login():
    c = cfg()
    secret = getpass.getpass("Client Secret (사용 안 하면 Enter): ").strip()
    print("\n브라우저에서 카카오 로그인 후 동의하면, 나오는 화면의 '코드'를 복사해 오세요.")
    print(auth_url(c))
    webbrowser.open(auth_url(c))
    code = input("\n코드 붙여넣기: ").strip()
    tok = kakao.exchange_code(c["rest_key"], code, c["redirect_uri"], secret)
    gh_secret("KAKAO_REST_KEY", c["rest_key"])
    if secret:
        gh_secret("KAKAO_CLIENT_SECRET", secret)
    gh_secret("KAKAO_REFRESH_TOKEN", tok["refresh_token"])
    print(f"  동의된 권한: {tok.get('scope')}")
    pick_friends(tok["access_token"])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "login":
        login()
    elif cmd == "invite":
        print("팀원에게 아래 링크를 보내주세요 (카톡 로그인 → 동의 → '동의 완료' 화면):\n")
        print(auth_url(cfg()))
    else:
        print(__doc__)
