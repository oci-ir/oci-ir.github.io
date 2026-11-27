"""GitHub Actions 시크릿 갱신 (카카오 리프레시 토큰 자동 교체용)."""
import base64

import requests
from nacl import encoding, public


def update_secret(repo: str, name: str, value: str, token: str):
    h = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    r = requests.get(f"https://api.github.com/repos/{repo}/actions/secrets/public-key",
                     headers=h, timeout=20)
    r.raise_for_status()
    key = r.json()
    box = public.SealedBox(public.PublicKey(key["key"].encode(), encoding.Base64Encoder()))
    enc = base64.b64encode(box.encrypt(value.encode())).decode()
    r = requests.put(f"https://api.github.com/repos/{repo}/actions/secrets/{name}", headers=h,
                     json={"encrypted_value": enc, "key_id": key["key_id"]}, timeout=20)
    r.raise_for_status()
