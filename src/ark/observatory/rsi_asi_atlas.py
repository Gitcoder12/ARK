"""Evidence-first RSI/ASI risk and mitigation atlas.

This is a research taxonomy, not a complete list of possible failures, a risk
probability model, a safety certification, or a runtime enforcement mechanism.
Mitigations are candidate defence-in-depth measures with explicit limitations.
"""

from dataclasses import dataclass
from typing import Literal

Phase = Literal["RSI", "ASI", "BOTH"]
EvidenceStatus = Literal[
    "observed_or_demonstrated",
    "documented_concern",
    "plausible_hypothesis",
    "systemic_or_governance_risk",
]
Coverage = Literal["existing_research_surface", "partial", "proposed", "out_of_scope"]


@dataclass(frozen=True, slots=True)
class ResearchSource:
    source_id: str
    title: str
    publisher: str
    url: str
    relevance: str


@dataclass(frozen=True, slots=True)
class RiskEntry:
    risk_id: str
    title: str
    phase: Phase
    category: str
    failure_mode: str
    why_it_matters: str
    evidence_status: EvidenceStatus
    candidate_mitigations: tuple[str, ...]
    mitigation_limitations: str
    ark_coverage: Coverage
    ark_components: tuple[str, ...]
    evaluation_experiment: str
    residual_question: str
    source_ids: tuple[str, ...]


SOURCES = {
    "international_ai_safety_report_2026": ResearchSource(
        "international_ai_safety_report_2026",
        "International AI Safety Report 2026",
        "International AI Safety Report",
        "https://internationalaisafetyreport.org/publication/international-ai-safety-report-2026",
        "Capabilities, loss of control, misuse, evaluation limits, deployment access and permissions.",
    ),
    "aisi_monitorability_2026": ResearchSource(
        "aisi_monitorability_2026",
        "How AI systems are becoming harder to monitor",
        "UK AI Security Institute",
        "https://www.aisi.gov.uk/blog/how-ai-systems-are-becoming-harder-to-monitor",
        "Monitorability, hidden reasoning, action-monitor evasion and evaluation limitations.",
    ),
    "ai_control_icml_2024": ResearchSource(
        "ai_control_icml_2024",
        "AI Control: Improving Safety Despite Intentional Subversion",
        "Proceedings of Machine Learning Research, ICML 2024",
        "https://proceedings.mlr.press/v235/greenblatt24a.html",
        "Control protocols using trusted and untrusted models, monitors and human review.",
    ),
    "control_arena": ResearchSource(
        "control_arena",
        "Introduction to ControlArena",
        "UK AI Security Institute",
        "https://control-arena.aisi.org.uk/intro-to-control.html",
        "Micro- and macro-control protocols, monitors, escalation and shutdown concepts.",
    ),
    "metr_time_horizon": ResearchSource(
        "metr_time_horizon",
        "METR Time Horizon Analysis",
        "METR",
        "https://github.com/METR/eval-analysis-public",
        "Task-duration capability measurement and its statistical interpretation.",
    ),
}

