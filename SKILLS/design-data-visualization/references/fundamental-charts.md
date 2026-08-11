# Fundamental Charts

Use this branch to choose among common statistical chart families before reaching for a specialized or novel form. A chart is a mapping from data attributes to marks and channels, not a label attached to a dataset.

## Contents

1. Translate the question into a chart task
2. Select a chart family
3. Configure comparison charts
4. Configure ordered and connected charts
5. Configure relationship charts
6. Show distributions
7. Configure matrices and heatmaps
8. Add variables without overloading the view
9. Sketch and compare alternatives
10. Validate the result

## 1. Translate the question into a chart task

Record:

```yaml
task: lookup | compare | rank | trend | relationship | distribution | composition
entity: <what one mark or row represents>
attributes:
  - field: <name>
    type: nominal | ordinal | quantitative | temporal | spatial
    unit: <unit or none>
aggregation: <none, count, sum, mean, rate, or other>
comparison_target: <values, categories, groups, periods, or reference>
```

- Translate the domain question into a specific data question before selecting a chart.
- Decide what to visualize through selection, filtering, derivation, and aggregation; then decide how to visualize it.
- Distinguish a raw observation from an aggregate. A bar height might represent one measured value, a count of rows, a mean, or a rate.
- Preserve the denominator and unit when computing rates, percentages, or normalized values.
- Use a table when exact lookup is primary or when a small number of values is more directly read than compared visually.

## 2. Select a chart family

| Data and task | Primary form | Important condition |
| --- | --- | --- |
| Category + quantity; compare or rank | Bar chart or dot plot | Define aggregation and sort for the task |
| Two values for the same entities; compare change | Slope chart or paired dot plot | Entity matching and two endpoints must be explicit |
| Ordered or temporal field + quantity; inspect change | Line chart | Connecting values must imply a meaningful sequence or continuity |
| Two quantitative fields; inspect association | Scatterplot | Each point must represent the same observational unit |
| One quantitative field; inspect distribution | Histogram, dot/strip plot, ECDF, or box plot | Choose according to sample size and whether shape or summary matters |
| Two categories + quantity; inspect a grid | Heatmap or matrix | Define the value in each cell and order rows and columns |
| Category + subgroup + quantity | Grouped bars, stacked bars, or small multiples | Choose between subgroup comparison and total/composition tasks |
| Several series or groups | Small multiples or filtering | Keep encodings and comparison scales consistent |
| Spatial coordinates + quantity | Symbol map or another geographic view | Also read `geospatial.md`; do not map coordinates that are irrelevant to the task |
| Temporal semantics beyond a simple ordered axis | Temporal view | Also read `temporal.md` |
| Several analytically relevant attributes per item | Multivariate view | Also read `multivariate.md` |

Prefer a familiar chart that directly supports the task. Use an unfamiliar form only when it provides a concrete advantage that survives a comparison with the familiar alternative.

## 3. Configure comparison charts

### Bars and dots

- Use bars for magnitudes compared from a common baseline. Start a quantitative bar axis at zero unless the encoding is explicitly not length.
- Use dots when position is sufficient and a nonzero domain is necessary for meaningful differences. Make the reference or domain break visible.
- Sort nominal categories by value for ranking, alphabetically for lookup, or by a domain order. Preserve ordinal order.
- Prefer horizontal bars for long labels or many categories.
- State whether uncertainty intervals describe estimates, observations, or prediction ranges.
- Do not use bar width or decorative volume to imply a second quantity accidentally.

### Grouped and stacked bars

- Use grouped bars when comparing subgroups within each category is primary. Keep subgroup order stable.
- Use stacked bars when totals and broad composition are primary and components are nonnegative and additive.
- Only the segment on the common baseline supports precise comparison in an ordinary stack. Use small multiples, grouped bars, or a matrix when every component must be compared accurately.
- Use a 100% stack only for proportions sharing the same whole. Show or make available the underlying totals because equal percentages can represent very different sample sizes.
- Use a diverging stack with a meaningful zero for signed values; do not mix signed and unsigned semantics silently.

## 4. Configure ordered and connected charts

- Use lines only when the horizontal field has meaningful order and connecting observations represents continuity or progression.
- Do not connect nominal categories merely because a line looks compact.
- Preserve actual spacing for irregular quantitative or temporal intervals. If equal spacing is intentional, label the axis as categorical.
- Show gaps when data is missing. Do not interpolate across missing periods without disclosing the method.
- Use points or columns when observations are isolated events rather than samples of a continuous process.
- Use an area chart when magnitude relative to a meaningful zero baseline matters. Area requires a zero baseline for honest magnitude reading.
- Use stacked areas only for nonnegative additive series when total and composition over the ordered axis matter. Interior layers lack a common baseline and are difficult to compare.
- Replace a dense “spaghetti” line chart with filtering, direct highlighting, or small multiples. Also read `interaction.md` when selection or filtering is required.
- For index charts, identify the reference period and formula. Relative change answers a different question from absolute value.

