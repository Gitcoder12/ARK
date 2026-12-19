# ARK research attribution and originality policy

**Status:** Project-wide policy for research-informed design, implementation, and public communication.

ARK studies existing research to improve its methods. It must never present another person's theory, method, code, dataset, benchmark, writing, or experimental result as an ARK invention.

## 1. Research lineage

When a paper, researcher, open-source project, benchmark, or dataset materially informs an ARK module, record:

- **Original source:** canonical paper, DOI/arXiv record, official project, or dataset page.
- **Creators:** all authors or maintainers, in the source's published order where applicable.
- **Contribution:** a precise description of what the source contributes.
- **ARK connection:** the module, experiment, design decision, or open question it informs.
- **Use status:** one of `studied`, `informed-design`, `proposed`, `implemented`, `tested`, or `independently-reproduced`.
- **Our work:** the specific ARK implementation or experiment, linked to code and test evidence where it exists.
- **Limitations:** what the source or ARK evidence does not establish.

Do not add a name merely for prestige. Explain the technical connection.

## 2. Attribution rules

- Credit every co-author; do not attribute collaborative work to one prominent author.
- Link the canonical source and distinguish preprints, peer-reviewed papers, workshop papers, technical reports, blogs, and software.
- Preserve the original title, author order, publication status, and licence information.
- Cite software creators and current maintainers separately when they differ.
- Cite datasets, benchmarks, and third-party implementations independently of the papers that introduced them.
- Do not imply that a researcher, institution, company, project maintainer, or author endorses, advises, funds, or collaborates with ARK unless that relationship is explicit and verifiable.

## 3. Original implementation and licensing

- Prefer independent implementations based on published descriptions when that is appropriate.
- Do not copy source code, documentation, diagrams, datasets, or substantial text without checking the applicable licence and permissions.
- When reusing code or assets, preserve required notices, attribution, licence files, and modification notices.
- Record the upstream project, exact version or commit, licence, modifications, and local tests for reused components.
- A public paper does not automatically place its accompanying code, figures, or dataset in the public domain.
- Do not disguise copied code through renaming, formatting, or superficial rewrites.

## 4. Evidence and implementation status

Use these labels consistently:

| Status | Meaning |
|---|---|
| Studied | Read and assessed the cited work; no implementation implied. |
| Informed design | A design decision was influenced by the source; no reproduction implied. |
| Proposed | A future ARK experiment or capability is specified but not built. |
| Implemented | ARK code exists; this alone does not imply correctness. |
| Tested | Relevant automated or experimental tests have run; report the exact scope and result. |
| Independently reproduced | ARK independently reproduced a stated result under documented conditions. |

Never describe a proposed extension as an existing feature. Never call a result independently reproduced without matching the source's relevant conditions and reporting deviations.

## 5. Public claims and reproducibility

For every public technical claim:

- Link to the implementation, experiment, test, or primary source that supports it.
- Record model/provider and exact revision, configuration, data provenance, random seed, software versions, and execution command where relevant.
- Include baselines, controls, failed runs, uncertainty, and known limitations.
- Separate observed measurements from interpretation and hypotheses.
- Do not use a model's generated explanation or chain-of-thought as ground truth for its internal computation.
- Do not claim that behavioural tests establish hidden intent, mechanistic understanding, or real-world safety.
- Do not inflate test counts, benchmark results, readiness percentages, or research novelty.

## 6. Module-level research mapping

Each research-informed module should link to a short research note or entry describing:

1. The original contribution and its creators.
2. Why it is relevant to this module.
3. What ARK independently built or changed.
4. Evidence that the ARK implementation works.
5. What remains proposed or unknown.

If no material external research informs a module, do not manufacture a citation.

## 7. Review checklist for public changes

Before merging a research-related change, reviewers should verify:

- [ ] All authors and creators are credited accurately.
- [ ] Source type, venue, date, and publication status are correct.
- [ ] Third-party code and assets have compatible licences and notices.
- [ ] Existing ARK functionality is distinguished from proposed work.
- [ ] Original ARK contributions are described narrowly and supported by evidence.
- [ ] Tests or experiments cover the changed behaviour.
- [ ] Claims do not imply endorsement, affiliation, or collaboration.
- [ ] Limitations and negative results are not hidden.

**Principle:** Learn openly, attribute precisely, implement independently, test rigorously, and claim only what the evidence supports.
