"""Read-only check of the Instagram/Facebook and Telegram keys in .env.
Posts nothing and never prints a key. Run:  python check_keys.py"""
import datetime, json, os, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
env = {}
for line in open(os.path.join(ROOT, ".env"), encoding="utf-8"):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"').strip("'")


def get(url):
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return json.load(e)
        except Exception:
            return {"error": {"message": f"HTTP {e.code}"}}
    except Exception as e:
        return {"error": {"message": f"network: {type(e).__name__}"}}


def err(d):
    e = d.get("error") or {}
    msg = e.get("message") if isinstance(e, dict) else str(e)
    return msg or d.get("description") or "unknown error"


def when(ts):
    return "never" if not ts else datetime.datetime.fromtimestamp(ts).strftime("%d %b %Y %H:%M")


q = urllib.parse.quote
tok, ig = env.get("FACEBOOK_ACCESS_TOKEN", ""), env.get("INSTAGRAM_BUSINESS_ACCOUNT_ID", "")
G = "https://graph.facebook.com/v21.0/"
print("== Instagram / Facebook ==")
if not tok:
    print("FAIL  FACEBOOK_ACCESS_TOKEN is empty")
else:
    d = get(G + "debug_token?input_token=" + q(tok) + "&access_token=" + q(tok)).get("data") or {}
    if d:
        print(("OK  " if d.get("is_valid") else "FAIL") + f"  token valid={d.get('is_valid')} type={d.get('type')} app={d.get('application')}")
        print(f"      expires: {when(d.get('expires_at'))}   data access expires: {when(d.get('data_access_expires_at'))}")
        need = {"instagram_basic", "instagram_content_publish", "pages_read_engagement"}
        missing = need - set(d.get("scopes") or [])
        print("      missing permissions: " + (", ".join(sorted(missing)) if missing else "none"))
    a = get(G + q(ig) + "?fields=id,username&access_token=" + q(tok))
    print(("OK    Instagram account @" + a["username"]) if a.get("username") else "FAIL  Instagram account: " + err(a))
    lim = get(G + q(ig) + "/content_publishing_limit?fields=quota_usage,config&access_token=" + q(tok))
    if lim.get("data"):
        x = lim["data"][0]
        print(f"OK    posts used in last 24h: {x.get('quota_usage')} of {(x.get('config') or {}).get('quota_total')}")
    loc = env.get("INSTAGRAM_LOCATION_ID")
    if loc:
        l = get(G + q(loc) + "?fields=name&access_token=" + q(tok))
        print(("OK    location: " + l["name"]) if l.get("name") else "WARN  location id: " + err(l))

print("\n== Telegram ==")
bt, chat = env.get("TELEGRAM_BOT_TOKEN", ""), env.get("TELEGRAM_CHAT_ID", "")
T = "https://api.telegram.org/bot" + bt + "/"
me = get(T + "getMe")
if not me.get("ok"):
    print("FAIL  bot token: " + err(me))
else:
    print("OK    bot @" + me["result"].get("username", "?"))
    c = get(T + "getChat?chat_id=" + q(chat))
    print(("OK    chat: " + (c["result"].get("title") or c["result"].get("username") or c["result"].get("type"))) if c.get("ok") else "FAIL  chat: " + err(c))
    m = get(T + f"getChatMember?chat_id={q(chat)}&user_id={me['result']['id']}")
    if m.get("ok"):
        r = m["result"]
        can = r.get("status") in ("creator", "member") or r.get("can_post_messages", r.get("status") == "administrator")
        print(("OK  " if can else "FAIL") + f"  bot role: {r.get('status')}, can post: {bool(can)}")
    else:
        print("WARN  bot role: " + err(m))
