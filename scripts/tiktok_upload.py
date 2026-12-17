#!/usr/bin/env python3
"""TikTok Content Posting API ile videoyu 'yalnızca ben' (SELF_ONLY) olarak yükler.
Kullanım: tiktok_upload.py <video.mp4> --baslik "açıklama #asmr"
Ortam değişkenleri: TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, TIKTOK_REFRESH_TOKEN
Hiçbir token ekrana yazılmaz. Yalnızca Python standart kütüphanesi kullanılır."""
import argparse, json, math, os, sys, time, urllib.parse, urllib.request

API = "https://open.tiktokapis.com"

def req(method, url, data=None, headers=None, raw=None):
    h = dict(headers or {})
    body = raw
    if data is not None:
        if h.get("Content-Type") == "application/x-www-form-urlencoded":
            body = urllib.parse.urlencode(data).encode()
        else:
            h["Content-Type"] = "application/json; charset=UTF-8"
            body = json.dumps(data).encode()
    r = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=120) as resp:
            txt = resp.read().decode() or "{}"
            return resp.status, json.loads(txt) if txt.strip().startswith("{") else {}
    except urllib.error.HTTPError as e:
        txt = e.read().decode()
        try: return e.code, json.loads(txt)
        except Exception: return e.code, {"raw": txt[:500]}

def fail(msg):
    print(json.dumps({"durum": "hata", "hata": msg}, ensure_ascii=False)); sys.exit(1)

ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--baslik", required=True)
a = ap.parse_args()
eksik = [k for k in ("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN") if not os.environ.get(k)]
if eksik: fail("Eksik ortam değişkeni: " + ", ".join(eksik))

# 1) Erişim token'ını yenile
st, tok = req("POST", API + "/v2/oauth/token/", {
    "client_key": os.environ["TIKTOK_CLIENT_KEY"], "client_secret": os.environ["TIKTOK_CLIENT_SECRET"],
    "grant_type": "refresh_token", "refresh_token": os.environ["TIKTOK_REFRESH_TOKEN"]},
    {"Content-Type": "application/x-www-form-urlencoded"})
at = tok.get("access_token")
if not at: fail(f"Token yenilenemedi (HTTP {st}): {tok.get('error_description') or tok.get('error') or tok}")
if tok.get("refresh_token") and tok["refresh_token"] != os.environ["TIKTOK_REFRESH_TOKEN"]:
    print("UYARI: TikTok yeni bir refresh token verdi; eskisi süresi dolana kadar çalışır. "
          "Süre dolmadan kullanıcıdan güncellemesini iste.", file=sys.stderr)
auth = {"Authorization": "Bearer " + at}

# 2) Hesabın izin verdiği gizlilik seçenekleri
st, ci = req("POST", API + "/v2/post/publish/creator_info/query/", {}, auth)
opts = (ci.get("data") or {}).get("privacy_level_options") or []
if opts and "SELF_ONLY" not in opts: fail(f"Hesap SELF_ONLY izin vermiyor: {opts}")

# 3) Yüklemeyi başlat (tek parça; 64 MB altı için yeterli)
size = os.path.getsize(a.video)
chunk = size if size <= 64 * 1024 * 1024 else 10 * 1024 * 1024
count = max(1, math.floor(size / chunk))
st, init = req("POST", API + "/v2/post/publish/video/init/", {
    "post_info": {"title": a.baslik[:2200], "privacy_level": "SELF_ONLY", "is_aigc": True,
                  "disable_duet": False, "disable_comment": False, "disable_stitch": False},
    "source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk,
                    "total_chunk_count": count}}, auth)
d = init.get("data") or {}
if not d.get("upload_url"): fail(f"Yükleme başlatılamadı (HTTP {st}): {init.get('error')}")

# 4) Parçaları gönder (son parça kalan baytları da içerir)
with open(a.video, "rb") as f:
    for i in range(count):
        start = i * chunk
        end = size - 1 if i == count - 1 else start + chunk - 1
        f.seek(start); buf = f.read(end - start + 1)
        st, _ = req("PUT", d["upload_url"], raw=buf, headers={
            "Content-Type": "video/mp4", "Content-Length": str(len(buf)),
            "Content-Range": f"bytes {start}-{end}/{size}"})
        if st not in (200, 201, 206): fail(f"Parça {i+1}/{count} gönderilemedi (HTTP {st})")

# 5) Durumu sorgula
pid = d.get("publish_id"); durum = "PROCESSING"
for _ in range(30):
    time.sleep(10)
    st, s = req("POST", API + "/v2/post/publish/status/fetch/", {"publish_id": pid}, auth)
    durum = (s.get("data") or {}).get("status", durum)
    if durum in ("PUBLISH_COMPLETE", "SEND_TO_USER_INBOX", "FAILED"): break
if durum == "FAILED": fail(f"TikTok yayını reddetti: {(s.get('data') or {}).get('fail_reason')}")
print(json.dumps({"durum": "yuklendi", "publish_id": pid, "tiktok_durum": durum,
                  "gizlilik": "SELF_ONLY", "ai_etiketi": True}, ensure_ascii=False))
