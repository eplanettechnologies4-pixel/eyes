import sys
import pytest


@pytest.fixture(autouse=True)
def _py314_django_context_copy_compat(monkeypatch):
    """Django 5.1 BaseContext.__copy__ uses copy(super()), which raises on Python 3.14 in test client signal."""
    if sys.version_info >= (3, 14):
        from django.template.context import BaseContext

        def _safe_copy(self):
            dup = object.__new__(self.__class__)
            dup.__dict__.update(self.__dict__)
            dup.dicts = self.dicts[:]
            return dup

        monkeypatch.setattr(BaseContext, "__copy__", _safe_copy)
