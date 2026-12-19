# Spec review — issue #84 — design iteration 04 (spec lens, delta cdc3c73..a597891)

Iteration-3 fix sites:
- C1 is resolved.
  - D5's first paragraph now says that `registry.pages` yields items. Each GitLab item scope therefore yields one list per answered item, and a notes list is one chunk.
  - D2's `searches` bullet defers GitLab's lists to D5. "Notes." defines the chunks as the answered notes taken `MAX_PER_PAGE` at a time.
  - `gitlab_api/transport.py` `Transport.pages` fetches the next page only on the `next()` that follows a page's last item. A full first notes page is therefore one chunk and sends no second request.
- C2 is resolved. D3's `--author` row no longer names `<slug>[bot]`. `## Residuals` carries the GitHub App line, which makes ten lines, the cap.
- Standards D1 is correct as written: `issue.py` `_verify_claim` compares `label in labels` exactly.

The new GitLab AC-3.1 case is consistent with D2, D5 and D6. The case runs with no `--kind` and `--limit 1`:
- Round one takes `issues` (1 hit held) and then `merge_requests` (2 held, which is `limit + 1`).
- The `notes` first list is the full page of system notes, and it drops to empty. D6 step 1 then forbids any list beyond a search's first, and no later round runs.
- Nothing else sends a request. GitLab's `complete` reads only for commit hits (D5), and `gitlab_wrapper.py` takes `project` from config.
- The requests are therefore the three first pages. The case fails an adapter that skips an all-dropped chunk, and it fails a driver that pulls past an empty first list.

### C1 — On GitLab, the general AC-3.1 example holds only with full notes pages
Severity: C
Location: design.md § Correctness Properties § AC-3.1 example; § D5 "Notes."
Defect: D5 counts the chunks over the items that `registry.pages` yields. Suppose a fake has a notes page before the last that holds fewer than `MAX_PER_PAGE` notes. Building one chunk then reads the next notes page before the driver takes any hit. A D5-conformant adapter would fail "no page after the one holding the extra hit" if the test author spreads the notes hits over such pages. The text does not tell the test author to avoid this.
Proposed-edit: in the AC-3.1 example, after "with the limit met on a later page", add "(on GitLab, every notes page but the last holds `MAX_PER_PAGE` notes, the chunk D5 counts)".

### C2 — The "exactly those three pages" oracle needs parent reads limited to the kept notes
Severity: C
Location: design.md § D5 "`gitlab_note_chunk_hits` reads each chunk's parents"; § Correctness Properties § AC-3.1 example
Defect: The new case passes only if no parent list is sent for a chunk whose notes all drop. D5 sets `iids` to "the chunk's distinct `noteable_iid` values of that kind" and does not say whether that is before or after the drops. An adapter that reads the parents of the chunk's notes before the drops sends `plan#list-all-project-issues` for system notes on issues, and so fails the case.
Proposed-edit: replace "with `iids` set to the chunk's distinct `noteable_iid` values of that kind" with "with `iids` set to the distinct `noteable_iid` values of that kind among the notes the drops keep; a kind with none sends no list".

CLEAN
