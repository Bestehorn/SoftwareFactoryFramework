"""The keeper's tick stages (issue #107, design D2, D9, D10): one module per stage, discovered at start.

Each module that does not start with ``_`` meets ``stage.check_stage_module``: ``STAGE``, the stage's name and its
discovery key; ``CLASS``, one of ``stage.STAGE_CLASSES``; ``ORDER``, an ``int``; and ``run(*, tick)``, called once per
tick with the tick's ``stage.TickContext``. The loop runs the stages in (``ORDER``, ``STAGE``) order, each when
``stage.runnable`` lets its class run (design D9). K1 ships ``project_state``, the ``observe`` stage of the lowest
``ORDER``, which records every registered project's state in ``tick.projects`` for the stages after it (design D10); a
later issue adds its stage as a module here and edits no core module (K3 #112, K4 #113, #167). A module that fails
discovery makes every tick failing (AC-5.3).
"""
