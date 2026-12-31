"""The keeper's forge clients (issue #107, design D2 and D11): one module per forge, discovered at start.

Each module that does not start with ``_`` meets ``forge.check_forge_module``: ``FORGE``, the forge's name; ``WRAPPER``,
the file name of the project wrapper its client runs; ``FORGE_CLIENT``, a ``forge.ForgeClient`` subclass.
``forge.select_forge`` answers the client whose ``WRAPPER`` names the project's wrapper. K1 ships ``github``; a module
for another forge is added here and changes no core module (GL #129). A module that fails discovery leaves its
projects unsupported (AC-4.4).
"""
