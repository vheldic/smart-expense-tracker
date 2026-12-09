"""Konfiguration, Schlüsselerzeugung und Startabbruch (ADR-018, ADR-024)."""
from __future__ import annotations

import base64
from pathlib import Path

import pytest

from expense_tracker.bootstrap import main as main_module
from expense_tracker.bootstrap.config import (
    DEFAULT_DB_PATH,
    ConfigError,
    load_environment,
    load_settings,
    parse_dotenv,
)
from expense_tracker.bootstrap.keygen import generate_key
from expense_tracker.bootstrap.keygen import main as keygen_main

from .conftest import TEST_KEY


def test_parse_dotenv() -> None:
    text = """
    # Kommentar
    SET_MASTER_KEY=abc=
    export SET_PORT = 8001
    SET_DB_PATH="./data/x y.db"
    SET_HOST='localhost'
    SET_MAX_UPLOAD_MB=5 # fünf MB
    KAPUTT
    """
    assert parse_dotenv(text) == {
        "SET_MASTER_KEY": "abc=",
        "SET_PORT": "8001",
        "SET_DB_PATH": "./data/x y.db",
        "SET_HOST": "localhost",
        "SET_MAX_UPLOAD_MB": "5",
    }


def test_environment_precedence_and_relative_db_path(tmp_path: Path) -> None:
    first, second = tmp_path / "a", tmp_path / "b"
    first.mkdir()
    second.mkdir()
    (first / ".env").write_text("SET_DB_PATH=./data/e.db\nSET_PORT=8001\n", encoding="utf-8")
    (second / ".env").write_text("SET_PORT=9000\nSET_MAX_UPLOAD_MB=3\n", encoding="utf-8")
    env = load_environment({"SET_PORT": "8002", "SET_MASTER_KEY": ""}, [first / ".env", second / ".env"])
    settings = load_settings(env)
    assert settings.port == 8002  # echte Umgebung vor .env
    assert settings.max_upload_mb == 3 and settings.max_upload_bytes == 3 * 1024 * 1024
    assert settings.db_path == (first / "data" / "e.db").resolve()  # relativ zum Ordner der .env
    assert settings.host == "127.0.0.1"


