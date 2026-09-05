"""Print OpenRouter credit totals without exposing the API key."""
import json
import pathlib
import urllib.request

root = pathlib.Path(__file__).resolve().parents[2]
key = None
for line in (root / ".env").read_text(encoding="utf-8").splitlines():
    if line.startswith("OPENROUTER_API_KEY="):
        key = line.split("=", 1)[1].strip()
        break
if not key:
    raise RuntimeError("OPENROUTER_API_KEY missing")

request = urllib.request.Request(
    "https://openrouter.ai/api/v1/credits",
    headers={"Authorization": f"Bearer {key}"})
with urllib.request.urlopen(request, timeout=30) as response:
    data = json.loads(response.read().decode("utf-8"))["data"]
total = float(data["total_credits"])
used = float(data["total_usage"])
print(json.dumps({"total_credits": total, "total_usage": used,
                  "remaining": total - used}, indent=2))
