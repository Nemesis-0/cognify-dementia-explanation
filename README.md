# Explaining a dementia screening model

Can a short explanation tell a reader which findings were explicitly absent without confusing them with findings the record never mentioned?

The **CognifyChallenge 2026** submission at the University of Illinois Urbana-Champaign used Qwen2.5-7B-Instruct to explain predictions from a fixed LightGBM classifier. Each note combined the five leading feature attributions with a short list of documented absences.

**Organizer evaluation.** The submitted system scored [0.8091 with 98.50% coverage](#organizer-held-out-test-result). The earlier 50-case development score of 0.826 informed selection. Comprehension measured a reader model’s answers. The competition did not measure patient understanding or clinical utility.

**What the lexical metric picks up.** In a [paired experiment on 600 constructed development notes](docs/methodology_and_ablations.md#paired-separator-check), replacing spaces with double hyphens in one part of each note changed a correlation from 0.3126 to 0.7403 across 20,000 sampled pairs. The effect persisted over all 179,700 pairs. Pairs share cases, and the words convey the same information.

## Overview

For each case, the explanation agent received:

- a patient record,
- the classifier's verdict and model probability,
- a confidence category,
- record-supported field values, and
- ranked feature attributions indicating whether each feature increased or decreased the model estimate.

The agent then generated:

1. a short explanation for a reader who had not seen the original model inputs, and
2. a structured list of the model's most important drivers.

The final system used **Qwen2.5-7B-Instruct**, 4-bit inference, deterministic decoding, two few-shot examples, and the model's top five feature attributions.

---

## How the score works

**Composite = Grounding × (0.20 × Faithfulness + 0.60 × Comprehension + 0.20 × Sensitivity)**

Comprehension measures a reader model's improvement in question answering when it receives the explanation instead of no explanation. The reader does not see the underlying record. This automated task carries weight 0.60 inside the parentheses. Human understanding was not measured.

## Final Architecture

The final system retained a simple and conservative core:

- exact top-five attribution drivers,
- exact attribution directions,
- record-supported values only,
- model probability and confidence information,
- concise natural-language explanation, and
- a compact channel for explicitly absent findings.

Conceptually:

```text
Patient record
      +
Model prediction
      +
Top feature attributions
      │
      ▼
Qwen2.5-7B-Instruct
      │
      ├── Prediction summary
      ├── Five attributed drivers
      ├── Record-grounded values
      └── Compact explicit-absence information
      │
      ▼
Evidence-grounded explanation
```

The scored prompt used two worked examples. Both case identifiers match the organizer’s synthetic development cohort. The public template retains the submitted model, generation settings and instructions and omits the two examples. The reported scores refer to the original two-example submission. [Configuration provenance](docs/analysis_code.md#configuration-and-scoring)

[Public prompt template](configs/submission_template.yaml)

---

## Validation Strategy

Development cases guided the choice of base model, examples, prompt and representation. Comparisons used the same cases whenever possible. Generation tests then checked whether the model could reliably produce the intended format within the competition limits. Reuse of cases for error analysis makes these results exploratory.

## From Error Analysis to the Final Representation

### 1. Stable baseline

The initial strong baseline achieved excellent grounding and attribution faithfulness but materially weaker reader comprehension.

| Metric | Baseline development result |
|---|---:|
| Grounding | 1.000 |
| Faithfulness | 0.969 |
| Comprehension | 0.758 |
| Sensitivity | 0.618 |
| Composite | 0.772 |

### 2. Identifying the missing information

Question-level error analysis showed that an important source of comprehension failure involved **findings explicitly reported as absent in the record**.

Many of these findings were available in the record but were not among the classifier's top five attributed drivers. A purely attribution-centered explanation therefore omitted information that could still matter to a downstream reader.

### 3. Transmitting a longer list of absent findings

Adding broad absence information substantially improved comprehension, but the additional patient-specific vocabulary caused sensitivity to deteriorate.

| Metric | Full-absence synthetic screen |
|---|---:|
| Grounding | 1.000 |
| Faithfulness | 0.969 |
| Comprehension | 0.909 |
| Sensitivity | 0.408 |
| Composite | 0.821 |

This demonstrated that the **information itself was useful**, but its representation was not.

### 4. Representation redesign

Several structured alternatives were tested to separate semantic information from unnecessary lexical variation.

A structured state representation reached a synthetic composite of approximately **0.874**, but proved too difficult for the constrained generator to execute reliably.

A more compact representation was then tested in which explicit absent findings were transmitted as a hyphen-connected sequence while the original attribution explanation remained unchanged.

The following synthetic screen combined the compact absence channel with extra anchors for the top drivers. The submitted prompt omitted those extra anchors.

| Metric | Synthetic compact representation with extra anchors |
|---|---:|
| Grounding | 1.000 |
| Faithfulness | 0.969 |
| Comprehension | 0.917 |
| Sensitivity | 0.677 |
| Composite | 0.880 |

These synthetic screens were used to study information representation. They were not treated as substitutes for real-generator validation.

The Qwen development run without additional anchors scored 0.624 for sensitivity. Its difference from the synthetic 0.677 combines changes in rendering, anchors and generation. In a separate [paired check on 600 constructed development notes](docs/methodology_and_ablations.md#paired-separator-check), changing only separators moved the lexical correlation from 0.3126 to 0.7403. This change measures lexical overlap. Readability and reader comprehension require separate tests.

---

## Real-Generator Development Result

The final architecture was evaluated using actual Qwen2.5-7B generation on a 50-case development benchmark.

| Metric | Final development run |
|---|---:|
| Coverage | **1.000** |
| Grounding | **1.000** |
| Faithfulness | **0.976** |
| Comprehension | **0.844** |
| Sensitivity | **0.624** |
| Composite | **0.826** |

All **50/50 cases produced usable outputs**.

The automated comprehension score rose from 0.758 to 0.844 on the development cases. The model and two-example prompt were frozen before submission.

## Base-Model Stress Test

With the same prompt and no model-specific tuning, Qwen3-8B treated unrecorded or present findings as absent in at least five of eight selected stress cases. One output also contradicted a driver. The final submission retained Qwen2.5. Eight selected cases cannot establish a general ranking of the two models.

## Organizer-Held-Out Test Result

The frozen system was subsequently evaluated by the competition organizers on held-out test cases that were not used for model or representation selection.

| Metric | Organizer-held-out test |
|---|---:|
| **Composite** | **0.8091** |
| Grounding | **0.9988** |
| Faithfulness | **0.9673** |
| Comprehension | **0.8195** |
| Sensitivity | **0.6248** |
| Coverage | **0.9850** |

Run `python3 -B experiments/check_scores.py` to check the arithmetic and all four original script hashes offline. The displayed components give approximately 0.809148. Their rounding leaves a small range of possible values for the original composite.

The development set informed selection. The distributed scoring code defines coverage as the share of expected cases with a usable note. Reported coverage of 0.9850 leaves 1.5% uncovered. The summary does not identify the failure modes or supply paired case-level results for an uncertainty interval.

---

## Repository Structure

```text
cognify-dementia-explanation/
├── README.md
├── configs/
│   └── submission_template.yaml
├── docs/
│   ├── methodology_and_ablations.md
│   └── analysis_code.md
└── experiments/
    ├── check_scores.py
    ├── separator_check.py
    └── analysis/
        ├── comprehension_coverage.py
        ├── absence_compression.py
        ├── absence_architecture_probe.py
        └── absence_official_frontier_dedup.py
```

- [`configs/submission_template.yaml`](configs/submission_template.yaml) preserves the inference settings and prompt instructions. The example list is empty.
- [`docs/methodology_and_ablations.md`](docs/methodology_and_ablations.md): development design, failure analysis, ablations, final generator validation, and organizer-held-out results.
- [`experiments/analysis/`](experiments/analysis/): four **original historical DEV-analysis scripts** for structural comprehension coverage, absent/present/unresolved field counts, and exploratory representation trade-offs.
- [`docs/analysis_code.md`](docs/analysis_code.md): script-by-script provenance, input requirements, run instructions, and scientific limitations.

---

## Reproducibility and Data Availability

The offline check uses the displayed scores and file hashes. The [paired separator experiment](experiments/separator_check.py) needs an authorized development kit. The four original probes use development records and questions to study coverage and lexical variation. See [inputs and limitations](docs/analysis_code.md).

The public template omits both worked examples. The competition harness, case records and private test set are unavailable here, so the repository cannot regenerate the submitted explanations or validate the organizers’ scoring run independently.

## Scope and Disclaimer

This educational project explains a classifier’s output. It has no independent diagnostic role and is unsuitable for clinical use.

## Author

**Miao Chen**  
B.S. Statistics, Minor in Mathematics

University of Illinois Urbana-Champaign

Solo team: **MiaoScope**
