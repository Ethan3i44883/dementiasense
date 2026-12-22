# Accounts for DementiaSense: sign up, sign in, family profiles and saved progress.
#
# WHERE THE DATA LIVES
# Accounts need an online database. Put its link in Streamlit's Secrets like this:
#
#     [database]
#     url = "postgresql://..."
#
# The app creates its tables by itself the first time it connects. Without a database
# link, the app still works and everyone simply uses it as a guest.
#
# HOW IT KEEPS ACCOUNTS SAFE
# - Passwords are never stored. We keep a scrypt "hash", which can check a password but
#   can't be turned back into it.
# - "Stay signed in" uses a long random code in a browser cookie. The database only keeps
#   a hash of that code, so a leaked database can't be used to sign in.
# - After 5 wrong passwords in a row, the account is locked for 10 minutes.
# - Everything goes through SQLAlchemy with parameters, so typed text can't change a query.

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import time
from datetime import date, timedelta

import sqlalchemy as sa
import streamlit as st

SESSION_DAYS = 30
MAX_PROFILES = 8
LOCK_AFTER = 5
LOCK_SECONDS = 10 * 60
RELATIONS = ["self", "parent", "grandparent", "partner", "relative", "friend"]
EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")

# ---------------------------------------------------------------------------
# THE TABLES (all start with ds_ so they never clash with anything else)
# ---------------------------------------------------------------------------
metadata = sa.MetaData()

users = sa.Table(
    "ds_users", metadata,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("email", sa.String(254), nullable=False, unique=True),
    sa.Column("name", sa.String(80), nullable=False),
    sa.Column("pw_hash", sa.String(200), nullable=False),
    sa.Column("lang", sa.String(8), nullable=False),
    sa.Column("theme", sa.String(16), nullable=False),
    sa.Column("failed", sa.Integer, nullable=False),
    sa.Column("locked_until", sa.Float, nullable=False),
    sa.Column("created_at", sa.Float, nullable=False),
)
sessions = sa.Table(
    "ds_sessions", metadata,
    sa.Column("token_hash", sa.String(64), primary_key=True),
    sa.Column("user_id", sa.Integer, nullable=False, index=True),
    sa.Column("expires_at", sa.Float, nullable=False),
)
profiles = sa.Table(  # the people an account looks after; everyone starts with "self"
    "ds_profiles", metadata,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("user_id", sa.Integer, nullable=False, index=True),
    sa.Column("name", sa.String(80), nullable=False),
    sa.Column("relation", sa.String(16), nullable=False),
    sa.Column("created_at", sa.Float, nullable=False),
)
play_days = sa.Table(  # one row per day a profile finished a brain game (the streak)
    "ds_play_days", metadata,
    sa.Column("profile_id", sa.Integer, primary_key=True),
    sa.Column("day", sa.String(10), primary_key=True),
)
scores = sa.Table(
    "ds_scores", metadata,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("profile_id", sa.Integer, nullable=False, index=True),
    sa.Column("game", sa.String(16), nullable=False),
    sa.Column("value", sa.Float, nullable=False),
    sa.Column("detail", sa.Text, nullable=False),
    sa.Column("day", sa.String(10), nullable=False),
    sa.Column("created_at", sa.Float, nullable=False),
)
checkins = sa.Table(  # only saved when the person presses "Save to history"
    "ds_checkins", metadata,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("profile_id", sa.Integer, nullable=False, index=True),
    sa.Column("created_at", sa.Float, nullable=False),
    sa.Column("mode", sa.String(10), nullable=False),
    sa.Column("step", sa.String(10), nullable=False),
    sa.Column("self_care", sa.Float, nullable=False),   # daily self-care score, 0 to 10
    sa.Column("everyday", sa.Float, nullable=False),    # everyday-tasks score, 0 to 10
    sa.Column("signs", sa.Text, nullable=False),        # which answers stood out (JSON)
)
PROFILE_TABLES = (play_days, scores, checkins)


# ---------------------------------------------------------------------------
# CONNECTING
# ---------------------------------------------------------------------------
def database_url():
    url = os.environ.get("DS_DATABASE_URL", "")
    if not url:
        try:
            url = st.secrets["database"]["url"]
        except Exception:
            url = ""
    url = url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]   # use the psycopg 3 driver
    return url


