"""The keeper's OS adapters (issue #107, AC-5.4, design D12): one module per adapter, discovered at start (design D2).

Each module defines ``ADAPTER``, a concrete ``adapter.OsAdapter`` subclass whose ``NAME`` is its key, and
``PLATFORMS`` and ``OS_NAMES``, the ``sys.platform`` and ``os.name`` values it serves, as
``adapter.check_adapter_module`` checks. ``adapter.select_adapter`` picks among them by platform, then by os name, in
name order. K1 ships ``posix`` (every POSIX system, by ``os.name``) and ``null`` (no platform, for tests); A1 #111 adds
``windows``. A module whose name starts with ``_`` is a private helper and never discovered.
"""