def test_defaults_without_anything(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    settings = load_settings(load_environment({}, []))
    assert (settings.host, settings.port, settings.max_upload_mb) == ("127.0.0.1", 8000, 10)
    assert settings.db_path == DEFAULT_DB_PATH.resolve()
    assert settings.db_path.parts[-2:] == ("data", "expenses.db")
    assert settings.frontend_dist.parts[-2:] == ("frontend", "dist")


def test_default_db_path_does_not_depend_on_working_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Agent G, Fehler G1: Ohne SET_DB_PATH landete die DB im jeweiligen Startordner (Repo-Wurzel vs. backend/)
    # -> nach einem Start aus einem anderen Ordner wirkte die App leer („Daten weg“).
    dotenv = tmp_path / ".env"
    dotenv.write_text(f"SET_MASTER_KEY={TEST_KEY}\n", encoding="utf-8")
    paths = set()
    for folder in (tmp_path, tmp_path / "backend", tmp_path / "anderswo"):
        folder.mkdir(exist_ok=True)
        monkeypatch.chdir(folder)
        paths.add(load_settings(load_environment({}, [dotenv])).db_path)
    assert paths == {DEFAULT_DB_PATH.resolve()}


@pytest.mark.parametrize(
    ("encoded", "label"),
    [
        (b"SET_MASTER_KEY=%s\r\nSET_PORT=8001\r\n", "UTF-8 ohne BOM, CRLF"),
        (b"\xef\xbb\xbfSET_MASTER_KEY=%s\r\nSET_PORT=8001\r\n", "UTF-8 mit BOM (PowerShell 5.1 Out-File -Encoding utf8)"),
        ("\ufeffSET_MASTER_KEY=%s\r\nSET_PORT=8001\r\n", "UTF-16 LE (PowerShell 5.1 >)"),
    ],
)
def test_dotenv_written_on_windows_is_read(tmp_path: Path, encoded: bytes | str, label: str) -> None:
    # Agent G, Fehler G2: BOM machte aus dem ersten Namen „\ufeffSET_MASTER_KEY“ (Schlüssel „fehlt“),
    # UTF-16 führte zu einem UnicodeDecodeError-Traceback beim Start.
    dotenv = tmp_path / ".env"
    if isinstance(encoded, str):
        dotenv.write_bytes((encoded % TEST_KEY).encode("utf-16-le"))
    else:
        dotenv.write_bytes(encoded % TEST_KEY.encode("ascii"))
    env = load_environment({}, [dotenv])
    assert env.get("SET_MASTER_KEY") == TEST_KEY, label
    assert load_settings(env).port == 8001


def test_unreadable_dotenv_aborts_with_message(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                               capsys: pytest.CaptureFixture[str]) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_bytes(b"SET_MASTER_KEY=\xff\xfe\xfa\n")
    with pytest.raises(ConfigError, match="keine gültige Textdatei"):
        load_environment({}, [dotenv])
    monkeypatch.setattr(main_module, "load_environment", lambda: load_environment({}, [dotenv]))
    with pytest.raises(SystemExit) as exc:
        main_module.build_app()
    assert exc.value.code == main_module.EXIT_CONFIG_ERROR
    assert "Start abgebrochen" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("env", "fragment"),
    [
        ({"SET_HOST": "0.0.0.0"}, "nur lokal"),
        ({"SET_HOST": "192.168.1.5"}, "nur lokal"),
        ({"SET_PORT": "abc"}, "ganze Zahl"),
        ({"SET_PORT": "70000"}, "zwischen 1 und 65535"),
        ({"SET_MAX_UPLOAD_MB": "0"}, "SET_MAX_UPLOAD_MB"),
    ],
)
def test_invalid_settings(env: dict[str, str], fragment: str) -> None:
    with pytest.raises(ConfigError) as exc:
        load_settings(load_environment(env, []))
    assert fragment in str(exc.value)


def test_keygen_prints_32_byte_key(capsys: pytest.CaptureFixture[str]) -> None:
    assert len(base64.b64decode(generate_key(), validate=True)) == 32
    assert generate_key() != generate_key()
    keygen_main()
    out, err = capsys.readouterr()
    assert len(base64.b64decode(out.strip(), validate=True)) == 32
    assert "SET_MASTER_KEY" in err


def _run_build_app(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, env: dict[str, str]):
    env = {"SET_DB_PATH": str(tmp_path / "db" / "e.db"), "SET_FRONTEND_DIST": str(tmp_path / "nofe"), **env}
    monkeypatch.setattr(main_module, "load_environment", lambda: load_environment(env, []))
    return main_module.build_app()


def test_start_without_key_aborts_with_message(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as exc:
        _run_build_app(monkeypatch, tmp_path, {})
    assert exc.value.code == 2
    err = capsys.readouterr().err
    assert "Start abgebrochen" in err and "SET_MASTER_KEY" in err
    assert not (tmp_path / "db" / "e.db").exists()  # kein Schlüssel -> keine Datenbank angelegt


def test_start_with_wrong_key_aborts(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _run_build_app(monkeypatch, tmp_path, {"SET_MASTER_KEY": TEST_KEY})  # legt die DB an
    with pytest.raises(SystemExit) as exc:
        _run_build_app(monkeypatch, tmp_path, {"SET_MASTER_KEY": base64.b64encode(b"\x07" * 32).decode()})
    assert exc.value.code == 2
    assert "passt nicht zu dieser Datenbank" in capsys.readouterr().err


def test_start_with_public_host_aborts(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit):
        _run_build_app(monkeypatch, tmp_path, {"SET_MASTER_KEY": TEST_KEY, "SET_HOST": "0.0.0.0"})
    assert "SET_HOST=0.0.0.0" in capsys.readouterr().err


def test_build_app_ok(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    app, host, port = _run_build_app(monkeypatch, tmp_path, {"SET_MASTER_KEY": TEST_KEY, "SET_PORT": "8123"})
    assert (host, port) == ("127.0.0.1", 8123)
    app.state.deps.on_shutdown()