@st.cache_resource(show_spinner=False)
def _connect(url):
    options = {"pool_pre_ping": True}          # quietly reconnect after the database naps
    if url.startswith("postgresql"):
        options.update(pool_size=3, max_overflow=2, pool_recycle=240,
                       connect_args={"prepare_threshold": None, "connect_timeout": 15})
    eng = sa.create_engine(url, **options)
    metadata.create_all(eng)
    if eng.dialect.name == "postgresql":
        # Supabase can publish tables through a web API. Row-level security with no rules
        # keeps these tables private to the app itself.
        with eng.begin() as c:
            for table in metadata.sorted_tables:
                c.execute(sa.text(f"ALTER TABLE {table.name} ENABLE ROW LEVEL SECURITY"))
    return eng


def engine():
    url = database_url()
    if not url:
        return None
    if time.time() - st.session_state.get("_db_failed_at", 0) < 60:
        return None                            # it just failed; don't make every click wait
    try:
        return _connect(url)
    except Exception as e:
        message = re.sub(r"://[^@/\s]+@", "://***@", f"{type(e).__name__}: {e}")[:500]   # never log the password
        print(f"DementiaSense could not connect to the database: {message}", file=sys.stderr)
        st.session_state["_db_failed_at"] = time.time()
        st.session_state["_db_error"] = message
        return None


def configured():
    return bool(database_url())


def available():
    return engine() is not None


def _now():
    return time.time()


# ---------------------------------------------------------------------------
# PASSWORDS AND SIGN-IN CODES
# ---------------------------------------------------------------------------
def _hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)
    return "scrypt$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(digest).decode()


def _password_ok(password, stored):
    try:
        _, salt64, digest64 = stored.split("$")
        salt, digest = base64.b64decode(salt64), base64.b64decode(digest64)
    except ValueError:
        return False
    test = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)
    return hmac.compare_digest(test, digest)


_DUMMY_HASH = _hash_password("not-a-real-password")


def _sha(token):
    return hashlib.sha256(token.encode()).hexdigest()


def _public(row):
    return {k: row[k] for k in ("id", "email", "name", "lang", "theme")}


# ---------------------------------------------------------------------------
# SIGN UP, SIGN IN, SIGN OUT
# ---------------------------------------------------------------------------
def sign_up(email, name, password, lang="en", theme="garden"):
    """Returns (user, None) or (None, error_key)."""
    email, name = (email or "").strip().lower(), (name or "").strip()[:60]
    if not name:
        return None, "err_name"
    if len(email) > 254 or not EMAIL_RE.fullmatch(email):
        return None, "err_email"
    if len(password or "") < 8:
        return None, "err_pw_short"
    if len(password) > 200:
        return None, "err_pw_long"
    try:
        with engine().begin() as c:
            if c.execute(sa.select(users.c.id).where(users.c.email == email)).first():
                return None, "err_email_taken"
            uid = c.execute(users.insert().values(
                email=email, name=name, pw_hash=_hash_password(password), lang=lang, theme=theme,
                failed=0, locked_until=0, created_at=_now())).inserted_primary_key[0]
            c.execute(profiles.insert().values(user_id=uid, name=name, relation="self", created_at=_now()))
    except sa.exc.IntegrityError:
        return None, "err_email_taken"
    return {"id": uid, "email": email, "name": name, "lang": lang, "theme": theme}, None


def sign_in(email, password):
    """Returns (user, None) or (None, error_key). Unknown emails and wrong passwords look the same."""
    email = (email or "").strip().lower()
    with engine().begin() as c:
        row = c.execute(sa.select(users).where(users.c.email == email)).mappings().first()
        if row is None:
            _password_ok(password or "", _DUMMY_HASH)          # take the same time either way
            return None, "err_login"
        if row["locked_until"] > _now():
            return None, "err_locked"
        if not _password_ok(password or "", row["pw_hash"]):
            failed = row["failed"] + 1
            locked = failed >= LOCK_AFTER
            c.execute(users.update().where(users.c.id == row["id"]).values(
                failed=0 if locked else failed, locked_until=_now() + LOCK_SECONDS if locked else 0))
            return None, "err_locked" if locked else "err_login"
        c.execute(users.update().where(users.c.id == row["id"]).values(failed=0, locked_until=0))
        return _public(row), None


