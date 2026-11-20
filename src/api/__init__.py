"""API package; lazily retain the upstream app export.
Importing DTOs or the local MVP must not initialize external model services.
"""
__all__ = ['app']

def __getattr__(name):
    if name == 'app':
        from .main import app
        return app
    raise AttributeError(name)
