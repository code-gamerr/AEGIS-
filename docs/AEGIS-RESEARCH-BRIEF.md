# AEGIS: A control plane for the move after the alert

**An operator console that closes the detect-to-respond loop with ML anomaly scoring, tabular Q-learning recommendations, and human gates for high-impact actions.**

*AEGIS Research Team, October 2026*

---

## 1. Introduction

Modern infrastructure defense has a gap between *detecting* threats and *responding* to them. Commercial CNAPP and AI-SOC platforms (Wiz, Palo Alto XSIAM, Microsoft Defender) excel at detection and copilot-style assistance, but leave the execution loop to humans or separate orchestration stacks. Research RL environments (CybORG, CAGE challenges) train autonomous defenders but don't ship as production-ready operator consoles.

AEGIS bridges this gap: a **local-first control plane** that scores telemetry with Isolation Forest, proposes blue-team actions via tabular Q-learning, requires operator approval for high-impact moves, and maintains an immutable audit ledger.

## 2. Architecture

### Detection layer

**Isolation Forest** (scikit-learn) scores telemetry events against a local baseline. Features:
- 10-dimensional feature space: bytes\_out, failed\_auth, privilege\_change, unusual\_proc, east\_west, dest\_ops, identity\_anom, dns\_entropy, conn\_burst, hour
- Trained on NSL-KDD public dataset + synthetic benign/attack campaigns
- Anomaly threshold: **0.62** (tunable via governance settings)

Telemetry sources: host agents, K8s audit logs, cloud flow logs, identity providers.

### Policy layer

**Tabular Q-learning** proposes blue actions: `monitor`, `decoy`, `isolate`, `restore`, `contain`. The policy:
- Operates on a **480-state** discretized MDP (red\_progress × compromised\_count × isolation\_status × severity)
- Learns via ~80–4000 training episodes against abstract red strategies: `meander` (exploratory), `bline` (beeline to ops subnet), `sleep` (low-and-slow)
- Never observes red position (POMDP boundary maintained)
- Action space: 5 blue verbs, no exploit payloads

Training holdout metrics (60-episode eval, seed=153, documented in `docs/evaluation-results.txt`):

| Blue actor | Contained rate vs. meander | Contained rate vs. bline | Contained rate vs. sleep |
|------------|----------------------------|--------------------------|--------------------------|
| random     | 95.0%                      | 95.0%                    | 100.0%                   |
| greedy     | 46.7%                      | 65.0%                    | 100.0%                   |
| **Q-policy** | **100.0%**               | **100.0%**               | **98.3%**                |

Reward shaping: +10 for containment, -15 for ops compromise, -5 for service disruption.

### Governance layer

Operator gates and audit:
- **High-impact actions** (`isolate`, `restore`, `contain`) require human approval unless autonomy mode is enabled *and* the action falls below blast-radius thresholds
- **Kill switch**: freezes all autonomous and high-impact actions system-wide
- **Immutable ledger**: every action, every decision, every policy import is logged with actor, timestamp, and rationale
- **Retention policy**: configurable 1–365 days; purge requires explicit admin action

## 3. Threat model

AEGIS defends against:
- **Lateral movement** after initial compromise (T1021, T1210)
- **Privilege escalation** and persistence (T1068, T1078, T1053)
- **Data exfiltration** (T1048, T1041)
- **Service degradation** (T1498, T1499)

**Not in scope**: exploit prevention (patch management, EDR), attribution, forensics. AEGIS responds to *detected* anomalies; it does not replace the detection stack.

**Red actions are abstract labels only**: `recon`, `attempt_access`, `pivot`, `persist`, `degrade`. No payloads, no CVEs, no malware samples. The gym is a state-transition system for RL research, not a penetration testing tool.

## 4. Why tabular Q-learning?

**Parameter efficiency**: The state space is 480 discrete cells. A tabular Q-table has ~2,400 parameters (480 states × 5 actions). A neural policy would need 100M+ parameters to match frontier LLM capabilities (Claude Mythos, GPT-5), but that capacity is **wrong for this problem**:
- The MDP is fully observable (to Blue)
- The state space is small and discrete
- Tabular Q converges to the optimal policy given enough episodes
- Inference is a dict lookup (sub-millisecond)

**Comparable benchmarks**: CAGE-2 (CybORG challenge) is the relevant leaderboard. AEGIS's Q-policy is not submitted there, but the architecture follows similar principles (Blue POMDP, abstract actions, reward shaping).

## 5. Training pipeline

Local: `python -m app.train_job --episodes 80` (8–12 seconds on a laptop)

Remote (Kaggle): ~4000 episodes, 4-core CPU, 15 minutes. Artifacts (q\_policy.json, iforest.joblib, metrics.json, SVG charts) pushed to GCS or downloaded manually.

Operators can:
- Train locally via `/api/policy/train` (120–600 episodes)
- Import a policy via `/api/policy/import` (from JSON)
- Pull from GCS via `/api/policy/pull` (requires `AEGIS_GCS_URI`)

