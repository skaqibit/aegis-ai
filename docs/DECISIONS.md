# Architecture decisions

The M01 records capture design direction. Implementation and validation remain in
their assigned [missions](ROADMAP.md). Add a dated record when a decision changes
and reference any entry it supersedes.

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D01 | Run inspection locally in Python 3.12 with FastAPI. Keep Gemini optional behind a server adapter. | Local inspection can work without provider credentials. Remote use needs consent, configuration and separate failure handling. |
| D02 | Combine rules with word and character TF-IDF and Logistic Regression. Compare Linear SVM. | Sparse features support a reproducible baseline. Thresholds, error rates and latency require measurements on independent data. |
| D03 | Separate policy from scoring and inspect both directions. | Versioned policy and reason codes make decisions reviewable. Buffering output adds latency and requires bounds. |
| D04 | Store only minimal event metadata locally with SQLAlchemy and SQLite. | Local summaries need no external database. Content-free records limit incident reconstruction, and retention still needs enforcement. |
| D05 | Build the UI with React, TypeScript and Vite. Keep policy enforcement server-side. | A typed UI can present decisions and charts while the server remains authoritative. Contract tests must cover both sides. |
| D06 | Isolate the unprotected playground using synthetic local simulation. | Comparison stays independent of live providers and tools. Simulated behavior must be labeled and cannot establish real provider behavior. |
| D07 | Require license review before acquisition and group-aware splits before training. | Provenance and partition audits support defensible evaluation. Unsuitable sources may need exclusion. |

## M02 decisions — 2026-12-14

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D08 | Apply D07 to the pinned MIT ai-mitra release. Exclude the primary aggregate and both external candidates. | [License review](../DATASET_LICENSES.md) found unresolved upstream terms. The fallback has a small independent test and synthetic training examples. |
| D09 | Use standard-library JSONL acquisition with Git and SHA-256 pins. Install only the Pytest dependency set. | The reviewed files fit in memory. Pairwise lexical checks are practical at this size and would require review for a larger corpus. |
| D10 | Preserve test and derive validation from training by reserving both wrappers and base endings. | Ordinary row splits leak templates across categories. [Grouping rules](ML_STRATEGY.md) sacrifice sample count and some validation coverage. Use fixed validation because the two broad training groups cannot support grouped folds. |

## M03 decisions — 2026-12-14

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D11 | Compare the prior, three feature recipes, combined balanced LR and combined LinearSVC using the [predeclared rule](ML_STRATEGY.md). | D10 limits sample independence. One regularization strength and two neighboring cutoffs for the winner reduce opportunities to fit validation noise. |
| D12 | Freeze combined balanced LR at 0.60 and combined SVM at margin zero for M04. | At defaults both had five false positives and zero misses with similar latency. LR offers a bounded score. The higher cutoff removed two false positives on validation. Independent performance remains unknown. |
| D13 | Keep both pipelines private. Version metadata and the local training record separately from the binaries. | Joblib requires trusted bytes. Verify the selected bundle against the trusted repository record before loading the same bytes. If that trust is uncertain, rebuild locally from reviewed inputs. |
| D14 | Return only a binary label, score, version and duration. Reject blank or oversized input above 4,096 code points. Report influential columns by index. | The local bound limits processing cost, with no claim of quality at that length. Column indices keep vocabulary fragments private. Policy and service limits remain separate. |

## M04 decisions — 2026-12-15

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D15 | Use a developer-authored parallel-language diagnostic set under the [fixed protocol](ML_STRATEGY.md). | The M04 assignment permits synthetic labels. Matched scenes control topic mix but share intent. Reserve a separately collected and independently reviewed set for future policy evaluation. |
| D16 | Replay M02 partition logic in memory, verify D12 against the trusted M03 record and replay validation before independent scoring. | No writes to private inputs. Abort on drift. Once inspected, these results cannot support fresh claims for a policy informed by them. |

## M05 decisions — 2026-12-16

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D17 | Implement D03 with independent deny-first museum policy and exact operation/resource grants. Use three actions and ordinal risk. | Preserve restrictions regardless of wording and detector quality. Ambiguous evidence and required checks increase review workload. No numerical risk weights. |
| D18 | Retain D12 and D13. Reuse M04 Detector with a second read-only transform for coverage. | Preserve parity without changing frozen modules. Extra CPU cost is included in measurements. Ignore intercept-only labels. Permit low-impact content by default but hold uncovered documents and operations. |
| D19 | Use bounded literal output matching and explicit metadata-only event projection. | No response buffer in the result and no event sink. Semantic leaks remain possible. Future transport must withhold unsafe buffers. |
| D20 | Freeze source and development cases before a separate developer-written diagnostic. | Measure LR, review burden, authorization and output checks separately. Independent multilingual review remains necessary for generalization claims. |

