"""Tests for the native folder-picker endpoint used by the download-dir field."""

from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from src.routers import config


def _request(host: str | None):
    return SimpleNamespace(client=SimpleNamespace(host=host) if host else None)


class _FakeProc:
    def __init__(self, returncode: int, stdout: bytes = b"", stderr: bytes = b""):
        self.returncode = returncode
        self._stdout = stdout
        self._stderr = stderr
        self.killed = False

    async def communicate(self):
        return self._stdout, self._stderr

    def kill(self):
        self.killed = True

    async def wait(self):
        return self.returncode


def _patch_spawn(monkeypatch, proc: _FakeProc):
    async def fake_exec(*_args, **_kwargs):
        return proc

    monkeypatch.setattr(config.asyncio, "create_subprocess_exec", fake_exec)


def test_picker_command_is_osascript_on_macos(monkeypatch):
    monkeypatch.setattr(config.sys, "platform", "darwin")
    command = config.picker_command()
    assert command is not None
    assert command[:2] == ["osascript", "-e"]
    assert "choose folder" in command[2]


def test_picker_command_is_zenity_on_linux_with_display(monkeypatch):
    monkeypatch.setattr(config.sys, "platform", "linux")
    monkeypatch.setenv("DISPLAY", ":0")
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    command = config.picker_command()
    assert command is not None
    assert command[0] == "zenity"
    assert "--directory" in command


def test_picker_command_is_unavailable_on_headless_linux(monkeypatch):
    monkeypatch.setattr(config.sys, "platform", "linux")
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    assert config.picker_command() is None


def test_picker_command_is_unavailable_on_unknown_platform(monkeypatch):
    monkeypatch.setattr(config.sys, "platform", "freebsd")
    assert config.picker_command() is None


@pytest.mark.parametrize("host", ["127.0.0.1", "::1", "::ffff:127.0.0.1", "localhost"])
def test_loopback_hosts_accepted(host):
    assert config._is_loopback(host)


@pytest.mark.parametrize("host", ["192.168.1.5", "10.0.0.2", None])
def test_non_loopback_hosts_rejected(host):
    assert not config._is_loopback(host)


@pytest.mark.asyncio
async def test_remote_client_gets_403(monkeypatch):
    monkeypatch.setattr(config.sys, "platform", "darwin")
    with pytest.raises(HTTPException) as exc:
        await config.pick_folder(_request("192.168.1.5"))
    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_no_picker_platform_gets_501(monkeypatch):
    monkeypatch.setattr(config.sys, "platform", "freebsd")
    with pytest.raises(HTTPException) as exc:
        await config.pick_folder(_request("127.0.0.1"))
    assert exc.value.status_code == 501


@pytest.mark.asyncio
async def test_successful_pick_returns_normalized_path(monkeypatch):
    monkeypatch.setattr(config.sys, "platform", "darwin")
    _patch_spawn(monkeypatch, _FakeProc(0, stdout=b"/Users/amit/Videos/\n"))

    result = await config.pick_folder(_request("127.0.0.1"))

    assert result.path == "/Users/amit/Videos"


@pytest.mark.asyncio
async def test_cancelled_dialog_returns_none(monkeypatch):
    monkeypatch.setattr(config.sys, "platform", "darwin")
    _patch_spawn(
        monkeypatch,
        _FakeProc(1, stderr=b"execution error: User canceled. (-128)"),
    )

    result = await config.pick_folder(_request("127.0.0.1"))

    assert result.path is None


@pytest.mark.asyncio
async def test_failed_macos_dialog_gets_501(monkeypatch):
    monkeypatch.setattr(config.sys, "platform", "darwin")
    _patch_spawn(
        monkeypatch,
        _FakeProc(1, stderr=b"execution error: Not authorized to send events. (-1743)"),
    )

    with pytest.raises(HTTPException) as exc:
        await config.pick_folder(_request("127.0.0.1"))
    assert exc.value.status_code == 501


@pytest.mark.asyncio
async def test_missing_binary_gets_501(monkeypatch):
    monkeypatch.setattr(config.sys, "platform", "darwin")

    async def missing_exec(*_args, **_kwargs):
        raise FileNotFoundError

    monkeypatch.setattr(config.asyncio, "create_subprocess_exec", missing_exec)

    with pytest.raises(HTTPException) as exc:
        await config.pick_folder(_request("127.0.0.1"))
    assert exc.value.status_code == 501


@pytest.mark.asyncio
async def test_timeout_gets_504(monkeypatch):
    monkeypatch.setattr(config.sys, "platform", "darwin")
    monkeypatch.setattr(config, "_PICKER_TIMEOUT", 0.01)

    class _SlowProc(_FakeProc):
        async def communicate(self):
            import asyncio

            await asyncio.sleep(1)
            return b"", b""

    proc = _SlowProc(0)
    _patch_spawn(monkeypatch, proc)

    with pytest.raises(HTTPException) as exc:
        await config.pick_folder(_request("127.0.0.1"))
    assert exc.value.status_code == 504
    assert proc.killed