def new_session(user_id):
    """Make a 'stay signed in' code for the browser cookie."""
    token = secrets.token_urlsafe(32)
    with engine().begin() as c:
        c.execute(sessions.delete().where(sessions.c.expires_at < _now()))   # tidy up old codes
        c.execute(sessions.insert().values(token_hash=_sha(token), user_id=user_id,
                                           expires_at=_now() + SESSION_DAYS * 86400))
    return token


def user_for_session(token):
    if not token or len(token) > 100:
        return None
    with engine().begin() as c:
        row = c.execute(
            sa.select(users).join(sessions, sessions.c.user_id == users.c.id)
            .where(sessions.c.token_hash == _sha(token), sessions.c.expires_at > _now())
        ).mappings().first()
    return _public(row) if row else None


def end_session(token):
    if token:
        with engine().begin() as c:
            c.execute(sessions.delete().where(sessions.c.token_hash == _sha(token)))


# ---------------------------------------------------------------------------
# ACCOUNT SETTINGS
# ---------------------------------------------------------------------------
def update_user(user_id, **values):
    values = {k: v for k, v in values.items() if k in ("name", "lang", "theme")}
    if values:
        with engine().begin() as c:
            c.execute(users.update().where(users.c.id == user_id).values(**values))


def change_password(user_id, old, new):
    """Returns None when it worked, otherwise an error key."""
    if len(new or "") < 8:
        return "err_pw_short"
    with engine().begin() as c:
        row = c.execute(sa.select(users.c.pw_hash).where(users.c.id == user_id)).first()
        if row is None or not _password_ok(old or "", row[0]):
            return "err_pw_wrong"
        c.execute(users.update().where(users.c.id == user_id).values(pw_hash=_hash_password(new)))
        c.execute(sessions.delete().where(sessions.c.user_id == user_id))   # sign out other devices
    return None


def delete_account(user_id):
    """Removes the account and everything saved for every profile in it."""
    with engine().begin() as c:
        ids = [r[0] for r in c.execute(sa.select(profiles.c.id).where(profiles.c.user_id == user_id))]
        if ids:
            for table in PROFILE_TABLES:
                c.execute(table.delete().where(table.c.profile_id.in_(ids)))
        c.execute(profiles.delete().where(profiles.c.user_id == user_id))
        c.execute(sessions.delete().where(sessions.c.user_id == user_id))
        c.execute(users.delete().where(users.c.id == user_id))


# ---------------------------------------------------------------------------
# FAMILY PROFILES
# ---------------------------------------------------------------------------
def list_profiles(user_id):
    with engine().begin() as c:
        rows = c.execute(sa.select(profiles).where(profiles.c.user_id == user_id)
                         .order_by(profiles.c.id)).mappings().all()
    rows = [dict(r) for r in rows]
    return sorted(rows, key=lambda r: (r["relation"] != "self", r["id"]))


def owns_profile(user_id, profile_id):
    return any(p["id"] == profile_id for p in list_profiles(user_id))


def add_profile(user_id, name, relation):
    name = (name or "").strip()[:60]
    if not name:
        return None, "err_name"
    if relation not in RELATIONS or relation == "self":
        relation = "relative"
    if len(list_profiles(user_id)) >= MAX_PROFILES:
        return None, "err_too_many"
    with engine().begin() as c:
        pid = c.execute(profiles.insert().values(user_id=user_id, name=name, relation=relation,
                                                 created_at=_now())).inserted_primary_key[0]
    return pid, None


def rename_profile(user_id, profile_id, name):
    name = (name or "").strip()[:60]
    if name:
        with engine().begin() as c:
            c.execute(profiles.update().where(profiles.c.id == profile_id, profiles.c.user_id == user_id)
                      .values(name=name))


def remove_profile(user_id, profile_id):
    """Family profiles can be removed with their data. The account holder's own profile can't."""
    with engine().begin() as c:
        row = c.execute(sa.select(profiles.c.relation).where(
            profiles.c.id == profile_id, profiles.c.user_id == user_id)).first()
        if row is None or row[0] == "self":
            return False
        for table in PROFILE_TABLES:
            c.execute(table.delete().where(table.c.profile_id == profile_id))
        c.execute(profiles.delete().where(profiles.c.id == profile_id))
    return True


