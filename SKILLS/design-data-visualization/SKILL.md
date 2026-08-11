---
name: design-data-visualization
description: Design and validate data visualizations by translating domain goals into answerable data questions, defensible transformations, marks, channels, layouts, interactions, and checks. Use for analytical question formulation, data characterization, transformation planning, visualization or chart selection, graphical encoding, perceptual critique, color, visualization specifications, data-viz harness inputs or outputs, and fundamental statistical, geographic, temporal, multivariate, tree, network, or interactive visualization.
---

# Design Data Visualization

Turn a domain goal and dataset into a compact, testable visualization specification. Choose a chart only after defining the question, observational grain, and transformations. Prefer task fit and truthful encoding over novelty or decoration.

## Core workflow

### 1. Establish the use and audience

Classify the purpose as **explore**, **confirm**, or **explain**. Record the audience, their expertise, the decision they need to make, and whether they will interact with the result.

Do not force a visualization when exact text, a table, or an automated calculation answers the task more directly. Visualization is most useful when human judgment, comparison, pattern finding, or explanation remains part of the work.

### 2. Translate the domain question into a data question

Preserve the domain question, but rewrite it into terms the available data can answer. Define:

- entity or population;
- measure and unit;
- statistic or operation;
- subset and denominator;
- comparison or reference;
- spatial and temporal extent;
- observational and display grain;
- uncertainty and claim boundary.

Reject ambiguous prompts such as “Did the policy improve safety?” until “improve,” “safety,” the comparison, and the time and place are operationalized. A descriptive before-and-after chart can show change; it cannot by itself establish that an intervention caused the change.

### 3. Characterize the data before transforming it

Identify what one row or item represents and what each relevant field means. Record:

- attribute type: nominal, ordinal, quantitative, temporal, spatial, or relational;
- measurement properties: interval or ratio, discrete or continuous, cardinality, hierarchy, and valid ordering;
- unit, valid range, and whether values are additive;
- missing, zero, filtered, not-applicable, censored, and unknown states;
- temporal sequence, duration, cycle, hierarchy, and resolution;
- spatial role: coordinate, point, path, region, containment, or category;
- relationship semantics: direction, weight, multiplicity, and parent-child validity.

Treat these properties as constraints, not labels. For example, ordinal categories permit ordering but not meaningful numeric distance; an average is not defensible merely because values are stored as numbers.

### 4. Build a transformation ledger

Transformations are part of the analytical claim, not implementation cleanup. List every consequential operation, including selection, filtering, sampling, joining, aggregation, binning, normalization, rescaling, imputation, geocoding, projection, time alignment, smoothing, clustering, dimensionality reduction, forecasting, and other modeling.

For each operation, record:

- input and selection criteria;
- parameters and statistic;
- output grain, unit, and denominator;
- information lost or assumptions introduced;
- whether users can recover or inspect original values.

Apply these guards:

- Make filter, top-k, and sampling criteria visible; disclose how representative a sample is.
- Define aggregation as grouping by named fields plus a named statistic. Show sample size, exposure or base rate, variation, and uncertainty when they affect interpretation.
- Remember that identical averages or bars can hide very different underlying distributions.
- Treat bin boundaries, time windows, smoothing, normalization, and log transforms as interpretive choices. Preserve original units or a route back to them.
- Never silently impute missing values, connect unknown gaps, or merge observations with incompatible units or grains.
- Distinguish observed values from derived, imputed, smoothed, clustered, projected, forecast, or model-estimated values.

### 5. Route to every applicable branch

Load every applicable file under `references/`; branches compose.

- Read `references/encoding-perception-color.md` completely whenever selecting or critiquing marks, channels, visual hierarchy, perceptual accuracy, discriminability, salience, grouping, contextual components, color, contrast, or accessibility. This branch is cross-cutting and usually accompanies every data-family branch.
- Read `references/fundamental-charts.md` completely for bars, dots, lines, areas, scatterplots, distributions, grouped or stacked views, matrices, heatmaps, small multiples, faceting, or another common statistical chart.
- Read `references/geospatial.md` completely when location, distance, direction, containment, spatial distribution, geographic regions, routes, trajectories, rasters, projections, or maps affect the question.
- Read `references/temporal.md` completely when timestamps, dates, durations, event sequences, trends, seasonality, temporal resolution, schedules, streaming data, or change over time affect the question.
- Read `references/trees-networks.md` completely when nodes, edges, parent-child relationships, hierarchies, adjacency, paths, connectivity, communities, flows, or graph structure affect the question.
- Read `references/multivariate.md` completely when several attributes per item, pairwise relationships, high-dimensional profiles, clustering, glyphs, parallel coordinates, or dimensionality reduction affect the question.
- Read `references/interaction.md` completely when users must select, navigate, filter, reconfigure, change granularity, inspect details, coordinate views, retain history, or extract results.

