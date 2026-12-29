# Methodology and Ablation Study

## Overview

This project developed an evidence-grounded LLM explanation system for a LightGBM dementia-screening classifier in CognifyChallenge 2026.

The objective was not to improve the underlying classifier or diagnose patients. Instead, the system translated patient-record evidence, model predictions, and feature attributions into concise explanations while balancing four evaluation objectives:

- grounding to the patient record,
- faithfulness to the model's attributed drivers,
- comprehension by a reader who sees only the generated explanation, and
- sensitivity of explanations to differences in model evidence.

Model, prompt, few-shot, and representation decisions were made using development data rather than competition test outcomes. Development subsets were frozen before targeted comparisons; once a subset had been inspected or used to guide design, it was treated as development data rather than as an untouched validation set.

The final system used Qwen2.5-7B-Instruct with 4-bit inference, two few-shot examples, and five model attributions per case.

---

## Problem Setting

The underlying LightGBM model produced a dementia-screening prediction together with ranked feature attributions. For each case, the explanation system received:

- a short patient record,
- record-supported fields and values,
- the classifier's verdict and model probability,
- a confidence category, and
- ranked model attributions with directions indicating whether each feature increased or decreased the model estimate.

The generated output contained two components:

1. a short explanatory note intended for a reader who had not seen the original model inputs, and
2. a structured list of model drivers with field names, values when supported by the record, and attribution directions.

The task therefore required more than producing fluent clinical prose. A useful explanation had to communicate sufficient information for downstream understanding while remaining aligned with the fitted model and with evidence present in the patient record.

---

## Evaluation Framework

The official evaluation combined four complementary criteria:

**Composite = Grounding × (0.20 × Faithfulness + 0.60 × Comprehension + 0.20 × Sensitivity)**

Each component measured a different failure mode:

- **Grounding** checked whether named drivers and quoted values were supported by the patient record. Because grounding acted as a multiplicative factor, unsupported evidence could substantially reduce the overall score.
- **Faithfulness** measured agreement between the generated explanation and the model's highest-ranked feature attributions, including driver identity and direction.
- **Comprehension** measures the gain in answers by an automated reader model given the generated explanation relative to a no-explanation baseline. The underlying case is hidden from that reader. The score does not measure patient comprehension.
- **Sensitivity** measured whether differences between explanations across patients tracked differences in the underlying model evidence.

This multi-objective structure created an important methodological constraint: transmitting more patient information could improve comprehension while simultaneously introducing lexical variation that reduced sensitivity.

The project therefore treated explanation design as a **constrained multi-objective optimization problem**, rather than optimizing any single metric in isolation.

---

## Development and Validation Design

The development workflow was designed to reduce leakage and avoid selecting a system from a single favorable sample.

Several principles were used throughout the project.

### Development-only optimization

Prompt design, few-shot selection, attribution count, representation design, and model comparisons were performed using development cases. Competition test outcomes were not used for model or prompt selection.

### Frozen comparison subsets

For major architecture comparisons, deterministic subsets of development cases were selected before generation. Relevant case characteristics included:

- confidence category,
- record length,
- number of observed and unobserved variables,
- attribution composition,
- amount of explicitly absent information, and
- question type.

Once a subset had been inspected or used to motivate a new design, it was no longer treated as fresh validation.

### Paired comparisons

Competing systems were evaluated on the same cases whenever possible. This reduced case-level variability and made changes in grounding, faithfulness, comprehension, and sensitivity easier to attribute to the representation itself.

### Hard stopping rules

Several unsuccessful branches were terminated rather than repeatedly tuned. Examples included:

- architectures that exceeded the 16 GB deployment constraint,
- variants that damaged exact driver copying,
- representations that produced large sensitivity losses, and
- model challengers that systematically inferred absent findings not explicitly supported by the record.

This was important because the final system had to run reliably under the competition's fixed deployment constraints rather than only produce strong offline scores.

---

## Baseline Architecture

An early stable system, referred to during development as the **v10 baseline**, established the core architecture that was retained in the final submission.

Its main design choices were:

- Qwen2.5-7B-Instruct,
- 4-bit inference,
- deterministic decoding,
- two few-shot examples,
- the top five model attributions,
- exact copying of driver identity and direction,
- record-supported values only, and
- short prose describing the verdict, model probability, confidence category, and five model drivers.

On a 50-case development benchmark, this system achieved approximately:

| Metric | Baseline |
|---|---:|
| Grounding | 1.000 |
| Faithfulness | 0.969 |
| Comprehension | 0.758 |
| Sensitivity | 0.618 |
| Composite | 0.772 |

The baseline scored 0.758 on comprehension, below grounding (1.000) and faithfulness (0.969) but above sensitivity (0.618). Comprehension carried 60% of the weighted sum, so the error analysis focused on the reader’s incorrect answers.

