"""Which config options switch on the Russian idiom and set builders."""

from types import ModuleType

import pytest

from db.families import family_idiom_ru, family_set_ru

MODULES = [family_idiom_ru, family_set_ru]


class DatabaseOpened(Exception):
    """The builder got past its config check."""


def set_up(
    monkeypatch: pytest.MonkeyPatch, module: ModuleType, enabled: set[tuple[str, str]]
) -> None:
    def open_database(*args: object) -> None:
        raise DatabaseOpened

    monkeypatch.setattr(
        module,
        "config_test",
        lambda section, option, value: (section, option) in enabled and value == "yes",
    )
    monkeypatch.setattr(module, "get_db_session", open_database)


@pytest.mark.parametrize("module", MODULES)
def test_runs_with_only_make_ebook(
    monkeypatch: pytest.MonkeyPatch, module: ModuleType
) -> None:
    set_up(monkeypatch, module, {("exporter", "make_ebook")})
    with pytest.raises(DatabaseOpened):
        module.main()


@pytest.mark.parametrize("module", MODULES)
def test_does_not_run_with_nothing_on(
    monkeypatch: pytest.MonkeyPatch, module: ModuleType
) -> None:
    set_up(monkeypatch, module, set())
    module.main()
