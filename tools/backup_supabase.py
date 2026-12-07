"""Save everything from the Supabase project in .env into backup/supabase-<date>/.

  python tools/backup_supabase.py

setup.sql  all migrations in order (empty database -> full schema)
data.sql   every ng_ row, ready to paste into the SQL editor of the NEW project
json/      the same rows as JSON, plus the login list (emails only, never passwords)
storage/   the video files
"""
import datetime as dt, json
from sbcommon import ROOT, URL, call

# parents before children
TABLES = ["ng_admins", "ng_buildings", "ng_snapshots", "ng_inputs", "ng_comments", "ng_episodes", "ng_state",
          "ng_platform_stats", "ng_citizens", "ng_activity", "ng_polls", "ng_poll_options", "ng_votes", "ng_reports",
          "ng_ref_clicks", "ng_duels", "ng_manual_stats", "ng_accounts", "ng_wallet_tx"]
NEEDS_LOGINS = {"ng_accounts", "ng_wallet_tx"}  # tied to login ids that a new project does not have
UPSERT = {"ng_buildings": "id", "ng_state": "key"}  # setup.sql already seeds these: overwrite with the saved rows


def rows_of(table):
    out, step = [], 1000
    while True:
        page = call("GET", f"/rest/v1/{table}?select=*&limit={step}&offset={len(out)}")
        out += page
        if len(page) < step:
            return out


def insert_sql(table, rows):
    if table == "ng_citizens":
        rows = [dict(r, owner=None) for r in rows]
    cols = ", ".join(f'"{c}"' for c in rows[0])
    text = json.dumps(rows, ensure_ascii=False)
    assert "$bk$" not in text
    conflict = "on conflict do nothing"
    if table in UPSERT:
        pk = UPSERT[table]
        sets = ", ".join(f'"{c}" = excluded."{c}"' for c in rows[0] if c != pk)
        conflict = f"on conflict ({pk}) do update set {sets}"
    return (f"insert into public.{table} ({cols}) overriding system value\n"
            f"select {cols} from jsonb_populate_recordset(null::public.{table}, $bk${text}$bk$::jsonb)\n{conflict};\n")


def main():
    out = ROOT / "backup" / f"supabase-{dt.datetime.now():%Y-%m-%d-%H%M}"
    (out / "json").mkdir(parents=True)
    migs = sorted((ROOT / "supabase" / "migrations").glob("*.sql"))
    (out / "setup.sql").write_text("\n".join(f"-- ===== {m.name} =====\n{m.read_text(encoding='utf-8')}" for m in migs), encoding="utf-8")

    sql, counts = ["-- Saved rows. Run AFTER setup.sql, in the new project's SQL editor.\n"], {}
    for t in TABLES:
        rows = rows_of(t)
        counts[t] = len(rows)
        (out / "json" / f"{t}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        if rows and t not in NEEDS_LOGINS:
            sql.append(insert_sql(t, rows))
            if isinstance(rows[0].get("id"), int):
                sql.append(f"select setval(pg_get_serial_sequence('public.{t}','id'), (select max(id) from public.{t}));\n")
    (out / "data.sql").write_text("\n".join(sql), encoding="utf-8")

    files = []
    for b in call("GET", "/storage/v1/bucket"):
        for o in call("POST", f"/storage/v1/object/list/{b['name']}", {"prefix": "", "limit": 1000}):
            if not o.get("id"):
                print(f"WARNING: folder {b['name']}/{o['name']} was not downloaded"); continue
            dest = out / "storage" / b["name"] / o["name"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(call("GET", f"/storage/v1/object/{b['name']}/{o['name']}", raw=True))
            files.append(f"{b['name']}/{o['name']}")

    users = call("GET", "/auth/v1/admin/users?per_page=1000")["users"]
    (out / "json" / "logins.json").write_text(json.dumps(
        [{k: u.get(k) for k in ("id", "email", "created_at", "email_confirmed_at")} for u in users], indent=1), encoding="utf-8")
    (out / "json" / "_manifest.json").write_text(json.dumps({"url": URL, "rows": counts, "files": files, "logins": len(users)}, indent=1), encoding="utf-8")
    print(f"saved to {out}\n rows: { {k: v for k, v in counts.items() if v} }\n files: {len(files)}  logins: {len(users)}")
    if counts["ng_accounts"]:
        print("WARNING: citizens have signed up. data.sql cannot move their logins: ask for a full database dump first.")


if __name__ == "__main__":
    main()
