# FloodOpt systematic evidence review protocol

Version 1.0, 19 November 2026. Finalized after pilot searches and before production searches and screening. This is an unregistered protocol. The work uses PRISMA 2020 and PRISMA-S reporting, adapted to an engineering systematic evidence review. The review is conducted by one AI-assisted review process with specialist AI extraction assistance. It has no independent human double screening.

## Question and scope
How have computationally efficient and differentiable flood models been developed, validated and used to optimize urban drainage, and what limitations remain for FloodOpt?

RQ1. Which hydraulic approximations, numerical schemes and computational methods offer demonstrated accuracy and efficiency for surface flood modelling?
RQ2. How do process-based derivatives, adjoints and differentiable learned surrogates support calibration and design, and how are their gradients verified?
RQ3. How are surface flooding and drainage represented and optimized, with what objectives, constraints and validation?
RQ4. Which combinations of the above have actually been evaluated and what evidence supports a specific FloodOpt research contribution?

## Information sources and limits
Search OpenAlex title fields through its public API from 2000-01-01 to 2026-11-19. Save every response, page, query URL, timestamp and source count. Use targeted primary-source web/repository searches and backward/forward citation searches as supplementary identification. Record the latter as other methods rather than database searches. Pilot probes are saved separately and do not enter production counts.

Scopus, Web of Science and Engineering Village have not been searched through licensed interfaces. No coverage of those services will be claimed. Title-focused indexed retrieval and supplementary searches may miss terminology and unindexed work. Any source response/result ceiling will be reported.

## Eligibility
Include English full research reports published or first posted by cutoff, concerning at least one of the following:
- Computational surface hydraulic flood propagation, numerical verification or hydraulic model efficiency directly relevant to FloodOpt.
- Differentiable/adjoint hydraulic or hydrological-hydraulic models, learned flood surrogates or gradient-sensitive optimization of flooding/drainage.
- Urban drainage surface/sewer interaction, intervention design, sustainable drainage optimization or operational control with hydraulic/flood relevance.

Peer-reviewed research forms the primary evidence base. Identifiable preprints are eligible with their status and version/date stated. Reviews, methods standards, software manuals and general AD references support context and citation discovery and are not counted as independent primary experiments. Related reports of the same study are linked.

Exclude unrelated senses of flooding/differentiation/inertia; generic climate/medical/ecology/geological studies; pure hydrological prediction with no direct hydraulic/optimization relevance; commentary, abstracts/slides and inaccessible reports from full-text synthesis. List unavailable reports as not retrieved, not as read. Scope/date/type exclusions have a logged reason.

## Selection
Deduplicate by normalized DOI then identifier/title. Retain provenance of every appearance. Apply reproducible rule-assisted off-topic triage, then review candidate titles/abstracts and full-text eligibility. Preserve provisional uncertain decisions, report retrieval failures, and record a specific primary full-text exclusion reason. Counts must reconcile from saved records. AI assistance does not constitute independent human review. The eligible set will be evidence-led without a target number or positive-result requirement.

## Extraction and appraisal
Capture citation/version, study setting, equations, hydraulic processes, grid/time controls, wetting/drying, drainage, calibration/design variables, objective/units, constraints, derivative method/checks, benchmarks, data splits, comparator fairness, metrics/hardware, results, limitations and code/data availability. Page/section/figure/equation locators accompany material claims.

Use domain-specific qualitative appraisal for physical consistency, numerical verification, independent validation, gradient verification when relevant, optimization feasibility/cost and reproducibility. Mark not reported/unclear when evidence is absent. This is a bespoke engineering appraisal and not a validated clinical risk-of-bias scale. Avoid composite quality scores and treat poor reporting separately from demonstrated poor performance.

## Synthesis
Use structured narrative synthesis and evidence tables across hydraulics, differentiability, drainage/design/control and their intersections. Do not pool RMSE/runtime across incompatible cases. Consider quantitative synthesis only with matching outcomes and compatible designs. Discuss access bias, publication bias, preprints, missing negative results, terminology coverage, selection limits and the distinction between reported claims and independently reproduced evidence.

## Outputs
Word and PDF review, protocol/search appendices, screening register and exclusion log, evidence/appraisal tables, PRISMA flow/checklist and a DOI-backed reference library. Save all work within FloodOpt/literature_review. Identify missing access and reporting gaps without fabricating study counts or novelty.