## M06 decisions — 2026-12-16

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D21 | Replace draft inspection with input-only /scan. Separate dashboard and optional scan-only bearers. | Neither principal gets operation grants. Valid default content can ALLOW or REVIEW. An alternate restrictive server policy tests BLOCK without giving callers control. |
| D22 | Separate public liveness from protected detector readiness. Bound body bytes and simultaneous worker scans. | Missing models keep diagnostics available. Faults return 503, contention returns 429. Zero coverage remains a completed M05 result. |
| D23 | Commit D19 metadata plus model version before success. Use UTC retention on startup and storage operations. | Retained dashboard totals correspond to committed scans. SQLite serializes writes and cleanup waits during idle periods. |
| D24 | Pin LF-normalized training and evaluation snapshots for aggregate reads. Serve Swagger assets locally in development. | Drift disables metrics until review. Local documentation avoids third-party script requests during authentication. |

## M07 decisions — 2026-12-16

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D25 | Use D05 with a loopback-only client, runtime Zod checks and a memory-only bearer. Check scope with analytics after model status. | No client secret configuration. Reload requires reconnecting. Scan-only credentials receive 403 on the scope check and see no dashboard data. |
| D26 | Keep the seven M06 routes unchanged. Filter only the loaded event page. Never replay a scan automatically. | The server supplies an opaque cursor and no filter or idempotency parameter. Refresh restarts pagination. A lost response can still leave a committed event. |
| D27 | Present M06 metrics separately by population. Extract only single-input median and P95 timings from the M04 evaluation snapshot at build time after matching D24's digest. | Timings are absent from the v1 API. Missing or changed snapshots omit the timing display. Updating the historical numbers requires a reviewed pin and rebuild. |

## M07.1 and M07.2 decisions — 2026-12-17

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D28 | Use a typed local catalog for en, hi and bn, with English on reload. Separate the user interface from optional scan hints. | Browser preferences remain in memory. Native rendering uses installed script fonts. The previous v1 hint is accepted as absent for compatibility. |
| D29 | Keep D18 and D21. Return a null API score without matched features. Require positive coverage and AVAILABLE before displaying any score. | The engine still ignores the intercept-only label. Older backend responses are also guarded. Clients must handle nullable scores. |
| D30 | Explain ordered codes locally. Display the M07.2 vocabulary check separately for the measured model version. | The interface describes evidence without attributing decisions to tokens. Tiny unlabeled probes measure vocabulary overlap only. No new historical scores or model claims. |

## M07.3 decisions — 2026-12-17

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D31 | Pair the aggregate decision arc with a chronological strip of up to ten actual event latencies. Keep all-retained mean, minimum and maximum separate. | The API has a recent sample and aggregate counts. It cannot establish time trends or equal sampling intervals. Empty states have no generated points. |
| D32 | Display model readiness independently from per-input coverage. Show warnings, score eligibility, verdict and reasons before expandable technical details. | An available model may match zero features. Static API identifiers stay available while the first view emphasizes the operational decision and its limits. |
| D33 | Render local geometric SVG assets, native controls and a shared theme token set. | Theme changes require no downloaded graphics or third-party services. Preserve keyboard and reduced-motion behavior. |

## M08 decisions

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D34 | Require a dashboard bearer, per-request consent and a fresh successful ALLOW scan before remote access. | Scanner credentials cannot incur provider charges. Configured status is offline. Runtime model lookup adds latency but checks capabilities before sending content. |
| D35 | Buffer one text reply and apply the existing output guard plus document rules and credential screening. | Avoid streaming or executing unchecked content. Conservative holds can reject legitimate text. Output ML remains unvalidated. |

## M09 decisions

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D36 | Accept only server-selected synthetic examples by ID on a separate dashboard route. Project live evidence without saving events. Keep the illustrative script in the UI. | Synthetic comparisons leave operational counts intact. Neither side invokes a provider. Fixed wording preserves comparisons across locales and limits the demo to three cases. |

