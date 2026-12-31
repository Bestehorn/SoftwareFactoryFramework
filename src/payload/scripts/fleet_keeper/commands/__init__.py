"""The keeper's verbs (issue #107, design D2, D14): one module per verb, discovered by ``cli.main``.

A module here meets ``cli.check_command_module``: ``COMMAND``, the verb and its discovery key; ``register(*,
subparsers)``, which adds the verb's parser and sets its ``handler`` default to ``run``; and ``run(*, context, args)``,
called with the ``cli.CommandContext`` and the parsed arguments, answering the exit code. A module whose name starts
with ``_`` is a private helper of the verbs and is never discovered (design D2). K1's verbs are ``status``, ``keep``
and ``tick`` (design D14); a later issue adds its verb as a module here and edits no core module.
"""