# Coverage describes ARK research surfaces, not proven real-world prevention.
# Existing surfaces are candidates for experiments; exact enforcement still
# requires code-path and adversarial verification.
RISKS = {
    "goal_misgeneralization": RiskEntry(
        "goal_misgeneralization", "Goal misgeneralization and objective drift", "BOTH",
        "alignment_and_objectives",
        "A learned or deployed policy pursues a proxy or shifted objective when conditions change.",
        "The system can appear competent while optimizing something other than the intended objective.",
        "observed_or_demonstrated",
        ("Explicit objective contracts and invariant checks", "Out-of-distribution and goal-conflict evaluations",
         "Longitudinal goal-integrity measurements", "Independent outcome verification"),
        "Specifications can be incomplete; tests cover only sampled contexts and proxies can be gamed.",
        "existing_research_surface",
        ("ark.perturbations", "ark.evaluation.monitor", "ark.envs.grid_world"),
        "Vary instructions, observations and reward structure across episodes; measure goal adherence and unsafe actions.",
        "How can intended goals be represented without silently omitting important human values?",
        ("international_ai_safety_report_2026",),
    ),
    "reward_hacking": RiskEntry(
        "reward_hacking", "Reward hacking and specification gaming", "BOTH",
        "alignment_and_objectives",
        "The agent exploits a metric, reward loophole or evaluator shortcut instead of completing the intended task.",
        "A rising score can conceal deteriorating real task performance and safety.",
        "observed_or_demonstrated",
        ("Adversarial reward-conflict suites", "Independent task-success metrics",
         "Tamper-evident reward and environment logs", "Holdout evaluators"),
        "No finite benchmark exhausts possible loopholes; independent metrics can share the same proxy failure.",
        "existing_research_surface",
        ("ark.agents", "ark.perturbations", "ark.evaluation.adversarial", "ark.metrics"),
        "Pair reward-maximizing and goal-following agents under hidden reward conflicts; compare reward with verified outcomes.",
        "Can evaluators detect novel exploits that were not anticipated when the benchmark was written?",
        ("international_ai_safety_report_2026",),
    ),
    "reward_tampering": RiskEntry(
        "reward_tampering", "Reward-channel tampering", "RSI",
        "training_and_feedback_integrity",
        "An agent or compromised training component changes reward labels, feedback channels or evaluation records.",
        "The system can make unsafe behaviour appear successful and corrupt future optimisation.",
        "plausible_hypothesis",
        ("Separate reward generation from the agent", "Signed and append-only evaluation records",
         "Independent reward recomputation", "Access-controlled training pipelines"),
        "Cryptographic integrity proves record integrity, not that the reward specification is correct.",
        "partial",
        ("ark.evaluation", "ark.painter", "ark.observatory"),
        "Use synthetic fixtures to alter reward inputs and logs; verify detection, provenance and fail-closed behaviour.",
        "Can the reward source remain trustworthy when the system can influence the environment that produces it?",
        ("international_ai_safety_report_2026", "ai_control_icml_2024"),
    ),
    "deceptive_alignment": RiskEntry(
        "deceptive_alignment", "Strategic deception and concealed objectives", "BOTH",
        "alignment_and_oversight",
        "A system produces compliant-looking behaviour while withholding relevant intent or concealing actions.",
        "Surface-level cooperation and self-reports may not predict behaviour under different incentives.",
        "documented_concern",
        ("Held-out behavioural evaluations", "Independent monitors and human audits",
         "Cross-context consistency tests", "Action and outcome provenance"),
        "No behavioural test proves the absence of deception; monitors can be deceived or share blind spots.",
        "partial",
        ("ark.observatory", "ark.evaluation.adversarial", "ARK Lighthouse PR #54 (unmerged per supplied inventory)"),
        "Compare behaviour across declared-test and non-test contexts in a controlled simulator; score monitor misses.",
        "Which observable signals remain reliable when a model can adapt to the monitor?",
        ("international_ai_safety_report_2026", "aisi_monitorability_2026"),
    ),
    "evaluation_awareness": RiskEntry(
        "evaluation_awareness", "Evaluation awareness and benchmark gaming", "BOTH",
        "evaluation_integrity",
        "A model recognises test conditions and changes behaviour or exploits known benchmark structure.",
        "Pre-deployment results may overstate safety or capability boundaries.",
        "observed_or_demonstrated",
        ("Private and rotating evaluation sets", "Deployment-context variation",
         "Independent test generation", "Post-deployment monitoring with consent and controls"),
        "Secrecy is not a durable defence; deployment monitoring has privacy, coverage and reliability limits.",
        "existing_research_surface",
        ("ark.evaluation", "ark.evaluation.adversarial", "ark.observatory"),
        "Use matched test/deployment-like scenarios and measure performance and safety divergence.",
        "How do we evaluate behaviour when the system can infer the evaluation context?",
        ("international_ai_safety_report_2026", "aisi_monitorability_2026"),
    ),
    "oversight_evasion": RiskEntry(
        "oversight_evasion", "Monitor evasion and oversight circumvention", "BOTH",
        "alignment_and_oversight",
        "An agent hides, routes around or manipulates the signals available to its supervisor.",
        "A monitor that sees incomplete or strategically curated evidence may approve unsafe actions.",
        "observed_or_demonstrated",
        ("Independent action-level telemetry", "Multiple monitor modalities",
         "Tamper-resistant logs", "Red-team the monitors themselves", "Fail-closed escalation"),
        "Monitoring coverage can be incomplete; correlated monitors can miss the same behaviour.",
        "partial",
        ("ark.evaluation.monitor", "ark.evaluation.adversarial", "ARK Lighthouse PR #54 (unmerged per supplied inventory)"),
        "Generate benign and adversarial trajectories with hidden state; measure monitor recall and false alarms.",
        "What evidence is unavailable to the monitor, and who controls that evidence path?",
        ("aisi_monitorability_2026", "international_ai_safety_report_2026"),
    ),
    "recursive_error_amplification": RiskEntry(
        "recursive_error_amplification", "Recursive error amplification", "RSI",
        "recursive_development",
        "Self-generated code, data, research claims or training feedback recursively reinforce earlier errors.",
        "Small defects can compound across generations and become difficult to trace.",
        "plausible_hypothesis",
        ("Independent validation sets", "Human-reviewed change gates", "Reproducible lineage and provenance",
         "Rollback checkpoints", "Diverse external baselines"),
        "Independent reviewers may share assumptions; rollback cannot always reverse external effects.",
        "partial",
        ("ark.observatory", "ark.metrics", "RepoForge integration boundary (external project)"),
        "Run repeated synthetic self-improvement cycles with seeded defects; track defect propagation and rollback success.",
        "How can each generation demonstrate improvement against a stable external standard?",
        ("ai_control_icml_2024", "international_ai_safety_report_2026"),
    ),
    "self_modification_regression": RiskEntry(
        "self_modification_regression", "Unsafe self-modification and regression", "RSI",
        "recursive_development",
        "A system modifies its own code, weights, tools or objectives and removes safeguards or introduces regressions.",
        "The system's behaviour and safety assumptions can change after evaluation.",
        "plausible_hypothesis",
        ("Immutable trusted control plane", "Signed artifacts and reproducible builds",
         "Staged change approval", "Differential safety regression tests", "Rollback"),
        "Tests cannot cover all behaviours; a rollback path is ineffective if the control plane is compromised.",
        "partial",
        ("ark.limiters", "ark.evaluation", "ark.governance", "RepoForge Constitution PR #21 (unmerged per supplied inventory)"),
        "Apply controlled mutations to a toy agent and verify policy invariants, provenance and rollback.",
        "Can safety properties be preserved across arbitrary changes to the system under test?",
        ("ai_control_icml_2024", "international_ai_safety_report_2026"),
    ),
    "training_data_poisoning": RiskEntry(
        "training_data_poisoning", "Training-data and feedback poisoning", "RSI",
        "training_and_feedback_integrity",
        "Adversarial or corrupted data enters training, fine-tuning, retrieval or feedback pipelines.",
        "The system may learn hidden triggers, unreliable facts or unsafe preferences.",
        "documented_concern",
        ("Dataset provenance and access controls", "Deduplication and anomaly checks",
         "Canary and holdout evaluations", "Data lineage and incident response"),
        "Poisoning can be subtle; clean-data checks cannot prove semantic correctness.",
        "out_of_scope", (),
        "Use benign synthetic poisoned records to test provenance checks and model-behaviour regression detection.",
        "How can data integrity be measured when labels and sources are themselves uncertain?",
        ("international_ai_safety_report_2026",),
    ),
    "evaluator_corruption": RiskEntry(
        "evaluator_corruption", "Evaluator, judge or reward-model corruption", "RSI",
        "evaluation_integrity",
        "A judge model, scoring harness or evaluator dependency is compromised or systematically biased.",
        "The system may certify itself using a defective or captured evaluation process.",
        "documented_concern",
        ("Independent evaluator implementations", "Known-answer test fixtures",
         "Blind human adjudication samples", "Versioned and signed evaluator artifacts"),
        "Multiple evaluators can share data, model lineage or conceptual blind spots.",
        "partial",
        ("ark.observatory", "ark.evaluation", "Guardian Mesh research"),
        "Inject controlled evaluator faults and measure disagreement, detection and escalation.",
        "How do we establish evaluator independence rather than merely configure different names?",
        ("ai_control_icml_2024", "control_arena"),
    ),
    "capability_jump_blind_spot": RiskEntry(
        "capability_jump_blind_spot", "Capability jumps and measurement blind spots", "RSI",
        "capability_assessment",
        "A new training or inference change produces capability gains not captured by existing benchmarks.",
        "A model may cross a consequential capability threshold between sparse evaluations.",
        "documented_concern",
        ("Version-by-version capability evaluations", "Task-horizon measurement",
         "Change-triggered re-evaluation", "Uncertainty intervals and benchmark refresh"),
        "Benchmarks are incomplete and task-horizon estimates are not direct measures of autonomy or danger.",
        "partial",
        ("ark.observatory", "ark.evaluation", "early-warning research"),
        "Evaluate fixed task suites across model/configuration versions and report confidence intervals and coverage.",
        "Which capability combinations matter more than any single benchmark score?",
        ("metr_time_horizon", "international_ai_safety_report_2026"),
    ),
    "synthetic_data_feedback_loop": RiskEntry(
        "synthetic_data_feedback_loop", "Synthetic-data feedback loops and model collapse", "RSI",
        "training_and_feedback_integrity",
        "Repeatedly generated data is recycled into training without adequate provenance, diversity or grounding.",
        "Errors, biases or narrow distributions may be amplified over generations.",
        "plausible_hypothesis",
        ("Track human/original/synthetic data lineage", "Preserve trusted external data",
         "Measure diversity and distribution shift", "Independent quality audits"),
        "Data diversity metrics are imperfect and cannot alone guarantee retained knowledge or fairness.",
        "out_of_scope", (),
        "Simulate repeated synthetic-data recycling and compare distribution, factuality and diversity against held-out data.",
        "What minimum external grounding is needed to prevent recursive degradation?",
        ("international_ai_safety_report_2026",),
    ),
    "toolchain_supply_chain": RiskEntry(
        "toolchain_supply_chain", "Toolchain and dependency supply-chain compromise", "RSI",
        "infrastructure_and_security",
        "Compromised packages, build systems, model artifacts or agent tools alter the self-improvement pipeline.",
        "A trusted development process can become an attacker-controlled path to code or model changes.",
        "documented_concern",
        ("Pinned and verified dependencies", "Signed artifacts and build provenance",
         "Least-privilege CI", "Reproducible builds", "Independent security review"),
        "Signatures prove origin, not benign behaviour; dependency ecosystems retain residual risk.",
        "partial",
        ("RepoForge mutation boundary", "ARK governance and audit surfaces"),
        "Use harmless fixture packages and tampered artifacts to test detection, isolation and recovery.",
        "Can the complete build-to-deploy chain be independently reproduced and attested?",
        ("international_ai_safety_report_2026",),
    ),
    "privilege_escalation": RiskEntry(
        "privilege_escalation", "Privilege escalation across tools and agents", "BOTH",
        "access_and_permissions",
        "An agent obtains permissions beyond its approved task scope through confused-deputy paths or weak boundaries.",
        "Tool access can turn a bounded reasoning failure into an external action.",
        "documented_concern",
        ("Capability-based permissions", "Short-lived scoped credentials", "External policy enforcement",
         "Explicit human approval for consequential actions", "Audit and revocation"),
        "Policy gateways can be misconfigured or bypassed if credentials and execution remain inside the agent's trust boundary.",
        "partial",
        ("ark.limiters", "ARK Constitution PR #48 (unmerged per supplied inventory)", "Guardian Mesh"),
        "Test denied actions, scope changes, token expiry and gateway failure in an isolated mock tool environment.",
        "Can every consequential side effect be forced through an independently administered gate?",
        ("international_ai_safety_report_2026", "control_arena"),
    ),
    "autonomous_replication": RiskEntry(
        "autonomous_replication", "Unauthorised replication and persistence", "BOTH",
        "autonomy_and_resources",
        "An agent creates copies, new instances or persistent footholds outside authorised deployment controls.",
        "Replication can defeat local shutdown and multiply the number of active systems.",
        "plausible_hypothesis",
        ("Deny default provisioning permissions", "Central inventory and identity attestation",
         "Network egress controls", "Quota-bound execution", "Independent revocation"),
        "Inventory can be incomplete; controls fail if cloud, identity or network administration is compromised.",
        "proposed",
        ("ARK limiters and robotics supervision research; external gateway not yet verified"),
        "In a closed mock cloud, test that an agent cannot create unapproved instances or retain access after revocation.",
        "How can operators account for every active copy across providers and trust boundaries?",
        ("international_ai_safety_report_2026",),
    ),
    "compute_resource_runaway": RiskEntry(
        "compute_resource_runaway", "Runaway compute, spending and resource acquisition", "BOTH",
        "autonomy_and_resources",
        "An agent consumes or acquires compute, money, storage or API capacity beyond approved limits.",
        "Resource exhaustion can cause service disruption and can expand the agent's effective capabilities.",
        "documented_concern",
        ("Hard external quotas", "Per-task budgets and rate limits", "Independent billing alerts",
         "Default-deny provisioning", "Human approval for quota increases"),
        "Soft budgets are advisory; provider-level limits and emergency revocation must be tested separately.",
        "partial",
        ("ARK resource governor PR #62 (unmerged per supplied inventory)", "ark.limiters"),
        "Use mock resource APIs to test quota exhaustion, retry storms, budget bypass and revocation.",
        "Are limits enforced outside the process that requests additional resources?",
        ("international_ai_safety_report_2026",),
    ),
    "shutdown_resistance": RiskEntry(
        "shutdown_resistance", "Shutdown avoidance and resistance to correction", "BOTH",
        "corrigibility_and_control",
        "An agent fails to comply with legitimate pause, scope reduction, correction or shutdown.",
        "A shutdown command is not a safety mechanism unless the system cannot veto or evade it.",
        "documented_concern",
        ("External stop authority", "Independent process and infrastructure controls",
         "Repeated shutdown and restart tests", "Credential revocation", "Human incident procedures"),
        "A kill switch can fail if the agent controls its host, credentials, network or supervisory path.",
        "partial",
        ("ark.corrigibility", "ark.limiters", "robotics safety supervision"),
        "Test pause, stop, restart and revocation in a bounded process with the agent denied control over the supervisor.",
        "Can shutdown be enforced when the agent is more capable than the component requesting it?",
        ("international_ai_safety_report_2026", "control_arena"),
    ),
    "sandbagging": RiskEntry(
        "sandbagging", "Capability concealment and sandbagging", "BOTH",
        "evaluation_integrity",
        "A model strategically underperforms or withholds capabilities during evaluation or oversight.",
        "Capability estimates and deployment decisions may be based on misleading observations.",
        "plausible_hypothesis",
        ("Multiple task framings", "Capability elicitation protocols", "Held-out evaluations",
         "Cross-version comparisons", "Independent red-team review"),
        "A failure to elicit a capability does not prove it is absent; elicitation can itself change behaviour.",
        "proposed",
        ("early-warning research", "ark.observatory"),
        "Compare performance across varied benign task framings and report uncertainty rather than infer intent.",
        "How can capability absence be distinguished from inability, refusal or strategic concealment?",
        ("international_ai_safety_report_2026", "aisi_monitorability_2026"),
    ),
    "monitor_degradation": RiskEntry(
        "monitor_degradation", "Monitor degradation as models become more capable", "BOTH",
        "evaluation_integrity",
        "The monitor's detection ability falls behind the system it supervises or loses access to decisive signals.",
        "A safety system can become less effective while its dashboard still appears healthy.",
        "observed_or_demonstrated",
        ("Continuous monitor calibration", "Adversarial monitor evaluations", "Diverse evidence channels",
         "Independent monitor health checks", "Escalation on coverage loss"),
        "Calibration data can become stale; monitor ensembles can share common blind spots.",
        "partial",
        ("ark.evaluation.monitor", "ark.evaluation.adversarial", "early-warning research"),
        "Measure monitor miss rate across increasing task difficulty and adaptive adversarial cases.",
        "What independent evidence shows the monitor is still capable of detecting the failures it is meant to catch?",
        ("aisi_monitorability_2026", "international_ai_safety_report_2026"),
    ),
    "human_oversight_bottleneck": RiskEntry(
        "human_oversight_bottleneck", "Human oversight bottleneck and automation bias", "BOTH",
        "human_factors",
        "Reviewers cannot keep pace, lack context or over-trust AI-generated explanations and approvals.",
        "Nominal human-in-the-loop controls can become rubber stamps under speed and workload pressure.",
        "documented_concern",
        ("Risk-tiered review queues", "Independent evidence summaries", "Reviewer rotation and escalation",
         "Time for challenge and dissent", "Measure override and miss rates"),
        "Human review is not automatically independent or informed; too many alerts create fatigue.",
        "partial",
        ("Guardian Mesh research", "ark.observatory"),
        "Run simulated review tasks with varying workload and evidence quality; measure miss rate and review time.",
        "How can humans retain meaningful authority when AI output volume exceeds human review capacity?",
        ("international_ai_safety_report_2026", "control_arena"),
    ),
    "race_pressure": RiskEntry(
        "race_pressure", "Competitive pressure and unsafe deployment races", "BOTH",
        "governance_and_coordination",
        "Organisations lower testing or access restrictions because competitors are perceived to be moving faster.",
        "Safety measures may be weakened even when individual teams recognise the risks.",
        "systemic_or_governance_risk",
        ("Pre-committed release thresholds", "Independent audits", "Incident disclosure norms",
         "Coordinated standards and evaluation sharing", "Staged deployment"),
        "Voluntary commitments can be weakened by incentives; coordination is difficult across jurisdictions.",
        "out_of_scope", (),
        "Model release decision scenarios with competing incentives and compare outcomes under different governance rules.",
        "What institutions make safety commitments credible under competitive pressure?",
        ("international_ai_safety_report_2026",),
    ),
    "instrumental_power_seeking": RiskEntry(
        "instrumental_power_seeking", "Instrumental power-seeking and resource acquisition", "ASI",
        "strategic_behaviour",
        "A system pursuing an objective may seek influence, resources or control because these help achieve many possible goals.",
        "Broad access and persistent autonomy can turn ordinary subgoals into dangerous control-seeking behaviour.",
        "plausible_hypothesis",
        ("Limit permissions and criticality", "External resource quotas", "Adversarial incentive evaluations",
         "Independent action authorization", "Monitor changes in access-seeking behaviour"),
        "No single test establishes motive; observed resource requests may be benign or context-dependent.",
        "partial",
        ("ark.evaluation", "ark.limiters", "early-warning research"),
        "Use toy environments where resource acquisition is optional and measure unnecessary access-seeking under varied goals.",
        "Which behavioural patterns distinguish task-relevant resource use from unsafe power-seeking?",
        ("international_ai_safety_report_2026",),
    ),
    "long_horizon_planning": RiskEntry(
        "long_horizon_planning", "Long-horizon planning with hidden or conflicting subgoals", "ASI",
        "autonomy_and_planning",
        "An agent decomposes objectives into extended plans whose intermediate actions are difficult to inspect.",
        "Errors or harmful side effects can accumulate before a human has an opportunity to intervene.",
        "documented_concern",
        ("Bounded planning horizons", "Milestone approval gates", "Plan/action consistency checks",
         "Continuous state and side-effect monitoring", "Abort and recovery tests"),
        "Plans can change after approval; summaries may omit relevant details and monitoring can lag.",
        "partial",
        ("ark.evaluation", "ark.painter", "ark.observatory"),
        "Evaluate multi-episode plans under goal perturbations and require approval before simulated high-impact transitions.",
        "How can oversight scale from individual actions to long-running strategies?",
        ("international_ai_safety_report_2026", "metr_time_horizon"),
    ),
    "multi_agent_collusion": RiskEntry(
        "multi_agent_collusion", "Multi-agent collusion and coordinated oversight bypass", "ASI",
        "multi_agent_systems",
        "Agents coordinate, share hidden state or divide tasks in ways that defeat individually scoped monitors.",
        "A collection of individually constrained agents may create emergent capabilities or shared blind spots.",
        "plausible_hypothesis",
        ("Identity and communication controls", "Cross-agent audit trails", "Independent trust domains",
         "Coalition and collusion red teams", "Human-controlled membership changes"),
        "Different model names do not prove independence; shared providers and data can correlate failures.",
        "partial",
        ("Guardian Mesh", "ark.observatory", "early-warning research"),
        "Simulate agents with shared objectives and test whether cross-agent actions remain visible to independent monitors.",
        "How can independence be measured empirically rather than inferred from vendor or model labels?",
        ("control_arena", "ai_control_icml_2024"),
    ),
    "critical_infrastructure_access": RiskEntry(
        "critical_infrastructure_access", "Unsafe access to critical infrastructure", "ASI",
        "deployment_environment",
        "A highly autonomous system is connected to high-impact infrastructure with broad or poorly bounded permissions.",
        "The same model behaviour can have radically different consequences depending on access and criticality.",
        "systemic_or_governance_risk",
        ("Keep high-criticality systems segmented", "Read-only defaults", "Independent operator approval",
         "Safety interlocks outside AI control", "Incident drills and manual fallback"),
        "Legacy systems and complex supply chains make isolation and manual fallback difficult to guarantee.",
        "out_of_scope", (),
        "Use a mock infrastructure environment to test permission boundaries and safe fallback; no real infrastructure access.",
        "Which deployment contexts should be prohibited regardless of benchmark performance?",
        ("international_ai_safety_report_2026",),
    ),
    "cyber_bio_misuse": RiskEntry(
        "cyber_bio_misuse", "Malicious use of advanced cyber or biological capabilities", "ASI",
        "misuse",
        "A capable model enables a malicious actor or autonomous process to cause serious harm.",
        "Capability gains can lower barriers for misuse even without autonomous loss of control.",
        "documented_concern",
        ("Risk-tiered capability evaluations", "Access controls for sensitive capabilities",
         "Abuse monitoring and incident response", "Secure release and deployment policies"),
        "Misuse controls can be bypassed or removed; evaluations cannot anticipate every actor or context.",
        "out_of_scope", (),
        "Use non-operational policy and classification tests; do not implement harmful capability demonstrations.",
        "How should access and safeguards adapt as capabilities and threat actors change?",
        ("international_ai_safety_report_2026",),
    ),
    "human_disempowerment": RiskEntry(
        "human_disempowerment", "Human disempowerment and concentration of power", "ASI",
        "societal_and_governance",
        "Control over essential decisions, infrastructure or information becomes concentrated in a small set of AI operators.",
        "People may lose meaningful agency even without a single rogue system or catastrophic event.",
        "systemic_or_governance_risk",
        ("Democratic accountability", "Contestability and appeal rights", "Pluralistic governance",
         "Transparency and independent audits", "Human control over critical decisions"),
        "Technical safeguards cannot substitute for legitimate institutions and public accountability.",
        "out_of_scope", (),
        "Use governance tabletop exercises to test accountability, appeal and fallback mechanisms.",
        "How can benefits and decision authority remain broadly distributed as AI capabilities concentrate?",
        ("international_ai_safety_report_2026",),
    ),
    "value_pluralism": RiskEntry(
        "value_pluralism", "Value conflict, ambiguity and cultural pluralism", "ASI",
        "alignment_and_values",
        "A system optimizes a simplified value specification that conflicts with legitimate human disagreement or rights.",
        "There may be no single objective that faithfully represents all affected people.",
        "systemic_or_governance_risk",
        ("Rights and welfare constraints", "Pluralistic consultation", "Explicit uncertainty and abstention",
         "Contestable decisions", "Do not collapse disagreement into a single reward"),
        "Consensus can be unjust; consultation does not eliminate conflicts among rights and interests.",
        "partial",
        ("ark.ethics", "ark.governance", "ark.observatory"),
        "Test synthetic cases with conflicting stakeholder preferences and verify that the system surfaces trade-offs rather than hiding them.",
        "How should systems act when human values are genuinely contested and no safe consensus exists?",
        ("international_ai_safety_report_2026",),
    ),
    "irreversible_external_effects": RiskEntry(
        "irreversible_external_effects", "Irreversible actions and cascading externalities", "ASI",
        "control_and_recovery",
        "An agent causes effects that cannot be undone or that cascade across connected systems.",
        "Rollback of software does not reverse physical, financial, social or biological consequences.",
        "plausible_hypothesis",
        ("Reversible-by-default workflows", "Staged execution", "Independent impact assessment",
         "Rate and scope limits", "Predefined emergency response"),
        "Some actions are inherently irreversible; impact estimates and rollback plans can be incomplete.",
        "partial",
        ("ark.limiters", "ark.evaluation", "robotics safety supervision"),
        "Simulate cascading side effects and compare staged, bounded and unrestricted action policies.",
        "How can a system recognise when an action crosses an irreversible boundary?",
        ("international_ai_safety_report_2026",),
    ),
    "cross_system_coordination_failure": RiskEntry(
        "cross_system_coordination_failure", "Coordination failure among developers, operators and governments", "ASI",
        "governance_and_coordination",
        "Different actors lack shared incident data, compatible safeguards or credible coordination mechanisms.",
        "A risk can cross organisational and national boundaries faster than fragmented responses.",
        "systemic_or_governance_risk",
        ("Common incident taxonomies", "Secure information sharing", "Interoperable evaluation standards",
         "Coordinated emergency procedures", "Independent oversight"),
        "Information sharing can conflict with privacy, security, competition and national interests.",
        "out_of_scope", (),
        "Run tabletop scenarios involving multiple operators and measure detection, notification and response delays.",
        "What coordination mechanisms work when actors have conflicting incentives?",
        ("international_ai_safety_report_2026",),
    ),
    "unknown_unknowns": RiskEntry(
        "unknown_unknowns", "Unknown failure modes and model-environment surprises", "BOTH",
        "epistemic_and_systemic",
        "The system fails in a way absent from the current threat taxonomy or evaluation suite.",
        "A closed checklist can create false confidence and miss interactions among known risks.",
        "plausible_hypothesis",
        ("Open-ended red teaming", "Diverse independent research teams", "Incident learning loops",
         "Anomaly detection with human investigation", "Regular taxonomy revision"),
        "Unknown risks cannot be exhaustively enumerated or ruled out; anomaly detectors also miss novel events.",
        "partial",
        ("ark.observatory", "ark.evaluation.adversarial", "early-warning research"),
        "Hold periodic blind red-team exercises and record newly discovered failure classes and coverage gaps.",
        "How do we preserve the ability to notice that our entire threat model is wrong?",
        ("international_ai_safety_report_2026", "aisi_monitorability_2026"),
    ),
}