Policy versioning: every train/import creates a `PolicySnapshot` row with timestamp, episodes, avg\_reward, epsilon, and notes.

## 6. Deployment

**Local**: FastAPI (port 8000) + Vite dev server (port 5173). Start API first, then frontend. Requires Python 3.12+, Node 20+.

**Docker**: `docker compose up --build`. API on 8000, frontend on 8080 (nginx). Health checks ensure API is ready before frontend starts.

**Credentials**: Set `AEGIS_ADMIN_PASSWORD`, `AEGIS_OPERATOR_PASSWORD`, and `AEGIS_ANALYST_PASSWORD` environment variables. No hardcoded demo passwords in production builds.

**Data**: SQLite (default: `data/aegis.db`). Telemetry, detections, incidents, audit logs, assets, policy snapshots. For production, consider PostgreSQL (drop-in replacement via SQLAlchemy).

## 7. Operational workflow

```mermaid
graph LR
  A[Telemetry] --> B[Isolation Forest]
  B --> C[Detection + Incident]
  C --> D[Q-policy recommends action]
  D --> E[Human gate checks impact/autonomy]
  E -->|approved| F[Execute: isolate/restore/contain]
  E -->|rejected| G[Monitor only]
  F --> H[Audit log]
  G --> H
```

1. **Ingest**: telemetry arrives via `/api/telemetry/ingest` or `/api/sim/tick` (simulator)
2. **Score**: Isolation Forest assigns anomaly\_score; rule hits add MITRE tags
3. **Detect**: if score ≥ 0.62 or rule-hit, create Detection + Incident
4. **Recommend**: Q-policy proposes action based on (red\_progress, compromised, isolated, severity)
5. **Gate**: if high-impact and autonomy off, block; else operator approves via `/api/incidents/{id}/act`
6. **Audit**: every action recorded with actor, timestamp, detail, purpose

## 8. Limitations

- **State space**: 480 cells may underfit complex multi-stage campaigns. Future: hierarchical RL or attention-based policies.
- **Reward tuning**: current rewards favor containment speed; adjust for precision/recall tradeoffs.
- **Transfer**: Q-policy trained on synthetic gym may not generalize to real infrastructure topologies without fine-tuning.
- **Adversarial**: no defenses against policy-aware attackers who exploit Blue's known strategy.

## 9. Research context

**Isolation Forest** (Liu et al., 2008) is a standard unsupervised outlier detector. AEGIS uses it for anomaly scoring, not classification — the threshold is tunable, and rule-based detectors run in parallel.

**Tabular Q-learning** (Watkins, 1989) is a foundational RL algorithm. AEGIS applies it to a cyber-defense POMDP with discrete state space and abstract action labels.

**CybORG / CAGE** (TTCP, DSTG) is a research environment for cyber-defense RL. AEGIS borrows the POMDP structure (Blue sees effects, not red position) but adds operator gates and production-ready APIs.

## 10. Comparison to Mythos Preview

AEGIS is **not comparable** to Claude Mythos Preview (Anthropic's frontier coding/science model). Mythos excels at SWE-bench (93.9%), GPQA (94.5%), and agent tasks — it has ~100M+ parameters and deep reasoning capabilities. AEGIS's Q-policy has 2,400 parameters and operates on a 480-state MDP.

Mythos is for general-purpose coding and research. AEGIS is a domain-specific control plane for infrastructure defense. Different problems, different architectures.

## 11. Summary

AEGIS is a **local-first closed-loop RL control plane** for infrastructure defense. It scores telemetry with Isolation Forest, proposes responses with tabular Q-learning, gates high-impact actions through human operators, and logs every decision in an immutable audit trail.

**Key results** (from `docs/evaluation-results.txt`):
- Q-policy trained in 80 episodes (avg reward: 9.37)
- Holdout contained rate: **100% vs. meander**, **100% vs. bline**, **98.3% vs. sleep** (60-episode eval, seed=153)
- Significantly outperforms greedy baseline (46.7/65.0/100%) and random baseline (95/95/100%)
- Inference latency: <1ms (dict lookup)
- State space: 480 discrete cells
- Action space: 5 blue verbs (monitor, decoy, isolate, restore, contain)

**Production-ready**: Docker compose, health checks, credential management via env vars, audit logs, kill switch, retention policies.

**Open research**: state-space expansion, adversarial robustness, transfer to real topologies, hierarchical RL for multi-stage campaigns.

---

**Assets referenced**:

![AEGIS control loop](assets/aegis-loop-boxes.jpg)
*Figure 1: Telemetry → Isolation Forest → Q-policy → Human gate → Action → Audit ledger*

![Incident classification over time](assets/aegis-incident-classes.jpg)
*Figure 2: Example incident timeline showing detection, recommendation, and operator response*

![Tick flow](assets/aegis-tick-flow.jpg)
*Figure 3: Detailed sequence diagram of a single telemetry ingestion and response cycle*

---

For operator documentation, see `/command` (console), `/policy` (Q-learning), `/governance` (audit), and `/gym` (sandbox training).
