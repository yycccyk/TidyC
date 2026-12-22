from custodian.engine.registry import get_registry, reset_registry


def test_builtin_cleaners_registered():
    reset_registry()
    reg = get_registry()
    ids = {c.id for c in reg.all()}
    assert "windows.temp" in ids
    assert "apps.edge" in ids
    assert "apps.wechat" in ids
    assert "apps.qq" in ids
    assert len(reg.all()) >= 20