---

## Identifying the Comprehension Bottleneck

Some questions asked about findings explicitly recorded as absent. The record or citable fields often supplied the answer even when the finding fell outside the top five attributions. An explanation limited to those five drivers could omit the answer.

The first experiment tested whether a separate list of findings would help the reader answer these questions.

---

## Ablation 1: Adding Full Absence Information

The synthetic screen appended explicitly absent findings and fields recorded as zero to the baseline note. A numeric zero can have different meanings across fields. The analysis treated missing entries separately.

| Metric | Baseline | Full-absence synthetic screen |
|---|---:|---:|
| Grounding | 1.000 | 1.000 |
| Faithfulness | 0.969 | 0.969 |
| Comprehension | 0.758 | 0.909 |
| Sensitivity | 0.618 | 0.408 |
| Composite | 0.772 | 0.821 |

Comprehension rose from 0.758 to 0.909 and sensitivity fell from 0.618 to 0.408. One possible explanation is that the added vocabulary increased lexical differences between notes with similar top drivers. The comparison changed both the content and the wording, so it could not isolate that effect.

---

## Ablation 2: Structured State Representation

A more structured representation encoded a fixed vocabulary of patient states with compact numeric indicators and, in one variant, additional lexical anchors for the top model drivers.

Offline screening showed that this representation could achieve a strong balance between comprehension and sensitivity.

One synthetic development screen achieved approximately:

| Metric | Structured representation |
|---|---:|
| Grounding | 1.000 |
| Faithfulness | 0.969 |
| Comprehension | 0.920 |
| Sensitivity | 0.642 |
| Composite | 0.874 |

The structured notes scored above the baseline on both comprehension and sensitivity in the synthetic screen. Generating them required looking up, recoding and formatting many fields. With a 16 GB memory limit, some Qwen configurations ran out of memory or produced inconsistent formats. The next experiment used a simpler format.

---

## Ablation 3: Compact Absence Representation

The next representation compressed explicit absent findings into a single hyphen-connected sequence, for example:

```text
Absent:angioplasty--stroke--diabetes--antipsychotic--...
```

The design had two goals:

1. preserve enough semantic information for the reader model to recover the underlying absent findings, and
2. reduce the number of independent lexical dimensions introduced into the sensitivity representation.

Offline screening showed that the compact representation largely restored sensitivity while preserving most of the comprehension gain.

A synthetic screen with additional top-driver anchors achieved approximately:

| Metric | Compact representation screen |
|---|---:|
| Grounding | 1.000 |
| Faithfulness | 0.969 |
| Comprehension | 0.917 |
| Sensitivity | 0.677 |
| Composite | 0.880 |

The final prompt omitted the extra anchors to simplify copying the original field names.

