"""After .env points at the NEW project and setup.sql + data.sql ran: upload the saved videos and fix their links.

  python tools/restore_storage.py backup/supabase-<date>
"""
import json, sys
from pathlib import Path
from sbcommon import URL, call


def main():
    out = Path(sys.argv[1])
    old = json.loads((out / "json" / "_manifest.json").read_text(encoding="utf-8"))["url"]
    if old == URL:
        raise SystemExit(".env still points at the OLD project. Update SUPABASE_URL and SUPABASE_SERVICE_KEY first.")
    n = 0
    for f in (out / "storage").rglob("*"):
        if f.is_file():
            path = f.relative_to(out / "storage").as_posix()
            call("POST", f"/storage/v1/object/{path}", f.read_bytes(), {"Content-Type": "video/mp4", "x-upsert": "true"})
            n += 1
    for e in call("GET", "/rest/v1/ng_episodes?select=day,video_url&video_url=not.is.null"):
        call("PATCH", f"/rest/v1/ng_episodes?day=eq.{e['day']}", {"video_url": e["video_url"].replace(old, URL)})
    for d in call("GET", "/rest/v1/ng_duels?select=id,options"):
        call("PATCH", f"/rest/v1/ng_duels?id=eq.{d['id']}", {"options": json.loads(json.dumps(d["options"]).replace(old, URL))})
    counts = {t: len(call("GET", f"/rest/v1/{t}?select=*")) for t in ("ng_buildings", "ng_state", "ng_admins")}
    print(f"uploaded {n} files; links updated; new project rows: {counts}")


if __name__ == "__main__":
    main()
