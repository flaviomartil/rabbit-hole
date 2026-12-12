# Rabbit Hole Worked Examples

## Example 1: Resolving Hardware Regime Conflicts

**Command**
```bash
rabbit trace "Does sparse neurosymbolic retrieval improve factual precision without latency regression across hardware regimes?" --format markdown
```

**Expected Output Structure**
1. **Burrow Map DAG**: `Q1` (root) -> `Q2` (regime split), `Q5` (retraction audit); `Q2` -> `Q3` (moderating variable), `Q4` (duplicate workshop check).
2. **Conditioned Clusters**:
   - `edge-npu-8gb` (`supporting`): L2-resident sparse lookups cut unsupported citations by 41.2% when memory bandwidth exceeds 68 GB/s (`DOC-01`, `DOC-16`, `DOC-23`).
   - `legacy-cpu-4gb` (`contrasting`): DDR3 21 GB/s bandwidth causes 3.4x tail-latency regression (`DOC-02`).
   - `datacenter-h100` (`conditional`): HBM3 > 3 TB/s masks overhead when batch size < 32 (`DOC-03`).
3. **Moderating Variable Uncovered**: `memory-bandwidth`.
4. **Dead End Detector**: `Q4` (workshop duplicate echoes) is penalized for low novelty and halted on marginal-gain saturation.

## Example 2: JSON-LD Export with Provenance Digest

```bash
rabbit export --format jsonld > receipts.jsonld
```

Produces `@context`, `@type: "rh:BurrowInvestigation"`, `rh:provenanceSha256`, `subquestions`, `clusters`, `decisions`, and `unsearched_exclusions`.