The 0.677 estimate belongs to the anchored synthetic screen. The final Qwen run used no extra anchors and obtained 0.624 in development. Both the representation and the generation process changed. The later [paired check](#paired-separator-check) isolates one change on a separate set of constructed notes.

The final design therefore retained only:

- the original stable top-five explanation architecture, and
- a compact list of findings explicitly recorded as absent and fields with a recorded zero.

This was substantially simpler than the earlier fixed-state representation.

---

## Real-Generator Validation

Synthetic transformation experiments were useful for identifying promising representations, but they did not establish whether the actual constrained generator could execute the design.

The final architecture was therefore tested using real Qwen2.5-7B generation on 50 development cases.

The result was:

| Metric | Final real-Qwen development run |
|---|---:|
| Coverage | 1.000 |
| Grounding | 1.000 |
| Faithfulness | 0.976 |
| Comprehension | 0.844 |
| Sensitivity | 0.624 |
| Composite | 0.826 |

All 50 cases produced usable outputs.

On these 50 cases, comprehension rose from 0.758 to 0.844. Grounding stayed at 1.000, faithfulness rose from 0.969 to 0.976 and sensitivity changed from 0.618 to 0.624.

The final architecture was therefore frozen as:

> **Qwen2.5-7B + 4-bit inference + two few-shot examples + five model attributions + compact list of absent findings and recorded zeros**

No additional representation changes were introduced after the final architecture was selected.

---

## Base-Model Challenger

A late-stage concern was whether the system had become dependent on an early default choice of Qwen2.5-7B.

To test this without reopening the full optimization process, a single modern challenger, Qwen3-8B, was evaluated using the same frozen architecture.

The challenger could:

- load within the available hardware configuration,
- produce valid JSON, and
- often copy the main attribution drivers correctly.

On selected stress cases, Qwen3 sometimes listed unrecorded or explicitly present findings as absent.

At least five of eight stress cases exhibited false-absence behavior, and one case also contained a driver-grounding contradiction.

Because the comparison was intended to test only the base model rather than retune the architecture for the challenger, the Qwen3 branch was terminated according to the pre-specified stopping rule.

The submission retained Qwen2.5-7B. The eight selected cases identify a failure mode under this prompt. A broader comparison would require a representative sample and separate tuning for each model.

---

## Organizer Held-Out Results

After the final submission was frozen, the organizers evaluated the system on the competition's held-out test set.

The official result was:

| Metric | Organizer-held-out test |
|---|---:|
| **Composite** | **0.8091** |
| Grounding | 0.9988 |
| Faithfulness | 0.9673 |
| Comprehension | 0.8195 |
| Sensitivity | 0.6248 |
| Coverage | 0.9850 |

The most informative aspect of the held-out evaluation was the consistency between development and organizer-held-out performance.

| Metric | Final development run | Held-out test |
|---|---:|---:|
| Grounding | 1.000 | 0.999 |
| Faithfulness | 0.976 | 0.967 |
| Comprehension | 0.844 | 0.820 |
| Sensitivity | 0.624 | 0.625 |
| Composite | 0.826 | 0.809 |

Grounding, faithfulness, and sensitivity remained close to their development values, while comprehension showed a moderate decline.

The selected system scored 0.826 on the development cases used for selection and 0.8091 on the organizers’ held-out cases. The available held-out results contain no comparison between formats.

---

## Main Findings

- **Evidence selection.** The five leading attributions explained the classifier’s output. Some questions required additional findings recorded elsewhere in the case.
- **Representation.** A longer list improved automated comprehension in a synthetic comparison, while the sensitivity score fell. The paired experiment below examines the effect of separators with the words held fixed.
- **Generation.** The structured and anchored variants scored well on constructed notes. The compact prompt without extra anchors produced usable outputs on all 50 development cases within the competition limits.

---

## Paired separator check

This follow-up uses 600 **constructed** development notes. Each begins with the model output and the first five attribution fields and directions. From each record paragraph containing `Reported absent:`, take the suffix and extract lowercase alphabetic runs of at least two letters. Keep the same words in the same order. Join them once with spaces and once with double hyphens. Both versions passed the kit's 200-word cap without truncation.

The [experiment](../experiments/separator_check.py) calls `sensitivity` in the distributed development scorer. It compares cosine distances between TF–IDF note vectors with Jaccard distances between the sets of top-five fields. For each representation, TF–IDF weights are fitted across all 600 notes. The same case pairs enter each rank correlation.

| Pair set | Spaces | Double hyphens | Difference |
|---|---:|---:|---:|
| 20,000 pairs, default seed 20260808 | 0.3126 | 0.7403 | +0.4277 |
| All 179,700 unordered pairs | 0.3085 | 0.7368 | +0.4283 |

The word sequences agree after reversing the separator change. The lexical scorer can treat a long hyphenated sequence as a single feature. The result shows how formatting changes the metric on these constructed texts. It cannot decompose the Qwen score, establish better explanations or measure a change in the competition composite. Pairs share cases and are dependent.

## Reproducibility Notes

The repository contains a public template of the submitted configuration, this methodology, and four byte-preserved **historical DEV-analysis scripts** in [`experiments/analysis/`](../experiments/analysis/). Their individual provenance and usage constraints are documented in [`analysis_code.md`](analysis_code.md).

The scripts support parts of the research workflow rather than the complete submission pipeline: they analyze whether facts were structurally carried by a top-five explanation, count observed/absent/unresolved fields, and explore proxy trade-offs among note representations. Some probes use development answer keys and question baselines to rank field candidates **in-sample**; such scripts are exploratory, not independent or held-out validation. Their comprehension and lexical-sensitivity proxies are not equivalent to measured reader-model scores or organizer evaluation.

The four historical scripts expect separately authorized development inputs under `experiments/devkit/cases/`. The [public template](../configs/submission_template.yaml) omits both worked examples. The original inference run used the organizer harness and the two-example prompt. The separate [paired lexical check](../experiments/separator_check.py) uses a local development kit. No organizer cohort, question bank or scorer is distributed here.

Accordingly, the public code does **not** independently reproduce the real-generator development composite or organizer-held-out composite. Synthetic-screen findings, real-generator development results, and organizer-held-out results remain separate evidence categories.

---

## Final System

The final submission can be summarized as:

```text
Base model:          Qwen2.5-7B-Instruct
Quantization:        4-bit
Decoding:            deterministic
Few-shot examples:   2
Model attributions:  top 5
Explanation:         verdict + model probability + confidence +
                     five attributed drivers + list of absent findings and zeros
```

The final system achieved a **0.8091 composite score on organizer-held-out test data**, with **0.9988 grounding**, **0.9673 attribution faithfulness**, **0.8195 comprehension**, **0.6248 sensitivity**, and **0.9850 coverage**.
