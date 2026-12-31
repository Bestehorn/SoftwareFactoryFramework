"""The fleet keeper (issue #107, design D1): the host-level process behind ``fleet.py keep``, ``tick`` and ``status``.

The package sits beside its entry script, as ``github_api/`` sits beside ``github_wrapper.py`` and
``framework_installer/`` beside ``framework_install.py``. Its name is not ``fleet`` because a regular package of that
name would win ``import fleet`` over the entry script (design D1). The entry script puts its own directory first on
``sys.path`` and loads the installed hooks with ``installed_hooks.load`` (design D3) before any other keeper module is
imported; a core module then imports ``hooklib`` and ``supervisor`` by name. Every module is standard library and
Python 3.9 (design § Components).

The core modules are named in design § Components; stages, OS adapters, forge clients, worker runtimes and verbs are
modules of five sub-packages, discovered at start (design D2).
"""
