# Temporal visualization

Use this branch when time is recorded explicitly and change, order, duration, recurrence, temporal context, or temporal relationships affect the analytical question.

## 1. Define the temporal semantics

Classify the records before selecting a view:

- **Measurement:** A quantity or state observed at a time, such as temperature, revenue, or system load.
- **Event:** Something happened at a time, such as an alarm, message, transaction, or incident.
- **Interval:** An event or state has a start and end, such as a task, admission, outage, or session.
- **Sequence:** Ordered events form a process, path, episode, or history.

Record:

```yaml
temporal_entity: measurement | event | interval | sequence
time_structure: linear | cyclic | hierarchical | branching
time_value: point | span | uncertain-point | uncertain-span
sampling: regular | irregular | event-driven
resolution: <recorded granularity>
display_grain: <chosen aggregation grain>
calendar: <calendar system if relevant>
timezone: <zone or unknown>
task: trend | compare | change | anomaly | periodicity | duration | sequence | schedule | forecast
```

Distinguish recorded precision from true certainty. A date stored as `2026-08-11` may mean an exact day, an unknown time within that day, or a reporting bucket.

Before transforming time:

- parse timestamps explicitly and preserve their timezone or offset;
- define how daylight-saving changes, leap days, business calendars, and missing periods are handled;
- define interval boundary semantics, such as closed, open, or half-open;
- preserve actual elapsed time for irregular samples rather than spacing observations by row index;
- distinguish zero from missing, not observed, and not applicable;
- avoid joining points across unknown gaps unless the connection is explicitly marked.

## 2. Match the time structure to the task

- **Linear or chronological:** Use when order, trend, change, or elapsed time is central.
- **Sequential:** Use when relative order matters more than absolute dates.
- **Cyclic:** Use for repeated positions within days, weeks, seasons, or other known periods.
- **Hierarchical:** Use when patterns must be compared across nested resolutions such as year, month, week, day, and hour.
- **Branching:** Use when alternative decisions or possible event paths matter; do not force alternatives onto one linear timeline.

Prefer a left-to-right linear axis for ordinary chronological reading. Reverse or vertical time only when the domain convention or layout provides a concrete advantage.

Do not use cyclic or radial layouts merely because a calendar repeats. Use them only when wraparound continuity or phase is part of the question.

## 3. Choose temporal resolution and transformation

Choose display grain from the analytical task, not from the storage format.

- Aggregate only after checking whether totals, means, medians, rates, maxima, or event counts preserve the phenomenon.
- Use aligned bin boundaries across views intended for comparison.
- Show sample count, coverage, or uncertainty when aggregation stability varies by period.
- Preserve spikes with maxima, quantiles, ranges, or annotations when averaging would erase them.
- Avoid displaying a finer grain than the recorded precision supports.
- Expose zoom or drill-down when one fixed grain cannot support both overview and detail.

Use seasonal-trend decomposition to inspect trend, recurring seasonal structure, and remainder when a defensible period exists. State the period and method. Treat decomposition as a model-derived view, not as raw observations or proof of causality.

Index values to a baseline only when relative change is the task. State the reference time and retain access to the original units.

## 4. Select the representation

| Data and task | Default representation | Required cautions |
|---|---|---|
| One regularly or irregularly sampled quantity | Line chart | Position samples at actual times; mark gaps and uncertainty; test aspect ratio. |
| Sparse measurements or values at discrete periods | Point, stem, or bar chart | Do not imply continuous change between isolated observations. |
| Range or uncertainty over time | Line with band, interval marks, or high-low bars | Explain whether the band is variability, uncertainty, range, or forecast interval. |
| Several comparable series | Directly labeled lines | Limit simultaneous lines; emphasize the task-relevant series. |
| Many series | Small multiples, grouped summaries, filtering, or highlighting | Use shared scales for comparison unless a deliberate exception is labeled. |
| Item by time with dense values | Matrix or heat map | Order rows meaningfully; disclose color scale and bin grain; provide exact-value access. |
| Component totals over time | Stacked area or stacked bars | Only the baseline series has a stable position; internal trends are difficult to compare. |
| Proportional composition over time | 100% stacked area or bars | Total magnitude is removed; pair with totals when both matter. |
| Event occurrences | Event plot, dot timeline, or sequence view | Preserve simultaneous events, order, density, and event attributes. |
| Durations or schedules | Interval timeline, Gantt chart, or scarf plot | Distinguish planned from actual time; show overlap and dependencies only when relevant. |
| Rank change | Bump or rank chart | Keep direction of better/worse ranking explicit and limit crossing clutter. |
| Category splits, merges, or transitions at discrete times | Alluvial view | Use only when flow or membership change is the task; exact values and long sequences are difficult. |
| Relationship between two changing quantities | Connected scatterplot or time curve | Label direction and selected times; the temporal axis is indirect. |
| Periodic pattern | Calendar heat map, cycle plot, or faceted period view | Align the cycle boundary with the domain and compare across complete cycles. |
| Compact per-item history | Sparkline | Pair with current value, units, and reference context; do not rely on the sparkline for exact reading. |
| Streaming or live data | Persistent history plus current-state window | Keep a stable time-to-position mapping and prevent updates from erasing context. |

Use a table or annotated event list when exact timestamps and textual details are more important than pattern.

## 5. Design line and area charts carefully

Aspect ratio changes perceived slope. Test plausible ratios against the task and available display; do not automatically force an “average 45-degree slope.” Preserve comparable ratios across panels.

