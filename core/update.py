"""새 버전 확인. 인터넷은 이 기능에만 쓰며 문서 내용은 보내지 않습니다."""
import json
import urllib.request


def parse_version(text):
    parts = []
    for piece in str(text).strip().lstrip("vV").split("."):
        digits = "".join(c for c in piece if c.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def is_newer(latest, current):
    a, b = parse_version(latest), parse_version(current)
    length = max(len(a), len(b))
    return a + (0,) * (length - len(a)) > b + (0,) * (length - len(b))


def fetch_version_info(source, timeout=5):
    """version.json 내용. 실패하면 None (조용히 넘어갑니다)."""
    try:
        if source.lower().startswith("https://"):
            request = urllib.request.Request(source, headers={"User-Agent": "update-checker"})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read().decode("utf-8-sig")
        else:
            with open(source, "r", encoding="utf-8-sig") as f:
                raw = f.read()
        info = json.loads(raw)
        link = str(info.get("download_url", ""))
        if "version" not in info or not link.startswith("https://"):
            return None
        return info
    except Exception:
        return None
