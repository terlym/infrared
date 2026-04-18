try:
    import esp  # type: ignore

    esp.osdebug(None)
except ImportError:
    pass
