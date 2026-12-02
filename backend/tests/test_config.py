from app.config import Settings


def make(**env):
    base = {"supabase_url": "https://x.supabase.co/", "supabase_service_key": "k"}
    base.update(env)
    return Settings(_env_file=None, **base)


def test_safe_defaults():
    s = make()
    assert s.mock_squad is True
    assert s.allowed_origins == ["http://localhost:3000"]
    assert s.max_upload_mb == 10
    assert s.supabase_jwt_secret is None


def test_derived_urls_strip_trailing_slash():
    s = make()
    assert s.supabase_url == "https://x.supabase.co"
    assert s.jwks_url == "https://x.supabase.co/auth/v1/.well-known/jwks.json"
    assert s.jwt_issuer == "https://x.supabase.co/auth/v1"


def test_allowed_origins_from_comma_separated_env(monkeypatch):
    monkeypatch.setenv("ALLOWED_ORIGINS", "http://localhost:3000, https://gotcha.example ,")
    s = make()
    assert s.allowed_origins == ["http://localhost:3000", "https://gotcha.example"]


def test_mock_squad_can_be_disabled_explicitly(monkeypatch):
    monkeypatch.setenv("MOCK_SQUAD", "false")
    assert make().mock_squad is False
