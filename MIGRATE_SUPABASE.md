# Move Dunia 3D to a brand new Supabase project

## What uses which database

| App | Supabase project | Affected if you delete `daarehkeilbuaimijsah`? |
|---|---|---|
| 3d world (dashboard + nightly job) | `daarehkeilbuaimijsah` | **Yes**: follow this guide |
| 3d Mall | none (demo numbers in `src/data.js`) | No. It is shown at `/3dmall` through the dashboard, but stores nothing |
| Ruang Iman Intensi Doa | `haxpcshrwmlsyixbmifu` (its own) | No. **Do not delete this one** (see the last section) |

Delete only the project whose address contains `daarehkeilbuaimijsah`.

## 1. Back up (again, right before you delete)

In the `3d world` folder:

```bash
python tools/backup_supabase.py
```

It creates `backup/supabase-<date>/` with `setup.sql` (all tables and rules), `data.sql` (the rows), `json/` and `storage/` (videos).
The `backup` folder is not uploaded to GitHub. Copy it to Google Drive or a USB stick too.

If it prints **"citizens have signed up"**, stop and ask Claude first: their logins need a full database dump.

## 2. Create the new project

1. supabase.com → **New project**.
2. Name `dunia3d`, region **Southeast Asia (Singapore)**, set a database password and keep it in your password manager.
3. If Supabase says you reached the free project limit, delete the old project first (step 8). The backup is enough.

## 3. Build the database

In the new project, open **SQL Editor**:

1. Paste all of `backup/supabase-<date>/setup.sql` → **Run**.
2. New query: paste all of `data.sql` → **Run**.

## 4. Make yourself admin

1. **Authentication → Users → Add user**: your email, a password, tick **Auto Confirm User**.
2. In the SQL Editor (use your email):

```sql
insert into public.ng_admins (email) values ('YOUR_EMAIL') on conflict do nothing;
```

## 5. Login settings

**Authentication → URL Configuration**

- Site URL: `https://negarambohwis.fun` (or `https://dunia3d-phi.vercel.app` while the domain is not set up)
- Redirect URLs: add `https://negarambohwis.fun/**` and `https://dunia3d-phi.vercel.app/**`

## 6. Copy the new keys to three places

From **Project Settings**: the **Project URL**, the **Publishable key** (`sb_publishable_…`) and the **Secret key** (`sb_secret_…`).
Never paste the secret key in a chat, in `.env.example`, or in any `NEXT_PUBLIC_` variable.

**a. This computer**: edit `.env`: `SUPABASE_URL` and `SUPABASE_SERVICE_KEY` (secret key).
Edit `dashboard/.env.local`: `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` (publishable key).

**b. GitHub** (used by the nightly job). Each command asks you to paste the value:

```bash
gh secret set SUPABASE_URL
```

```bash
gh secret set SUPABASE_SERVICE_KEY
```

**c. Vercel** → project `dunia3d` → **Settings → Environment Variables**: change `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` (publishable key), for Production, Preview and Development.

Also change the old address in `.env.example` (address only, no key).

## 7. Upload videos, redeploy, check

```bash
python tools/restore_storage.py backup/supabase-<date>
```

Replace `<date>` with your folder name. Then redeploy (new variables only apply after a deploy), from the `dashboard` folder:

```bash
npx vercel --prod
```

Check:

- The home page shows the 8 buildings.
- `/admin`: you can log in and see the manual-numbers table.
- A test run that writes nothing:

```bash
gh workflow run daily.yml -f day=1 -f dry_run=true -f until=script
```

## 8. Delete the old project

Only after step 7 passes: old project → **Project Settings → General → Delete project**. Check the name and that the address contains `daarehkeilbuaimijsah`. This cannot be undone.

## If you ever want to move Intensi Doa too

Its table definitions are copied into `backup/supabase-<date>/intensi-doa-sql/` (also in its own `supabase/` folder).
Its **data is not backed up**: this project has no secret key for it. Do not delete it without backing it up first.
