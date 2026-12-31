"""The keeper's worker runtimes (issue #107, AC-5.6, design D13): one module per client, discovered at start (D2).

Each module defines ``CLIENT``, the client it drives and its key, and ``RUNTIME``, a concrete
``runtime.WorkerRuntime`` subclass, as ``runtime.check_runtime_module`` checks; the tick reaches them as
``TickContext.runtimes``. K1 ships this package with no runtime, so discovery finds none and fails none; each client's
runtime is its own issue's module, K2 #110 the first. A module whose name starts with ``_`` is a private helper and
never discovered.
"""
