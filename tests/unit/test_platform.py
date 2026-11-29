import pytest

from fb_autos import platform


def _os_release(tmp_path, text):
    path = tmp_path / "os-release"
    path.write_text(text)
    return path


def test_darwin_is_macos(tmp_path):
    assert platform.current("darwin", tmp_path / "nada") == "macos"


def test_linux_ubuntu(tmp_path):
    path = _os_release(tmp_path, 'NAME="Ubuntu"\nID=ubuntu\nPRETTY_NAME="Ubuntu 24.04 LTS"\n')
    assert platform.current("linux", path) == "ubuntu"


def test_linux_ubuntu_derivative(tmp_path):
    path = _os_release(tmp_path, 'ID=pop\nID_LIKE="ubuntu debian"\n')
    assert platform.current("linux", path) == "ubuntu"


def test_other_linux_unsupported(tmp_path):
    path = _os_release(tmp_path, 'ID=fedora\nPRETTY_NAME="Fedora 40"\n')
    with pytest.raises(platform.UnsupportedPlatform, match="Fedora 40"):
        platform.current("linux", path)


def test_linux_without_os_release(tmp_path):
    with pytest.raises(platform.UnsupportedPlatform):
        platform.current("linux", tmp_path / "nada")


def test_windows_unsupported(tmp_path):
    with pytest.raises(platform.UnsupportedPlatform, match="win32"):
        platform.current("win32", tmp_path / "nada")


def test_adb_install_hint():
    assert platform.adb_install_hint("macos").startswith("brew ")
    assert platform.adb_install_hint("ubuntu") == "sudo apt install -y adb"


def test_service_manager():
    assert platform.service_manager("macos") == "launchd"
    assert platform.service_manager("ubuntu") == "systemd"


def test_notify_command():
    mac = platform.notify_command("macos", "Título", 'Diz "oi"')
    assert mac[0] == "osascript"
    assert '\\"oi\\"' in mac[2]
    assert platform.notify_command("ubuntu", "T", "M") == ["notify-send", "T", "M"]


def test_sleep_prevention_command():
    assert platform.sleep_prevention_command("macos") == ["caffeinate", "-s"]
    assert platform.sleep_prevention_command("ubuntu")[0] == "systemd-inhibit"


def test_unknown_os_name_rejected():
    with pytest.raises(platform.UnsupportedPlatform):
        platform.service_manager("windows")


def test_current_on_this_machine():
    assert platform.current() in platform.SUPPORTED
