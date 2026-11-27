"""카카오톡 메시지 API (나에게 보내기 / 친구에게 보내기)."""
import json

import requests

AUTH = "https://kauth.kakao.com"
API = "https://kapi.kakao.com"


def refresh(rest_key: str, refresh_token: str, client_secret: str = "") -> tuple[str, str | None]:
    """access_token 재발급. 리프레시 토큰이 갱신되면 두 번째 값으로 돌려줌."""
    data = {"grant_type": "refresh_token", "client_id": rest_key, "refresh_token": refresh_token}
    if client_secret:
        data["client_secret"] = client_secret
    r = requests.post(f"{AUTH}/oauth/token", data=data, timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"카카오 토큰 갱신 실패: {r.status_code} {r.text}")
    body = r.json()
    return body["access_token"], body.get("refresh_token")


def exchange_code(rest_key: str, code: str, redirect_uri: str, client_secret: str = "") -> dict:
    data = {"grant_type": "authorization_code", "client_id": rest_key,
            "redirect_uri": redirect_uri, "code": code}
    if client_secret:
        data["client_secret"] = client_secret
    r = requests.post(f"{AUTH}/oauth/token", data=data, timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"카카오 토큰 발급 실패: {r.status_code} {r.text}")
    return r.json()


def _h(access: str) -> dict:
    return {"Authorization": f"Bearer {access}"}


def friends(access: str) -> list[dict]:
    """카카오 친구 목록은 정렬 방식마다 결과가 달라지는 경우가 있어(일부 누락), 모든 정렬로 조회해 합친다."""
    found: dict[str, dict] = {}
    for order in ("favorite", "nickname", "age"):
        offset = 0
        while True:
            r = requests.get(f"{API}/v1/api/talk/friends", headers=_h(access),
                             params={"offset": offset, "limit": 100, "friend_order": order}, timeout=20)
            if r.status_code != 200:
                raise RuntimeError(f"친구 목록 조회 실패: {r.status_code} {r.text}")
            el = r.json().get("elements", [])
            for e in el:
                found.setdefault(e["uuid"], e)
            if len(el) < 100:
                break
            offset += 100
    return sorted(found.values(), key=lambda e: e.get("profile_nickname") or "")


def feed_template(title: str, desc: str, image_url: str, link_url: str,
                  w: int, h: int) -> dict:
    link = {"web_url": link_url, "mobile_web_url": link_url}
    return {
        "object_type": "feed",
        "content": {"title": title, "description": desc, "image_url": image_url,
                    "image_width": w, "image_height": h, "link": link},
        "buttons": [{"title": "크게 보기", "link": link}],
    }


def text_template(text: str, link_url: str) -> dict:
    return {"object_type": "text", "text": text[:200],
            "link": {"web_url": link_url, "mobile_web_url": link_url}}


def send_memo(access: str, template: dict):
    r = requests.post(f"{API}/v2/api/talk/memo/default/send", headers=_h(access),
                      data={"template_object": json.dumps(template, ensure_ascii=False)},
                      timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"나에게 보내기 실패: {r.status_code} {r.text}")


def send_friends(access: str, uuids: list[str], template: dict) -> list[str]:
    """최대 5명씩 끊어서 전송. 실패한 uuid 목록 반환."""
    failed = []
    for i in range(0, len(uuids), 5):
        chunk = uuids[i:i + 5]
        r = requests.post(
            f"{API}/v1/api/talk/friends/message/default/send", headers=_h(access),
            data={"receiver_uuids": json.dumps(chunk),
                  "template_object": json.dumps(template, ensure_ascii=False)},
            timeout=20)
        if r.status_code != 200:
            print(f"[경고] 친구 전송 실패 {chunk}: {r.status_code} {r.text}")
            failed += chunk
            continue
        body = r.json()
        failed += body.get("failure_info", [{}])[0].get("receiver_uuids", []) if body.get("failure_info") else []
    return failed
