# Working on the FORMINDEX manuscript

- Follow the [section order](README.md) and tie quantitative sample claims
  to the [claim ledger](claim-ledger.yaml). Use the [sample verifier](../../Scripts/Verify_FORMIS_Sample.py)
  and the [offline workflow](../workflow.md#verify-the-retained-sample) to
  check record types, topic memberships, and JSON round trips. Keep the
  distinction between records and memberships visible in the results.
- Use the verifier's `--figure` output for the sample chart. Follow the
  [rendering guide](../rendering.md) to stage it in an isolated worktree and
  run the pinned Template render and validation stages. Inspect the combined
  PDF, HTML, validation report, and rendered provenance in that worktree.
- Keep the retained [reports](../../Reports/) as historical evidence. Report
  aggregate fixture results and follow the
  [FORMIS reuse guidance](../workflow.md#attribution-and-reuse).
