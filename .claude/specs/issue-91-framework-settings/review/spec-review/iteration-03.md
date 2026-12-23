READY

# Spec-review lane, design iteration 03 (delta): issue #91

## Iteration-2 A/B findings

| Id | State | Evidence (revised text) |
|---|---|---|
| B1 (legacy non-object `steward`) | RESOLVED | D9 `load_settings` step 2: "An `ignored` entry `delivery.steward` raises today's `'steward' must be an object`. Entries starting with `PREFIX_STEWARD` raise today's `unknown steward setting(s) [...]`". D7 steward bullet: "refuses the `Settings.ignored` entries that are `delivery.steward` or start with `delivery.steward.`". AC-7.4: "SHALL refuse a `delivery.steward` entry of `Settings.ignored` and every entry under it". The AC-7.4 row adds `{"steward": "x"}` to the legacy form, and T4 and T6 name it. A null `steward` takes the same path. Today `raw.get("steward", {})` returns `None` and `isinstance(extra, dict)` refuses it (`merge_steward.load_settings`). D7 lists "a `steward` that is not an object", so the restated UB-4 holds for both inputs. Unknown top-level members such as `delivery.speed` are still ignored, as today: `load_settings` reads only the five named members of `raw`. |

## New findings

### C1: Step 5 of `update.txt` does not point at the copy that must come before it
Severity: C
Location: design.md § D8, `prompts/update.txt` item 1
Defect: the copy of `config/gitlab.json` has to happen "before step 5 writes any file". The section that says so sits after "## Delivery", well below step 5 in the file. D8 rewrites steps 8 and 9 and the "## Delivery" items, but not step 5. Step 5 says only "Apply the setup prompt with the delta as your worklist", and the setup prompt's Part 5.3 now runs `set gitlab.hostname`. If an agent works the numbered steps in order, it reaches that `set` before it reads the section, which is the DO2-B1 order. `update.txt` already points steps at later sections: step 6 says "(next section)" and step 8 says "(see "Delivery" below)".
Proposed-edit: D8, after item 2: "Step 5 begins with one clause: first copy `config/gitlab.json` and hold every write of `config/framework.json` and `credentials/gitlab-pat.txt` until `migrate`, per "## Settings" item 1."

## Changed text checked against the ask, no finding

- D8 update item 1, reordered for DO2-B1:
  - It meets the ask's "a step in `prompts/update.txt` writes the new file from the old ones" (prompt.md § Scope): `migrate` writes `config/framework.json` from the worktree's `config/delivery.json` and from this machine's copied `config/gitlab.json`.
  - It meets AC-5.12. "Where the worktree then holds `config/delivery.json` or `config/gitlab.json`, nothing writes `config/framework.json` or `credentials/gitlab-pat.txt` until ... `migrate` has run". Because the copy comes first, the condition is judged after the copy, so a GitLab project without `config/delivery.json` is covered.
  - The commit holds `config/framework.json`, the deletion and the accessor with its readers "before step 7 writes the marker". Step 7 is the marker step in `update.txt` ("7. Write the marker").
  - Step 9 orders the fast-forward, `registration --local` and then the self-test. "After the fast-forward ... and before its self-test" fits that order.
  - The rebase repeat (copy, `migrate`, `set`) passes the invariant. At that point the worktree's token file holds the token and its machine file holds the type, so D8 step 3 keeps both, and the layer of AC-5.5 is absent before and after.
  - The token stays outside the committed file, as the ask requires ("The GitLab token gets a home outside the committed file"). The worktree copy and the token file `migrate` writes there are gitignored (§ Security Considerations, "The update worktree").
- If `migrate` refuses a key in the worktree, the operator corrects the worktree copy, and step 9's strict read (D8 step 1) refuses the main checkout's uncorrected copy. That run writes and deletes nothing (AC-5.9), so no value is lost.
- "## Delivery" item 2's "with `delivery.merge` and `delivery.verification` at their defaults" is unchanged from iteration 2. Only the `set` wording is new, and it names no old file, so the AC-8.3 scan exceptions still fit.
- AC-5.12's requirement text is unchanged. Its oracle (§ Correctness Properties) now checks the copy before step 5 and that neither file is written before `migrate`, which matches item 1, T7 and T9.
- AC-5.13 oracle and the Part 5.3 row. "whether or not a wrapper is installed" and both full paths `credentials/gitlab-pat.txt` and `credentials/gitlab-pat.txt.template` are in the row the oracle reads. Today's Part 5.3 (`setup-claude.txt`) stubs `config/gitlab.json(.template)` in the same sentence that the row replaces.
- D9 cookie hint "ends `Set delivery.steward.cookie_file`". It replaces `http_json`'s "Set steward.cookie_file in config/delivery.json" in `merge_steward.py`, which the AC-7.5 string scan would otherwise flag.
- D5 step 3 and BP2-C8: an `OSError` becomes a settings error, which is exit 1 by AC-3.7. If `migrate` fails between the machine file and the token file, the old files stay, and each intermediate state resolves as D8 step 2 did.
- AC-7.2 row, first case: `bitbucket` is outside `delivery.host`'s allowed values (D2), so D4 step 5 names `config/framework.json` and `delivery.host`. UB-5's `test_the_other_verbs_read_no_setting` uses the same file and still exits 0, because those verbs never call the accessor (D9).

CLEAN
