"""The keeper's tick stages (issue #107, design D2, D9, D10): one module per stage, discovered at start.

Each module that does not start with ``_`` meets ``stage.check_stage_module``: ``STAGE``, the stage's name and its
discovery key; ``CLASS``, one of ``stage.STAGE_CLASSES``; ``ORDER``, an ``int``; and ``run(*, tick)``, called once per
tick with the tick's ``stage.TickContext``. The loop runs the stages in (``ORDER``, ``STAGE``) order, each when
``stage.runnable`` lets its class run (design D9). K1 ships ``project_state``, the ``observe`` stage of the lowest
``ORDER``, which records every registered project's state in ``tick.projects`` for the stages after it (design D10). A
later issue adds its stage as a module here and edits no core module (K3 #112, K4 #113). ``framework_update`` (issue
#167) is the ``act`` stage after it: each available project's framework update check and, on available, its ``file``
step; it records its outcome in ``stage.ProjectEntry.update_check``, the one core addition it needed, which the
snapshot and ``fleet.py status`` show. A module that fails discovery makes every tick failing (AC-5.3).
"""
