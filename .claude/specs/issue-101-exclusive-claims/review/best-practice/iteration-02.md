# Best-practice review — issue #101 design, iteration 02 (delta)

No forge or Python documentation server is installed. Sources are the official web pages and the forge sources named
below, fetched 2026-12-23.

## Iteration-01 findings

- BP-B1: RESOLVED. D2 now has two caps. `CLAIMER_HOST_MAX_LENGTH` is Linux's `HOST_NAME_MAX` ("On Linux, HOST_NAME_MAX
  is defined with the value 64", man7.org gethostname(2)), so iteration 01's EC2 resource-name host fits.
  `CLAIMER_RUN_MAX_LENGTH` is what remains of GitHub's "100 characters or fewer", and it holds the registry's run id
  (`run_id = sid[:8]`, `src/hooks/gate_session_register.py`) and `unnamed`. `resolve_claimer`, `claimer_host`,
  `claimer_run` and Security Considerations each name the option's own cap.
- BP-C1: RESOLVED. D1 "Side effects" now carries the restatement, with the `label` event's types `created`, `edited`
  and `deleted` and GitLab's `CI_PIPELINE_SOURCE` values.
- BP-C2: RESOLVED. Operability now says the host must be spelled exactly, and that a host spelled otherwise exits 0
  having written nothing.
- BP-C3: RESOLVED. D1 now cites `create_label`'s `conflict!('Label already exists')`. Its claim that a concurrent loser
  gets "another status" holds against the source. Validation answers 400 (`def render_validation_error!(models, status
  = 400)`, `lib/api/helpers.rb`). `Labels::CreateService#execute` runs `project_or_group.labels.create(params)` with no
  rescue (`app/services/labels/create_service.rb`), so an index violation reaches `rescue_from :all`, and
  `handle_api_exception` answers 500 (`lib/api/api.rb`, `lib/api/helpers.rb`). The only rescue that answers 409 is the
  one for `StaleObjectError` and the lease lock.

## New findings

### BP2-C1 — The host cap fits every Linux host name, but the fleet's macOS hosts can have names up to 255 characters
Severity: C
Location: design.md § D2 (the `CLAIMER_ID_RE` bullet, `CLAIMER_HOST_MAX_LENGTH`)
Defect: macOS's gethostname(3) says "Host names are limited to {HOST_NAME_MAX} characters, not including the trailing
  null, currently 255." (developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man3/
  gethostname.3.html). The fleet plan's M2 says "Several hosts on Windows, Linux and macOS share one backlog"
  (`docs/reports/fleet-implementation-plan-2026-12-20.md`). GitHub's 100-character description cannot hold 255
  characters, so no cap can fit every macOS host name. The design says only "so every Linux host name fits" and does
  not say what happens to a longer default.
Material-because: on a macOS host whose name is over the cap, every start and release the D10 texts run, which pass no
  `--host` (AC-5.1), exits 1 naming `--host` (AC-1.5).
Proposed-edit: in D2, replace "so every Linux host name fits" with "so every Linux host name fits; a macOS host name
  may run to 255 characters (gethostname(3)), which no cap within GitHub's 100 can hold, so such a host is refused
  naming `--host` (AC-1.5) and claims with a shorter `--host`".

### BP2-C2 — After a `communicate()` timeout, the documented cleanup is to kill and call `communicate()` again, not `wait()`
Severity: C
Location: design.md § D9 "Concurrency"; § Testing Strategy (the `test/test_forge_support.py` bullet)
Defect: `_invoke_together` drives `Popen` objects itself, so `subprocess.run`'s built-in kill and wait (what `_invoke`
  relies on) does not apply. For `Popen.communicate` the docs say: "After a call to communicate() raises
  TimeoutExpired, do not call wait(). Use an additional communicate() call to finish handling pipes and populate the
  returncode attribute." Their example is `proc.kill()` followed by `outs, errs = proc.communicate()`
  (docs.python.org/3/library/subprocess.html, `Popen.communicate`). D9 says the runner "kills and waits for every
  process it started", and the recorder test checks the same "kills and waits".
Material-because: `wait()` on a timed-out process leaves its pipes unfinished, and the `ForgeCommandError` cannot
  include what that process wrote before it was killed.
Proposed-edit: in D9, replace "it kills and waits for every process it started" with "it kills every process it started
  and finishes each one's `communicate()` (the documented cleanup after `TimeoutExpired`)". In Testing Strategy,
  replace "kills and waits for every process when one outlives the bound" with "kills every process and finishes its
  `communicate()` when one outlives the bound".

Checked, no finding. Label permissions: the fine-grained token permissions page lists the label create, get and delete
endpoints under both "Issues" and "Pull requests", write for POST and DELETE, as Security Considerations says.
Secondary rate limits: "No more than 100 concurrent requests", "no more than 80 content-generating requests per minute
and no more than 500 content-generating requests per hour", answered by "a `403` or `429`"; D9 fails a rate-limited
claimer by name. argparse: "the type converter is only applied if the default is a string" is quoted exactly; a `type`
raising `ArgumentTypeError` "is caught and a nicely formatted error message is displayed", and the parser exits "with a
status code of 2" (UB-6). `CLAIMER_ID_RE` spells its ranges out and names no flag. `re.fullmatch` needs "the whole
string" to match, so no trailing line break passes (unlike `$`). The non-ASCII letters that `[A-Za-z]` can match arise
only with `IGNORECASE`. GitHub's `label` event types were verified in iteration 01.

CLEAN

Verdict: READY
A: 0 B: 0 C: 2 D: 0
