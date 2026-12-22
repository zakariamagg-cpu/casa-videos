"""Posting f Instagram, TikTok w YouTube b l'API dyal Buffer."""
import requests
URL = "https://api.buffer.com"; SERVICES = ("instagram", "tiktok", "youtube")

def gql(key, query, variables=None):
    r = requests.post(URL, json={"query": query, "variables": variables or {}}, headers={"Authorization": f"Bearer {key}"}, timeout=60)
    try: j = r.json()
    except ValueError: raise RuntimeError(f"Buffer HTTP {r.status_code}")
    if j.get("errors"): raise RuntimeError("Buffer: " + "; ".join(str(e.get("message", e)) for e in j["errors"])[:300])
    if not r.ok: raise RuntimeError(f"Buffer HTTP {r.status_code}")
    return j["data"]

def channels(key):
    out = {}
    for o in gql(key, "query{account{organizations{id}}}")["account"]["organizations"]:
        q = "query($i:ChannelsInput!){channels(input:$i){id name service}}"
        for c in gql(key, q, {"i": {"organizationId": o["id"]}})["channels"]:
            if c["service"].lower() in SERVICES: out.setdefault(c["service"].lower(), c["id"])
    return out

def payload(service, channel, url, caption, title, due=None):
    meta = {"instagram": {"type": "reel", "shouldShareToFeed": True},
            "tiktok": {"isBrandOrganic": True},
            "youtube": {"title": title.replace("<", "").replace(">", ""), "categoryId": "26", "privacy": "public", "madeForKids": False}}[service]
    p = {"channelId": channel, "text": caption, "schedulingType": "automatic", "mode": "customScheduled" if due else "shareNow",
         "assets": [{"video": {"url": url}}], "metadata": {service: meta}}
    if due: p["dueAt"] = due
    return p

def create(key, p):
    q = "mutation($i:CreatePostInput!){createPost(input:$i){... on PostActionSuccess{post{id}} ... on MutationError{message}}}"
    r = gql(key, q, {"i": p})["createPost"]
    if not (r or {}).get("post"): raise RuntimeError((r or {}).get("message") or "Buffer ma qbelch l'post")
    return r["post"]["id"]
