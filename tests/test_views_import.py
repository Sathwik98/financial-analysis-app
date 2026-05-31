import importlib


def test_all_views_expose_render():
    for mod_name in ["upload", "insights", "daily", "export", "settings_rules"]:
        mod = importlib.import_module(f"views.{mod_name}")
        assert callable(mod.render), f"views.{mod_name}.render missing"


def test_app_imports():
    import app  # noqa: F401
