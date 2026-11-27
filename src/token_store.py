"""카카오 리프레시 토큰 자동 보관.

카카오는 만료 1개월 전부터 리프레시 토큰을 새로 발급한다. 새 토큰을 KAKAO_TOKEN_KEY(시크릿)로
암호화해 data/kakao_token.enc 에 저장 → 워크플로가 커밋 → 다음 실행 때 복호화해 사용.
(공개 저장소에 있어도 열쇠 없이는 읽을 수 없음. GitHub 토큰(GH_PAT) 불필요)

시크릿 KAKAO_REFRESH_TOKEN 을 사람이 새로 넣으면(재로그인) 그 값을 우선 사용한다.
"""
import base64
import hashlib
import json
import os
from pathlib import Path

from nacl import secret, utils

FILE = Path(__file__).resolve().parent.parent / "data" / "kakao_token.enc"


def _box():
    key = os.environ.get("KAKAO_TOKEN_KEY", "")
    if not key:
        return None
    return secret.SecretBox(hashlib.sha256(key.encode()).digest())


def _fp(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()[:16]


def load() -> str:
    """사용할 리프레시 토큰."""
    env = os.environ.get("KAKAO_REFRESH_TOKEN", "")
    box = _box()
    if box and FILE.exists():
        try:
            data = json.loads(box.decrypt(base64.b64decode(FILE.read_text())).decode())
            if data.get("src") == _fp(env):  # 시크릿이 그대로면 저장된(더 최신) 토큰 사용
                return data["rt"]
        except Exception as e:  # 열쇠가 바뀌었거나 손상 → 시크릿 값 사용
            print(f"[경고] 저장된 카카오 토큰을 읽지 못해 시크릿 값을 씁니다: {e.__class__.__name__}")
    return env


def save(new_refresh: str) -> bool:
    box = _box()
    if not box:
        return False
    data = {"rt": new_refresh, "src": _fp(os.environ.get("KAKAO_REFRESH_TOKEN", ""))}
    enc = box.encrypt(json.dumps(data).encode(), utils.random(secret.SecretBox.NONCE_SIZE))
    FILE.write_text(base64.b64encode(enc).decode())
    return True