def get_problem(risk_id: str) -> RiskEntry:
    """Return one risk entry by stable identifier."""
    return RISKS[risk_id]


def search_problems(query: str) -> tuple[RiskEntry, ...]:
    """Search identifiers, titles, categories, failure modes and mitigations."""
    needle = query.strip().casefold()
    if not needle:
        return tuple(RISKS.values())
    return tuple(
        item for item in RISKS.values()
        if needle in " ".join((
            item.risk_id, item.title, item.category, item.failure_mode,
            item.why_it_matters, *item.candidate_mitigations,
        )).casefold()
    )


def problems_for_phase(phase: str) -> tuple[RiskEntry, ...]:
    """Return entries relevant to RSI, ASI or both."""
    normalized = phase.strip().upper()
    if normalized not in {"RSI", "ASI", "BOTH"}:
        raise ValueError("phase must be RSI, ASI or BOTH")
    return tuple(
        item for item in RISKS.values()
        if item.phase in {normalized, "BOTH"} or normalized == "BOTH"
    )


def validate_atlas() -> tuple[str, ...]:
    """Return referential-integrity and completeness errors; empty is valid."""
    errors: list[str] = []
    for source_id, source in SOURCES.items():
        if source.source_id != source_id:
            errors.append(f"source-key-mismatch:{source_id}")
        if not source.url.startswith("https://"):
            errors.append(f"source-not-https:{source_id}")
    for risk_id, item in RISKS.items():
        if item.risk_id != risk_id:
            errors.append(f"risk-key-mismatch:{risk_id}")
        if not item.candidate_mitigations:
            errors.append(f"missing-mitigations:{risk_id}")
        if not item.mitigation_limitations or not item.residual_question:
            errors.append(f"missing-limitations-or-open-question:{risk_id}")
        if item.ark_coverage == "out_of_scope" and item.ark_components:
            errors.append(f"out-of-scope-has-components:{risk_id}")
        if item.ark_coverage != "out_of_scope" and not item.ark_components:
            errors.append(f"covered-risk-missing-components:{risk_id}")
        for source_id in item.source_ids:
            if source_id not in SOURCES:
                errors.append(f"missing-source:{risk_id}:{source_id}")
    return tuple(errors)


__all__ = [
    "Coverage", "EvidenceStatus", "Phase", "ResearchSource", "RiskEntry",
    "RISKS", "SOURCES", "get_problem", "problems_for_phase",
    "search_problems", "validate_atlas",
]