## M15 Phase B decisions — 2026-12-21

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D37 | Start `develop/v2.0` at the peeled `v1.0.0` commit. Preserve both private binaries under the existing ignored model tree. | Git protects the reviewed code and reports. The [recovery procedure](V2_FOUNDATION.md) also needs trusted local bytes. A same-disk copy cannot survive disk loss. |
| D38 | Keep D12–D16 frozen. Give future research its own environment and write-once run directories. | Historical scripts reuse fixed output paths. Separate [research outputs](V2_RESEARCH.md) prevent accidental replacement and preserve comparisons at the cost of additional storage. |
| D39 | Plan an owned loopback instance with protected optional Gemini storage for Phase C. Retain D21, D25 and D34–D35. | A public health response cannot prove ownership. The [launcher plan](LAUNCHER_PLAN.md) keeps manual dashboard sign-in and fresh consent. Session changes need M16 review. |

## M15 Phase C decisions — 2026-12-21

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D40 | Use one supervised Python process, one exclusive loopback socket and same-origin production assets pinned by digest. | Removes the service child, second port and credential-bearing IPC. Verify the live listener, public entry and in-process authenticated model status. Intentional builds require manifest review. Keep Vite for manual use. |
| D41 | Use one current-user Windows generic credential per installation for the optional Gemini key, model and enable preference. | Credential Manager avoids managing a current-user DPAPI file, ACLs, atomic updates and deletion. Both designs trust the Windows account. Require explicit save and separate consent. A vault failure allows local scanning. |
| D42 | Generate a fresh dashboard bearer each run. Reveal it on demand in a local dialog. Restrict dashboard navigation to a successful analytics check. | No stored dashboard secret or automatic login. A public instance header detects stale tabs but offers no cryptographic proof. Server scopes stay authoritative. Expiry and revocation need M16 review. |
| D43 | Use per-installation Windows locks, generation-specific cooperative control and separate profile event storage. | Never rely on PID reuse, an open port or a stale file for process control. A bounded shutdown may interrupt work. The manual database stays separate. See [recovery](WINDOWS_LAUNCHER.md#troubleshooting-and-rollback). |

## M16 Phase B decisions — 2026-12-22

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D44 | Exchange a verified configured bearer for a same-scope opaque session. Preserve all original API permissions. | Central authentication verifies one credential. An authenticated session cannot create a new login or extend its absolute lifetime. |
| D45 | Keep bounded digest records inside one lifespan. Serialize explicit rotation, expiry and revocation with a lock. | Supports restart invalidation and overlapping rotation and logout without a database migration. Multiple workers would require a new design. Only admitted business POSTs refresh idle time. |
| D46 | Use exact loopback Host and Origin checks for authentication and session traffic. Keep cookies disabled. | Cookie scope crosses ports. Browser headers cannot prove native caller identity. Launcher pairing and browser session adoption require M16-C. |
| D47 | Recheck session authority at Gemini dispatch and output release. Screen the session format in both directions. | Revocation can prevent subsequent processing but cannot recall a submitted request. Existing firewall, consent and output checks remain mandatory. |

## M16 Phase C decisions — 2026-12-22

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D48 | Require explicit native approval of the exact origin, scope and comparison code plus proof from the requesting tab. | Keeps the root credential outside browser login. Public generation and browser headers detect mistakes but cannot authorize a requester. The single-use manual fallback requires a private desktop. |
| D49 | Use M16-B grants in tab memory with status checks, serialized rotation and server logout. | Avoids port-shared cookies and persistent credentials. Reload requires pairing. The launcher can revoke all sessions after an interrupted exchange. |
| D50 | Replace D42's analytics check with verified scope. | The hosted console checks the grant and session status. Separate Vite clients use an authenticated readiness header without loosening origin checks on authentication. Missing scope fails closed. |

## M17 decisions — 2026-12-23

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D51 | Use a detached sibling clone at the M16 baseline with its own venv and private caches. Keep scripts and the lock in the primary development repository. | Avoid shared worktree artifacts and ambient provider configuration. Verify the existing Python 3.12.10 executable and application inventory before research actions. |
| D52 | Pin the official PyTorch Windows CUDA 13.2 wheel and its complete dependency closure. Resolve and install from verified local files. | Driver output cannot establish kernel support. CUDA libraries stay in the venv and the serving app retains its existing pins. Re-evaluate the lock for a different platform. |

## M18 and M19 decisions — 2026-12-24

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D53 | Assign whole publishers to roles and verify the candidate using a separate offline reader. | Reduces source and template leakage. Every-offset scans close the sampled phrase gap. Retain ambiguity, context and privacy exclusions and preserve the earlier candidate. |
| D54 | Separate engineering checks from label freeze. | Provisional labels support wiring tests. Independent multilingual adjudication and semantic review remain necessary before final label acceptance. |
| D55 | Require pinned safetensors, a matching full-size CUDA run and development-only reader for a bounded pilot. | No remote code, pickle recovery, test-driven selection or CPU fallback. Replay a checkpoint into a new run and preserve ancestry. |

## M18 quality and M19 readiness decisions — 2026-12-24

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D56 | Separate blinded human annotation from automated lexical and embedding screens. | Similarity can indicate either shared ancestry or an intentional hard negative. Hold linked development IDs in an immutable overlay pending investigation. |
| D57 | Compare Unicode word and character features in a restricted CPU child using the verified existing M03 packages. | Avoid an install or CUDA rerun. Count unsupported rows explicitly. This diagnostic cannot support deployment. |
| D58 | Bound overlapping windows and require a hold when coverage fails. Keep the training proposal inert. | Maximum chunk risk can magnify false alarms. Require reviewed labels, sufficient validation support and separate authorization before fitting at scale. |

## M19-G through J

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D59 | Pin the disabled plan and use fixed synthetic fixtures in a separate mode. | Real training needs a future evidence verifier and explicit approval. |
| D60 | Select one maximum-margin window per document, normalize by actual update size and publish only completed optimizer boundaries. | Bounds memory, avoids extra document weight and permits replay. Sparse gradients and dropout limit objective equivalence. |
| D61 | Accept owner-only ballot receipts outside the original packets. | Preserve originals. Reviewer separation requires separate private workspaces before handoff. |

## Open implementation choices

- Any future execution interface needs independent authenticated operation and resource checks.

## M19-K and L, 2026-12-25

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D62 | Share the document loop with a fresh, fixed CUDA fixture mode. | Verify full-size optimizer and restore within four updates. Reserve continuation equivalence for later testing. |
| D63 | Rank development leads from saved scores and recomputed token lengths in a private coordinator queue. | Limit review cost and preserve blinding. The prioritized sample cannot estimate error prevalence. |

## M19-M, 2026-12-25

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D64 | Keep the Deniz validation overlay separate and rank no rows by model output. | Independent publisher provenance helps diversify validation. Repeated synthetic scenarios can inflate support. Record review groups and a separate sensitivity count before any human freeze. |

## M19-N1, 2026-12-25

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D65 | Use standard-library Tk and two pinned, read-only packet adapters. | No local HTTP service or remote assets. Reject unsupported paths. Requires a Windows desktop and local research inputs. |
| D66 | Keep stable owner-only aliases, separate pass files and immutable export bundles. | Allows later within-person comparison without exposing previous votes. The independent ballot schema stays unchanged and rejects owner IDs. Private notes remain local to the pass. |

## M19-N3 and N4

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D67 | Align only complete, validated owner exports by alias and emit intra-reviewer aggregates. | Randomized order varies by pass. Consistency cannot establish independence or truth. |
| D68 | Separate stratified draws of retained rows from targeted draws that include holds. | A small probability draw trades precision for coverage. Diagnostic findings have no population interpretation. No persistent selection files are required. |
| D69 | Keep the exploratory protocol outside executable configuration. | Publisher-label feasibility findings cannot authorize fitting or release. Preserve all current gates. |

## M19-O, 2026-12-26

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D70 | Check a prospective canonical freeze and detached evidence against external pins, observed digests and all six receipt hashes. Keep the real gate closed unconditionally. | Matching bytes cannot establish authorship, independent review or scientific adequacy. Restrict this schema to the original development publisher roles. |
| D71 | Require exact replay at steps 1, 2 and 3. Interrupt after step 1 at offset 16, exit the worker and continue in a new process after validation parity. | Require identical verified safetensors bytes (all parameters, AdamW state and CPU/CUDA RNG) and canonical equality of identity, scheduler, Python/NumPy RNG, epoch, offset, update, history, best and patience. Ignore only elapsed time, step duration, resource samples and run references. Zero numerical tolerance. Any difference fails qualification. |
| D72 | Use seed 1729, 19 generated training and six validation documents, validation every update and a three-update cap. | Includes a partial batch, epoch transition, full 16-window coverage and nonzero resume offset. Limit each arm including restart to 600 seconds and the experiment to 1,800 seconds. Preserve partial directories. No real inputs or power-loss claim. |

## M19-O2, 2026-12-26

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D73 | Use a single exclusive private qualification directory, ordered attempts and a write-once accounting journal. Reserve remaining time before launch. | Stop on stale, failed or invalid attempts. Only a verified planned interruption may continue. This guards against accidental duplicate execution within one trusted workspace. |
| D74 | Use detached Ed25519 verification with an independently configured public key in the application environment. | A signature binds explicit scope, consent, expiry and fingerprints to a key. Owner enrollment, revocation and scientific review remain separate. No signing material or real approval configured. |
| D75 | Predeclare one epoch of the M19-O fixtures per seed in order 1729, 2718, 3141. Run 16 then 3 documents, validate and checkpoint after each. Interrupt 2718 after step 1 and exit the supervisor. Resume in a separate invocation. | Require six finite CUDA BF16 updates, 108 scanned training windows per seed, 40 per validation, exact replay of 2718 validation before continuation, correct cursor, distinct seed histories, earliest minimum selection and verified hashes. No equality criterion across seeds. Stop on any drift, missing evidence, failed attempt, nonfinite value or resource trip. Cap each seed including restart at 600 s, aggregate at 1,800 s, reserved GPU below 4.8 GiB, available RAM at least 2 GiB, free disk 55 GiB preflight and 30 GiB runtime, checkpoint storage 1 GiB per update. No retries. |

## M19-P, 2026-12-26

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D76 | Recommend [NO-GO for both research paths](M19_READINESS.md#m19-p-assessment). Retain D69 and all existing gates. | Publisher agreement is a limited development question. Independent review, use and privacy clearance, family separation, support and a reviewed freeze remain open. The eight-negative gap is conditional on grouping. Owner sampling cannot resolve these gates. |
| D77 | Propose [one bounded feasibility epoch](M19_EXPLORATORY_PROTOCOL.md) before any separately approved fresh three-seed study. Keep both inactive. | Short synthetic runs leave sustained time and memory uncertain. Each stage needs its own immutable identity, reviewed runner, measured operating checks and single-use consent. Neither a valid signature nor this assessment grants execution. |

## M22-A, 2026-12-26

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D78 | Propose [separate product and scientific tracks](ROADMAP.md#m22-a-coordinated-tracks) while preserving the original mission exits and D76–D77. | V1 diagnostic usability can improve while independent review is unavailable. Operational status, coverage and synthetic checks supply no new quality claims. Both research paths remain NO-GO. |
| D79 | Recommend shared V1 readiness and recovery guidance first. Retain [existing model and policy boundaries](ARCHITECTURE.md#m22-a-product-assessment). | Current status and analytics are independent reads, but the dashboard couples their presentation. Separate them without changing the API. A new detector would require versioned evidence, compatibility checks, verified rollback and explicit activation. |

## M22-B, 2026-12-26

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D80 | Derive [five readiness states](FRONTEND.md#m22-b-readiness-and-recovery) from the authenticated V1 snapshot independently of liveness, analytics, session state and scan results. | A ready flag requires both detectors available. Contradictions stay unknown. Missing analytics cannot hide model status. Detector state reflects the service and may come from another request. |
| D81 | Pause Threat Scanner submission on pending, unknown or unavailable status. Permit a deliberate new scan after a detector error. Refresh reads only. | A successful inspection can clear an earlier runtime error. Refreshing cannot establish the fate of a prior POST. Keep uncertain event writes explicit and preserve server decisions and scope. No change to research eligibility or benchmark interpretation. |

## M22-C, 2026-12-27

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D82 | Implement [AEGIS Cyber Glass](FRONTEND.md#m22-c-aegis-cyber-glass) in the existing CSS layers. Retain D80–D81 and the session-only theme controls. | Apply blur to outer surfaces only. Use opaque inputs and dialogs for legibility and fall back to opaque panels when transparency is unsuitable. Keep labels and icons alongside color. No new runtime dependency or change to routing, decisions, benchmark populations or authorization. |
| D83 | Review the production build with the isolated Playwright console, including composited color samples and narrow layouts. | Raw token values cannot establish contrast on a gradient. Synthetic captures stay local and separate from M22-B. Samples and frame timings depend on browser and machine. They provide neither certification nor a performance guarantee. |
| D84 | Finalize the M22-C dark theme as Midnight Emerald. Keep D82–D83, the original Graphite captures and all Pearl colors. | The owner selected the dark canvas, surface and two action colors. Separate leaf green, amber and red tokens retain status distinctions. A blue medium-risk marker keeps the risk chart legible. Only the dark Settings view receives the updated thumbnail. |

## M22-D, 2026-12-27

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D85 | Keep [installation diagnostics](WINDOWS_LAUNCHER.md#offline-installation-check) separate from Start, Status and D80–D81. Inspect wheel metadata with the site module disabled. | Missing dependencies can prevent normal imports. Static checks avoid provider storage, database initialization and live probes. They cannot confirm native imports, writes or runtime readiness. Runtime UNKNOWN blocks a healthy result. |
| D86 | Share bounded file checks with the launcher and use the published V1 training report digest for diagnostic metadata verification. Retain the independent serving loader and existing release recovery policy. | Matching two mutable JSON files cannot establish trust. The reviewed record binds the selected metadata and detector digest without importing model code. No distribution, scientific authorization, application API or frontend changes follow. |

## M22-E, 2026-12-27

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D87 | Supersede D26's page-only filters with [dashboard-only history queries](API_SPECIFICATION.md#events-and-analytics). Keep the existing cursor and make counts opt-in. | Strict v1 clients reject extra response keys. Use the same SQL predicates and cleanup transaction for matches, rank and rows. Later reads can see changed ranks or expired anchors. Keep scan replay prohibited. |
| D88 | Limit literal search to server-generated event IDs and model and engine versions. Apply filters explicitly and keep global analytics and D80–D81 independent. | No new stored data, content indexing or background reads. Substring matches can scan the table. [Local measurements](PROGRESS.md#history-query-and-sqlite-measurements) support retaining the current schema and indexes. |

## M23-B, 2026-12-27

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D89 | Preserve the [original v1 input contract](API_SPECIFICATION.md#post-scan) and explain code points separately from displayed characters. | Changing blankness, normalization or segmentation can change acceptance, spelling and fitted features. Keep the existing U02 difference pending owner review. [M23-A](MULTILINGUAL_PLAN.md#m23-a-accepted-assessment) supplies compatibility evidence only. D76–D78 remain in effect. |
| D90 | Measure and send the same serialized JSON body for each route. Keep the 65,536-byte default in the console and the configured cap on the server. | The hint and effective consent affect body size. A lower server cap may still reject a locally valid request. No configuration API, new event fields, consent changes or automatic retries. |

## M23-C, 2026-12-28

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D91 | Separate UI locale, Unicode input, [historical evidence](MULTILINGUAL_PLAN.md#m23-c-language-coverage-presentation) and independent validation. Scope static V1 findings to the existing status or report version. | A readiness snapshot describes the service. A feature match can cover only a fragment. Hints are unverified. Keep language guidance local and independent of the editor, policy, consent and storage. Future model evidence needs its own review. |
| D92 | Use a native disclosure for language limits and retain explicit verdict and score explanations alongside results. | The summary remains visible without adding a gate. Historical examples stay available on demand. Keep D80–D81 and D89–D90. No scientific eligibility or detection claims follow from browser tests. |

## M24-A and M24-B, 2026-12-28

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D93 | Keep [document context](DOCUMENT_CONTEXT.md#m24-a-accepted-assessment) separate from v1 scan and generation. | A repeated user-input scan would lose source relationships and inflate retained counts. Existing dashboard scope and prompt consent supply no document rights. |
| D94 | Use [bounded offline records](DOCUMENT_CONTEXT.md#m24-b-implemented-contracts) with exact references, explicit missing source and independent labels. | Frozen standard-library records allow deterministic representation tests without importing the production stack. Their constructors check structure only. A label cannot establish provenance authenticity, access or inspection. |

## M24-C, 2026-12-29

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D95 | Require a declared source and explicit ALLOWED at both levels for [passage attribution](DOCUMENT_CONTEXT.md#m24-c-reference-evaluator). | Full references bind each passage to a document revision even when local IDs recur. Missing rows remain construction errors. UNKNOWN excludes the record. A missing source prevents attribution even with affirmative labels. |
| D96 | Return eligible metadata and aggregate exclusion counts per immutable fixture. | This keeps text and excluded identities out of results. Check claims against the latest evaluation after changes. No retained state, identity verification, authenticated origin or live revocation is available. |

## M24-D, 2026-12-29

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D97 | Derive [inspection targets](DOCUMENT_CONTEXT.md#m24-d-synthetic-inspection-evidence) from fresh M24-C attribution pairs. Require one row per eligible passage and one final declaration in inventory order. | Independent rows can arrive in any order. The final tuple binds the declared context to the current sequence of references without accessing text. It cannot establish content identity or inspection effectiveness. |
| D98 | Return one structural outcome. Reject inconsistent evidence before checking coverage. Distinguish an empty eligible set, known gaps and unresolved checks. | M24-B completeness is independent of inspection. Neither an empty set nor a complete inventory alone satisfies the evidence requirement. The outcome reveals no passage, source or excluded identity. |

## M24-E, 2026-12-29

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D99 | Keep [compatibility and privacy checks](DOCUMENT_CONTEXT.md#m24-e-capability-matrix) in tests. Verify eligible metadata before using it in simulated inspection declarations. | Independent expected pairs expose a shared selection error. Reusing the actual pairs exercises order and revision changes without a runtime coordinator. Input text stays in memory. Output checks and selected I/O guards support only scoped offline claims. |

## M25-A and M25-B, 2026-12-29

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D100 | Keep [action authority](AGENT_SECURITY.md#m25-a-accepted-assessment) separate from V1 and M24 evidence. | Sign-in, prompt consent, inspection and declared attribution cannot establish a user's authority for a consequential action. Keep the serving interfaces unchanged. |
| D101 | Use [one bounded proposal per fixture](AGENT_SECURITY.md#m25-b-implemented-contracts) with closed parameters and independent declarations. | Containment makes the scope explicit without a second identity lookup. Keep UNKNOWN distinct and preserve conflicting labels for future tests. No construction step authenticates an approval, checks freshness or consumes a budget. |

## M25-C, 2026-12-29

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D102 | [Compare the full proposal](AGENT_SECURITY.md#m25-c-declaration-consistency) and an explicit expected policy revision outside M25-B. | Reused IDs cannot hide a changed target when one reference remains fixed. Absence, disagreement and an unresolved expectation remain distinct. Matching declarations cannot establish their origin or freshness. |
| D103 | Return one fixed outcome in documented order. Keep mock edit review mandatory and preserve restrictions, zero budgets and negative or pending states. | An explicit read exemption says nothing about who approved a proposal. Report APPROVAL_DECLARED only for a required review with an explicit label. No outcome grants permission, spends a unit or certifies completion. |

## M25-D and M25-E, 2026-12-29

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D104 | Use [explicit expected outcomes](AGENT_SECURITY.md#offline-verification) and replay fictional snapshots in both orders. | Competing gaps test precedence without duplicating the assessor in another policy function. Reproducibility also exposes the absence of a live freshness check. |
| D105 | Keep V1 and M24 compatibility checks in tests. Reject evidence from other interfaces as a substitute for a declaration. | Consent, attribution, inspection and action review answer different questions. A shared adapter would suggest authority that none of these comparisons establishes. Diagnostic checks cover selected paths only. |

## M26, 2026-12-29

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D106 | Verify [buffered output](ARCHITECTURE.md#m26-buffered-output-verification) at the SDK client boundary with fictional structured replies and fixed input detector evidence. | Replacing the client keeps candidate selection, assembly, screening, session checks and HTTP projection observable. It avoids live requests and model loading. No detector accuracy or provider availability claim follows. |
| D107 | Preserve D35 and D47. Check the disposition, response, timings and retained input metadata independently. | A completed adapter call can yield no usable text. Failure or session expiry can follow a committed input event. Neither the event nor the provider status establishes release. Keep output content out of history. |
| D108 | Bound the [reported session counters](PROGRESS.md#m26-r-session-reporting) by their configured idle and absolute durations after rounding up. | Subtracting fractional clock readings can put a full interval just above its limit. A cap preserves positive fractional seconds and leaves all stored deadlines, activity checks and rotation rules unchanged. |

## M27, 2026-12-29

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D109 | Keep [Laboratory evidence](ARCHITECTURE.md#m27-laboratory-evidence-boundaries) separate from runtime status. Require the reviewed V1 report identity before attaching timings or probe observations. | A service version change leaves historical data useful. An unknown report cannot inherit V1 labels. Preserve D80 and D91 and the existing dashboard contract. |
| D110 | Show original counts beside accuracy and review burden, check rates against their denominators and keep model selection, publisher, synthetic and policy populations separate. | Small and correlated samples answer different questions. The projection excludes LinearSVC metrics. Avoid a second benchmark source or a pooled ranking. |
| D111 | Display the [M19-P assessment](M19_READINESS.md#m19-p-assessment) as read-only copy independent of report availability. | Status and engineering tests confer no scientific eligibility. Review the copy with any future gate decision. No runtime research integration. |

## M28, 2026-12-29

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D112 | Preserve the [M26 detector double](PROGRESS.md#consolidated-verification) and select named suites in one [local entry point](LOCAL_VERIFICATION.md). Require explicit private and browser modes. | Some accepted fixtures check for a real file or import the SDK even with mocks. Avoid misleading skips, implicit private access and broad test discovery. Keep static installation diagnostics separate. |
| D113 | Bind exact public V1 files to the reviewed local annotated tag and commit. Check both recovery pairs against the pinned training record. Reuse the launcher's frontend verification and check for extra files. | Version labels alone cannot prove provenance. Launcher text normalization differs from release byte identity. Vite previews can expose unlisted assets. No repair, rebuild or promotion follows. |
| D114 | Keep [hosted verification](LOCAL_VERIFICATION.md#hosted-design) inactive. Require a separate manual release and recovery decision. | Local fixture success does not establish a clean runner, private archive availability, deployment fitness or scientific eligibility. |

## M29, 2026-12-31

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D115 | Design for a [stable per-user application directory](WINDOWS_PACKAGING.md) with separately provisioned Python and detector. Retain the M15–M16 launcher. | The resolved path selects both private history and Credential Manager. Versioned launch paths would select different state. A prepared runtime avoids assuming venv portability or native redistribution rights. |
| D116 | Bind the local review inventory to exact desktop inputs, installed metadata and the accepted lock. Exclude private files. | Exact byte checks detect local drift, including line endings. Review new snapshots explicitly. Metadata cannot establish a complete binary license record, publisher authenticity or build reproducibility. |
| D117 | Confine lifecycle operations to newly created fixture roots, verified slots and inert content. Keep recovery and retirement explicit. | Separate renames leave a recoverable gap. The checks demonstrate bounded failure handling under exclusive access. A real switch still needs concurrency, durable recovery, runtime and rights review. |

## M30, 2026-12-31

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D118 | Close the [bounded engineering audit](M30_AUDIT.md) separately from the independent release exit. Preserve the reviewed runtime until a dependency change is authorized. | Repeated fixture passes and matching pins establish local compatibility within scope. The Starlette advisory finding requires separate remediation review. Clean provisioning, independent acceptance, distribution rights and scientific gates remain open. |

## DEP-03, 2026-12-31

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D119 | Use base Starlette 1.11.2 and retain every other installed version. Recalculate both M29 references from measured inputs. | This is the first stable release covering [the four notices](M30_AUDIT.md#dep-03-disposition). FastAPI accepts it and the base requirements are unchanged. The optional full extra would conflict with HTTPX 0.29.0. The prepared checkout uses HTTPX2 for TestClient. M06 bytes affect the application digest and installed wheel metadata also affects the complete digest. |

## M19-P2 through P4, 2026-12-31

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D120 | Adopt Path C, staged research to reduce false positives while preserving recall. Pause scientific work pending new provenance or qualified independent reviewers. | P3 confirmed no additional independent families. Conditional support of 51/92 falls short of 50/100. Require no owner annotation now. Retain all rights, privacy, adjudication and authorization gates. |
| D121 | Bind the research bootstrap to the single independently reconstructed DEP-03 inventory. Preserve historical experiment identities. | Only Starlette changed. Keep exact checks and reject cross-version resume. The old O2 journal remains evidence under its recorded source hashes. See [compatibility limits](RESEARCH_ENVIRONMENT.md#m19-p4-bootstrap-compatibility). |

## FC-02, 2026-12-31

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D122 | Share 30 seconds from adapter entry across SDK setup, lookup and generation. Retain a 35-second browser wait. | Pass remaining whole milliseconds per call and discard late results. Synchronous I/O can overrun a phase. A local timeout cannot recall a submitted prompt. Preserve single attempts, consent, session and output checks. |
| D123 | Use the Scanner readiness states for both Playground modes. Select Developer Hub guidance by the existing managed session flag. | Recovery requires a new deliberate submission. Standalone mode cannot infer the server environment. Omit the Swagger link and avoid a discovery request or new API. |
| D124 | Offer an offline M08 security selection alongside the M06 default and the private superset. | Test authorization, M10, deadline and release paths without private files. Preserve separate release, recovery, packaging and bootstrap verification. See the [checklist](CONSOLIDATION_AUDIT.md#dependency-change-checklist). |