# ---------------------------------------------------------------------------
# THE STREAK GARDEN
# ---------------------------------------------------------------------------
def add_play_day(profile_id, day):
    """Remember that this profile played on `day` (YYYY-MM-DD). True if it's a new day."""
    try:
        with engine().begin() as c:
            if c.execute(sa.select(play_days.c.day).where(play_days.c.profile_id == profile_id,
                                                         play_days.c.day == day)).first():
                return False
            c.execute(play_days.insert().values(profile_id=profile_id, day=day))
        return True
    except sa.exc.IntegrityError:
        return False


def play_days_for(profile_id):
    with engine().begin() as c:
        rows = c.execute(sa.select(play_days.c.day).where(play_days.c.profile_id == profile_id))
        return sorted(r[0] for r in rows)


def merge_play_days(profile_id, days):
    """Copy days from a guest garden into a profile. Returns how many were new."""
    have = set(play_days_for(profile_id))
    new = sorted({d for d in days if isinstance(d, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)} - have)
    if new:
        with engine().begin() as c:
            c.execute(play_days.insert(), [{"profile_id": profile_id, "day": d} for d in new])
    return len(new)


def streak_stats(days, today):
    """Current streak, best streak and total days, from a list of YYYY-MM-DD strings."""
    have = {date.fromisoformat(d) for d in days}
    cur = today if today in have else today - timedelta(days=1)
    streak = 0
    while cur in have:
        streak += 1
        cur -= timedelta(days=1)
    best = run = 0
    prev = None
    for d in sorted(have):
        run = run + 1 if prev and d - prev == timedelta(days=1) else 1
        best, prev = max(best, run), d
    return {"streak": streak, "best": best, "total": len(have), "played_today": today in have}


# ---------------------------------------------------------------------------
# GAME SCORES
# ---------------------------------------------------------------------------
def add_score(profile_id, game, value, detail, day):
    with engine().begin() as c:
        c.execute(scores.insert().values(profile_id=profile_id, game=game, value=float(value),
                                         detail=json.dumps(detail or {}), day=day, created_at=_now()))


def scores_for(profile_id):
    with engine().begin() as c:
        rows = c.execute(sa.select(scores).where(scores.c.profile_id == profile_id)
                         .order_by(scores.c.created_at)).mappings().all()
    return [{**dict(r), "detail": json.loads(r["detail"] or "{}")} for r in rows]


# ---------------------------------------------------------------------------
# CHECK-IN HISTORY
# ---------------------------------------------------------------------------
def save_checkin(profile_id, mode, step, self_care, everyday, signs):
    with engine().begin() as c:
        return c.execute(checkins.insert().values(
            profile_id=profile_id, created_at=_now(), mode=mode, step=step, self_care=float(self_care),
            everyday=float(everyday), signs=json.dumps(signs))).inserted_primary_key[0]


def checkins_for(profile_id):
    """Newest first."""
    with engine().begin() as c:
        rows = c.execute(sa.select(checkins).where(checkins.c.profile_id == profile_id)
                         .order_by(checkins.c.created_at.desc())).mappings().all()
    return [{**dict(r), "signs": json.loads(r["signs"] or "{}")} for r in rows]


def delete_checkin(profile_id, checkin_id):
    with engine().begin() as c:
        c.execute(checkins.delete().where(checkins.c.id == checkin_id, checkins.c.profile_id == profile_id))


# ---------------------------------------------------------------------------
# DOWNLOAD MY DATA
# ---------------------------------------------------------------------------
def export_data(user_id):
    with engine().begin() as c:
        user = c.execute(sa.select(users.c.email, users.c.name, users.c.lang, users.c.theme,
                                   users.c.created_at).where(users.c.id == user_id)).mappings().first()
    out = {"account": dict(user) if user else {}, "profiles": []}
    for p in list_profiles(user_id):
        out["profiles"].append({
            "name": p["name"], "relation": p["relation"],
            "play_days": play_days_for(p["id"]),
            "game_scores": [{k: s[k] for k in ("game", "value", "detail", "day")} for s in scores_for(p["id"])],
            "check_ins": [{k: ci[k] for k in ("created_at", "mode", "step", "self_care", "everyday", "signs")}
                          for ci in checkins_for(p["id"])],
        })
    return out
