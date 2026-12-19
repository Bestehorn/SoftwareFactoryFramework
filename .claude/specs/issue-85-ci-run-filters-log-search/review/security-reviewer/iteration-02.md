# Security review — issue #85 design, iteration 2 (delta, 916368a)

Lane: security-reviewer. Subject: the fix sites of iteration 1 and the changed regions of `requirements.md` and
`design.md`.

Iteration-1 findings at their fix sites:
- C1 — resolved. design.md § D2 `CiForge.read_log` now catches the package's API error and, on GitHub, also
  `http.client.HTTPException` and `OSError` raised while the log is fetched, with `http_status` null for the latter.
- D1 — resolved. § Security Considerations "External input" now says that on GitHub the message names at most the API
  URL it was sent to, never the signed storage link (`transport.py` `_send`, `_http_failure`).

Delta checked and found to hold, so not raised:
- The C1 fix does not let a signed storage link into an `unretrievable` message. `github_api/transport.py` `_send`
  already turns `URLError` (`HTTPError` included) into a message that names only the API URL it was given. It turns
  `ValueError` and `http.client.InvalidURL` into the fixed text "a redirect named an unusable URL", with no error text
  (its comment: that text "may hold that URL's userinfo"). The only exceptions that now reach `read_log` are those
  raised outside these branches, from `getresponse()` and `answer.read()` inside `_open`. In CPython `http/client.py`
  those carry a fixed phrase (`LineTooLong`, `RemoteDisconnected`), a byte count (`IncompleteRead`, whose `__str__` is
  `object.__str__`, so its repr), a protocol version (`UnknownProtocol`) or the storage host's status line
  (`BadStatusLine`). Of the `HTTPException` classes, only `InvalidURL` puts a URL in its text, and `_send` catches it
  first. A socket `OSError` carries an errno text. The corrected D1 sentence therefore holds for every entry. The
  host's status-line text is printed only inside the JSON document, so it is escaped data (D8, iteration 1).
- Turning the newly caught errors into `unretrievable` entries widens no grant. `_send`'s origin refusal raises
  `GitHubAPIError` before anything is sent, as in iteration 1, and the entry still forces exit 1 (D6 step 6).
- B2 (`cut` as a list), B3 to B5 (test cases), B7 (module renames, which keep the new tests out of the installed
  toolchain), B8 (`print_document` dropped): none of them touches a trust boundary.
- D9's caller texts, the Rung 0 copies and the minimum subcommand lists are instruction text. The verbs they name send
  only the `GET` records D5 and D6 list, which iteration 1 checked.

Author-flagged point, AC-4.2 "send no further request" beside a `--max-runs` cut while the selected runs are still
searched. This is not a security defect. After `--max-runs` is met at D6 step 1, the only requests sent are the
selected runs' jobs listings and logs. Step 5's `--max-hits`, `--max-jobs` and `--max-bytes` check still runs before
each of them, so the work stays bounded and read-only. As text, the literal reading holds for those three bounds,
because step 5 stops before any later request, the next run's jobs listing included. It does not hold for
`--max-runs`: that bound is met at step 1 and requests follow it, so the AC wording and the design's
`["--max-runs", "--max-hits"]` case conflict. C2 is for the correctness and test lanes.

### C2 — AC-4.2's "no further request" and its oracle do not fit the `--max-runs` cut (correctness lane)
Severity: C
Location: requirements.md AC-4.2; design.md § D6 step 1, § D6 step 5, § Correctness Properties AC-4.2
Defect: When `--max-runs` is met at run selection, D6 goes on to request the selected runs' jobs and logs. Read
literally, AC-4.2 forbids every request once a bound is reached. The property's oracle, "the recorded requests end
where D6 step 5 stops", names no stop for the `--max-runs` case, because step 5 checks no run bound. The design's own
reading, the step 5 sentence that the request for work a bound stopped "is never sent", is consistent. Only the AC
wording and the oracle are loose.
Proposed-edit: in AC-4.2 replace "send no further request" with "send no request for the runs, jobs or logs the bound
excludes". In the AC-4.2 property, replace "the recorded requests end where D6 step 5 stops" with "the recorded
requests end where D6 step 5 stops (`--max-runs`: after the selected runs' requests; no jobs listing for a run past the
bound)".

CLEAN