- Label time units and timezone when ambiguity is possible.
- Use a continuous time scale for elapsed-time reasoning.
- Make scale breaks, compressed periods, or nonuniform time explicit.
- A zero baseline is generally required for area and bar magnitude, but not automatically for line charts; choose a defensible line-chart range and disclose truncation.
- Do not smooth with splines unless the implied between-sample behavior is defensible. Curves can overshoot observations or suggest measurements that never occurred.
- Use annotations to identify domain events that explain or contextualize changes without asserting causality.

For stacked areas and streamgraphs:

- Prefer stacked area for part-to-whole change when approximate composition is sufficient.
- Place the most important series on a stable baseline or use small multiples.
- Use a streamgraph only when overall thematic flow matters more than exact quantities; its moving baseline prevents ordinary y-axis reading.
- Do not interpret wiggle or layer thickness without a clear legend and scale explanation.

Use horizon charts only when vertical compactness is critical and the audience can decode banding, folding, and color. Provide a conventional detail view because exact values and sign can be difficult to follow.

## 6. Show periodic and hierarchical patterns

Use calendar-like grids or faceted cycles to compare periodic positions while preserving repeated higher-level periods.

Examples:

- hour within day, faceted by date;
- day within week, faceted by month or year;
- month within year, faceted by year;
- season within year across multiple regions or categories.

Avoid mixing incomplete cycles with complete cycles without marking coverage. Keep the same color and value scale across comparable facets.

Radial or spiral layouts may remove the visual discontinuity between the end and start of a cycle, but radial length, angle, and area are harder to compare than aligned Cartesian position. Prefer Cartesian cycle plots or calendar grids when precise comparison dominates.

## 7. Handle events, intervals, and sequences

For events:

- preserve timestamp precision and collisions;
- encode category or severity with a channel that remains visible under density;
- aggregate only when individual identity is not required;
- provide access to event details without making hover the only route.

For intervals:

- encode start and end by aligned position and duration by length;
- differentiate ongoing, censored, uncertain, and completed spans;
- distinguish overlap from dependency;
- avoid drawing dependency arrows when the question is only duration or concurrency.

For sequences:

- preserve order even when absolute times are hidden;
- show dwell time separately when unequal delays matter;
- use aligned rows or small multiples to compare repeated sequences;
- expose the rule used to group or align sequences.

Use juxtaposed panels or annotated timelines for storytelling when temporal episodes and context matter more than quantitative comparison. Make any compressed, expanded, reordered, or omitted time explicit.

## 8. Scale to long ranges and many series

Do not solve density by adding opacity alone. Choose among:

- small multiples with shared axes;
- grouping or statistically justified summaries;
- task-driven filtering;
- focus plus context;
- highlighting with the remaining series muted;
- overview plus detail using brushing and linking;
- zoom with visible range and reset controls;
- matrices, horizon charts, or aggregation when the decoding cost is acceptable.

Keep the overview stable while the detail changes. Do not let filtering silently change axes, normalization, or class boundaries in ways that invalidate comparison.

## 9. Combine time with other dimensions

For spatiotemporal data, read `geospatial.md` as well.

- Use trajectories or lines when movement paths matter.
- Use small-multiple maps when spatial comparison across selected times matters.
- Use a map plus linked timeline when both geographic pattern and exact temporal evolution matter.
- Use color, symbol, or animation to encode time on a map only when geographic position already occupies spatial channels and the temporal encoding remains decodable.
- Preserve spatial and temporal sampling resolution; do not imply continuous motion across large tracking gaps.

When two non-temporal quantities are central, use a connected scatterplot or time curve to show their joint evolution and label direction, selected dates, and loops. Use this only when the relationship path matters more than reading time from a direct axis.

## 10. Use interaction and animation deliberately

Link interaction to a named task:

- brush a range to compare periods;
- zoom to change temporal grain;
- filter or highlight series to reduce competition;
- show exact values and event details on focus;
- replay or scrub an animation to inspect a particular episode.

Animation is usually stronger for presentation than analysis because it removes overview, hinders comparison, and is vulnerable to change blindness.

- Provide pause, replay, speed, and scrubbing controls.
- Preserve a static trace, small multiples, or summary for comparison.
- Do not encode essential values only in motion.
- For streaming data, keep historical context rather than continuously replacing the display.

## 11. Reject common failure modes

Do not approve the design until these checks pass:

- Timezone, calendar, timestamp precision, and interval semantics are known or disclosed.
- Measurements, events, intervals, and sequences are not conflated.
- Irregular samples use actual temporal spacing.
- Missing periods are not drawn as observed continuity.
- Aggregation grain and statistic match the question and do not erase important extremes.
- Cyclic analysis uses a defensible period and marks incomplete cycles.
- Multiple series remain distinguishable without relying on color alone.
- Stacked areas are not used for precise comparison of interior series.
- A 100% composition view does not conceal totals without a companion view.
- Smoothing, decomposition, indexing, forecasting, and normalization are labeled as transformations.
- Radial, spiral, horizon, streamgraph, and alluvial layouts are used only when their specific advantage exceeds their decoding cost.
- Animation has a static analytical alternative and user controls.
- Axes, units, scale breaks, resolution, and uncertainty are visible.
- A table, event list, or simpler Cartesian view is considered when exact reading matters.

## Source basis

This branch distills and operationalizes:

- Robert Krueger, *Information Visualization, Week 8: Visualization of Time-Varying Data* (Spring 2026 lecture).
- Wolfgang Aigner, Silvia Miksch, Heidrun Schumann, and Christian Tominski, *Visualization of Time-Oriented Data*, 2nd ed., Chapter 2, “Historical Background” (Springer, 2023).

The branch corrects two lecture shortcuts: banking every line chart to an average 45-degree slope is not a universal rule, and stacked-area comparison is limited primarily by unstable baselines for interior layers rather than by width being the only meaningful dimension.
