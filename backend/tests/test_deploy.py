import importlib

from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings


def test_database_url_driver_normalized():
    base = {"jwt_secret_key": "x" * 40}
    assert Settings(database_url="postgres://u:p@h/db", **base).database_url == "postgresql+psycopg://u:p@h/db"
    assert Settings(database_url="postgresql://u:p@h/db", **base).database_url == "postgresql+psycopg://u:p@h/db"
    assert Settings(database_url="postgresql+psycopg://u@h/d", **base).database_url == "postgresql+psycopg://u@h/d"


def test_spa_served_with_fallback_and_no_traversal(tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text("<html>spa</html>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log(1)")
    (tmp_path.parent / "secret.txt").write_text("TOP SECRET")
    monkeypatch.setattr(get_settings(), "static_dir", str(tmp_path))
    import app.main as main
    client = TestClient(importlib.reload(main).app)
    try:
        assert client.get("/assets/app.js").text == "console.log(1)"
        r = client.get("/alerts/5")
        assert "spa" in r.text and "frame-ancestors 'none'" in r.headers["content-security-policy"]
        assert "TOP SECRET" not in client.get("/..%2Fsecret.txt").text
        assert "TOP SECRET" not in client.get("/assets/../../secret.txt").text
        assert client.get("/api/v1/nope").status_code == 404
        assert client.head("/").status_code == 200  # uptime monitors use HEAD
        assert client.get("/api/v1/health").json()["status"] == "ok"
    finally:
        monkeypatch.setattr(get_settings(), "static_dir", "")
        importlib.reload(main)


def test_bootstrap_creates_admin_once(db, monkeypatch, capsys):
    from app.cli import bootstrap
    monkeypatch.setenv("ADMIN_PASSWORD", "Str0ng!Passw0rd#")
    monkeypatch.setenv("SEED_DEMO", "false")
    assert bootstrap() == 0 and bootstrap() == 0
    out = capsys.readouterr().out
    assert out.count("admin 'admin' created") == 1