Treat space as an ordinary attribute when location is present but not analytically important; do not select a map solely because coordinates exist. For mixed tasks, combine all applicable branches rather than forcing the problem into one family. Identify a missing branch instead of inventing branch-specific rules.

### 6. Specify the visualization

Choose the simplest view that supports the data question. Produce one primary recommendation and, when the choice is genuinely close, one alternative with the condition that favors it.

Specify:

- transformations and their parameters;
- marks and field-to-channel mappings;
- scales, axes, coordinate system, projection, or layout;
- grouping, ordering, faceting, aggregation, and binning;
- interaction only when it answers a named task;
- uncertainty and sample-size treatment;
- labels, legends, units, annotations, and accessibility behavior.

### 7. Validate with answerable tasks

Do not approve a visualization because it merely looks plausible. Ask target users, or simulate their tasks when user testing is unavailable:

- Can they answer the intended data question from the visualization?
- Can they answer it accurately and efficiently?
- Do they interpret the aggregation, uncertainty, and claim boundary correctly?
- Can they identify filters, state changes, missingness, and modeled values?

Then check:

- **Semantic fit:** Marks represent the actual observational unit and answer the stated question.
- **Statistical honesty:** Denominators, bins, missingness, sample sizes, variation, and uncertainty are visible or disclosed.
- **Perceptual fit:** The most important comparison uses a sufficiently precise channel.
- **Accessibility:** Meaning does not depend on color, hover, motion, or fine detail alone.
- **Implementation fit:** Required data, transformations, and interactions exist in the target harness.
- **Alternative test:** A table, direct label, bar chart, or small multiple would not answer the task more directly.

## Cross-branch invariants

Apply these rules even when the applicable reference does not repeat them:

- Use direct labels or a table when exact lookup is the primary task.
- Reserve area, stacking, and part-to-whole displays for nonnegative additive quantities with a defensible total.
- Use color by semantic role—categorical identity, ordered magnitude, or divergence around a meaningful reference—not by aesthetic preference. Redundantly encode essential meaning.
- Do not treat a map projection, force-directed position, cluster, community, PCA/UMAP position, or other computed layout as directly measured truth. Explain what distance and position do and do not mean.
- Validate that a supposed tree is acyclic and has the intended parent rule; do not erase multiple-parent or cross-link structure to obtain a tree-shaped picture.
- Preserve stable item keys across linked views. Preserve layout when comparing states unless movement itself carries meaning.
- Make interaction state visible and provide reset, undo, or history when actions can compound. Preserve filters, selections, parameters, and provenance when users export results.
- Separate zero, missing, filtered, not applicable, and out-of-range values visually and semantically.
- Do not encode causal language, continuity, precision, or certainty that the data and method do not support.

## Default output contract

Follow the user's or harness's schema when supplied. Otherwise emit:

```yaml
purpose: <explore | confirm | explain>
audience: <reader, expertise, and decision>
domain_question: <question in domain language>
data_question:
  task: <answerable analytical operation>
  entity: <population or item>
  measure: <field and unit>
  statistic: <count, rate, median, relationship, etc.>
  subset: <included observations>
  comparison: <baseline or groups>
  extent: <time and space>
  grain: <observational and display grain>
claim_boundary: <what the result can and cannot establish>
data_semantics:
  attributes: [<field, type, role, unit>]
  denominator: <exposure or none>
  missing_states: [<missing, zero, filtered, not applicable, etc.>]
transformations:
  - operation: <filter, aggregate, bin, normalize, model, etc.>
    parameters: <criteria or settings>
    output_grain: <resulting unit of observation>
    loss_or_assumption: <information removed or introduced>
branches: [<applicable reference families>]
recommendation:
  form: <chart or view>
  marks: [<mark types>]
  encodings: [<field -> channel mappings>]
  layout: <scales, projection, facets, or coordinate system>
  interactions: [<task-linked interactions>]
rationale: [<data or task property -> design decision>]
risks: [<misinterpretation or data-quality hazards>]
alternative:
  form: <meaningfully different option>
  prefer_when: <condition favoring it>
validation: [<question-based tests the harness can assert>]
assumptions: [<unstated inputs supplied by the designer>]
```

Keep rationale operational: name the data property or task that caused each decision. Avoid generic claims such as “clear,” “engaging,” or “intuitive” without a testable mechanism.
