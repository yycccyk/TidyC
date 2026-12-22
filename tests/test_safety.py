from custodian.engine.safety import is_protected, filter_safe_paths


def test_system32_protected():
    assert is_protected(r"C:\Windows\System32\kernel32.dll")


def test_temp_allowed():
    assert not is_protected(r"C:\Windows\Temp\foo.tmp")


def test_filter():
    safe, blocked = filter_safe_paths(
        [r"C:\Windows\Temp\a", r"C:\Windows\System32\b"]
    )
    assert r"C:\Windows\Temp\a" in safe or any("Temp" in p for p in safe)
    assert any("System32" in p for p in blocked)


def test_format_bytes():
    from custodian.engine.models import format_bytes

    assert format_bytes(512) == "512B"
    assert "KB" in format_bytes(2048)