Read `temporal.md` for time grain, calendar semantics, intervals, events, seasonality, and streaming behavior.

## 5. Configure relationship charts

- Use a scatterplot for two quantitative variables measured on the same entity or observational unit.
- Inspect overplotting; use smaller marks, transparency, jitter for discretized values, bins, or density summaries as appropriate.
- Keep raw observations accessible when showing a fitted trend or aggregate.
- Report transformations such as logarithms and make their effect on zero and negative values explicit.
- A fitted line describes a model under assumptions; it does not establish causality. Include uncertainty when inference matters.
- Use equal aspect ratio only when slopes, angles, or equality relative to `y = x` must be interpreted geometrically.
- Use a slope chart for matched entities at two ordered endpoints, not as a general substitute for a scatterplot. Too many crossing lines require filtering, grouping, or another view.

Read `multivariate.md` for scatterplot matrices, extra channels, clustering, profiles, and projections.

## 6. Show distributions

- Use a histogram to show frequency across quantitative bins. Expose bin width or boundaries and test whether conclusions survive reasonable alternatives.
- Distinguish counts from density. A density scale integrates to one and is not a count axis.
- Use a dot, strip, or beeswarm plot when individual observations and sample size should remain visible.
- Use an ECDF when cumulative proportion and quantile comparison matter and bin choice would be distracting.
- Use a box plot for compact median, quartile, and spread comparison. Define whiskers and outlier rules; a box plot can hide multimodality and sample size.
- Combine summaries with raw or density views when distribution shape matters.
- Use a Q-Q plot to compare quantiles against another distribution or sample. State the reference distribution and remember that effective interpretation requires statistical context.
- Do not label a point an erroneous outlier solely because it falls beyond a conventional whisker.

## 7. Configure matrices and heatmaps

- Use a matrix when two categorical or ordinal dimensions define cells and a quantity or state is encoded within each cell.
- Define whether a cell contains a raw value, count, rate, aggregate, or relationship.
- Preserve ordinal orders. For nominal axes, choose a task-driven order such as value, domain sequence, clustering, or seriation and disclose derived ordering.
- Distinguish missing cells from observed zeros.
- Use a color scale appropriate to the value semantics and provide values or a lookup path when precise reading matters.
- Consider grouped bars for a small matrix when common-baseline comparison is more important than compact overview.
- A scatterplot matrix is a multivariate construction, not this categorical matrix; read `multivariate.md`.

## 8. Add variables without overloading the view

- First ask whether the additional variable is necessary for the primary task.
- Use faceting when a categorical or ordinal variable defines comparable subsets: create one panel per relevant value using the same chart grammar.
- Keep shared scales when magnitude comparison across panels matters. If panels use independent scales to emphasize shape, disclose that choice prominently.
- Keep category order, channel meanings, aggregation, and reference lines consistent across panels.
- Limit panel count or provide filtering when labels and marks become unreadable.
- Prefer small multiples over stacking or overlapping when separate baselines materially improve comparison.
- Add size, color, or shape to one plot only when those channels remain discriminable and answer named subtasks. Read `multivariate.md` for higher-dimensional cases.

## 9. Sketch and compare alternatives

- Sketch at least two plausible representations when the choice is not obvious.
- Vary the representation, not the underlying question or aggregation, so alternatives remain comparable.
- Include a simple table, bar, line, scatter, matrix, or small-multiple option as a baseline.
- Evaluate each candidate against task fit, statistical honesty, perceptual precision, accessibility, and implementation cost.
- Choose an existing chart before designing a novel one unless the novel form solves a documented failure.
- Prototype with representative dense, sparse, missing, zero, negative, and extreme cases rather than only a clean sample.

## 10. Validation checklist

- The chart answers a specific data question at the declared observational grain.
- Attribute types and units support the selected chart family.
- Aggregation, denominator, normalization, and missingness are visible or disclosed.
- Bars and areas use honest baselines; lines connect a meaningful order.
- Scatterplot points join attributes from the same entity and do not imply causation.
- Histogram bins, box-plot rules, and matrix cell semantics are reproducible.
- Stacks contain additive values and support the intended total or composition task.
- Facets use comparable encodings and scales, or clearly disclose independent scales.
- Overplotting, excessive categories, long labels, and extreme values have been tested.
- A simpler chart or table would not answer the question more directly.

## Source basis and corrections

This branch operationalizes Robert Krueger's lecture on fundamental graphs and Jeffrey Heer, Michael Bostock, and Vadim Ogievetsky's “A Tour Through the Visualization Zoo.” It preserves the lecture's attribute combinations, alternate-design and sketching process, grouped and stacked variants, filtering, and faceting, plus the article's guidance on simple graphics, distributions, small multiples, and principled visual mappings. It adds explicit guards for aggregation, baselines, binning, missing values, matched entities, uncertainty, and cross-branch routing so lecture examples do not become unconditional chart recipes.
