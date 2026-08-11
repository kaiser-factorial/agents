# Encoding, Perception, and Color

Use this cross-cutting branch to map data to marks and channels, predict how viewers will decode those mappings, and choose color that preserves order, identity, contrast, and accessibility. Apply it alongside every relevant chart or data-family branch.

## Contents

1. Write the encoding contract
2. Preserve expressiveness
3. Match channels to the task
4. Evaluate perceptual effectiveness
5. Control salience and visual search
6. Coordinate multiple channels
7. Build intentional groups
8. Add contextual components
9. Select a color-scale family
10. Construct and test color
11. Sketch, critique, and revise
12. Validate the complete encoding

## 1. Write the encoding contract

Describe the proposed mapping before styling it:

```yaml
task: <lookup, compare, rank, relate, find, trace, summarize, or explain>
items:
  entity: <what one data item represents>
  mark: point | line | area | text | compound
encodings:
  - attribute: <field>
    type: nominal | ordinal | quantitative | temporal | spatial
    role: primary | secondary | context | highlight
    channel: <position, length, size, color, shape, orientation, or other>
    scale: <domain, range, transform, and missing-value behavior>
context: [<axes, labels, legend, reference, annotation>]
```

- Map data items to marks and data attributes to channels.
- State whether a position comes directly from data, from a scale, or from a layout algorithm. Do not invite measurement of an arbitrary layout coordinate.
- Assign the most task-relevant attribute the most effective available channel.
- Distinguish identity channels, which answer “which kind?”, from magnitude channels, which answer “how much?” or “in what order?”.
- Treat text as an identity and exact-value path, not as decoration.
- Record scale transforms, clipping, aggregation, and missing-value treatment as part of the encoding.

## 2. Preserve expressiveness

An expressive encoding shows the relations present in the data and does not invent relations that are absent.

- Encode nominal values without an implied order. Hue, shape, labels, and separated regions can express identity; ordered size or lightness usually cannot.
- Encode ordinal values with a visibly ordered channel such as position, length, size, or monotonic lightness.
- Encode quantitative values with a magnitude channel and a scale whose geometry matches the transform.
- Use a diverging treatment only when the data has a meaningful center, threshold, or reference.
- Use connection only for a declared relationship or sequence. A line between marks asserts structure.
- Use area, volume, or width only when the entire geometric property, not a hidden radius or diameter, is proportional to the value.
- Avoid 3D perspective for ordinary quantitative comparison. Perspective, occlusion, and depth alignment introduce relations and distortions unrelated to the data.
- Keep the displayed effect proportional to the data effect under the declared scale. Do not use decorative geometry to amplify change.
- Distinguish unknown, missing, not applicable, zero, filtered, and out-of-range values.

## 3. Match channels to the task

Use these as task-dependent defaults, not universal laws.

| Attribute or task | Prefer | Use cautiously |
| --- | --- | --- |
| Quantitative comparison | Position on a common scale, then length | Angle, area, volume, saturation, or hue |
| Quantitative lookup | Position plus axis, label, or direct value | Color without a readable legend |
| Ordinal sequence | Ordered position, length, size, or monotonic lightness | Unordered hue or shape |
| Nominal identity | Spatial separation, hue, shape, or direct label | Size, lightness, or orientation when they imply rank |
| Part-to-whole | Common-baseline lengths when precision matters | Angles, arcs, or areas for precise comparison |
| Geographic location | Spatial position fixed by geometry | Replacing true position with a more accurate but false channel |
| Relationship or path | Connection, containment, or aligned position | Proximity alone when the layout is algorithmic |
| Highlight or search | One strong contrast against a quiet context | Several simultaneous accent channels |

For quantitative magnitude, a useful rough ordering is common-scale position, unaligned position or length, angle or area, color lightness or saturation, then volume. Exact performance depends on layout, mark size, density, task, and audience. Do not cite one ranking as a guarantee.

- Use lower-ranked channels for secondary context when precise reading is not required.
- Prefer redundant encoding for an essential distinction, especially when color or small marks are involved.
- Avoid pie or donut charts when precise slice comparison, many categories, or labeling density matters. A small part-to-whole display with few well-separated slices can be acceptable when approximate composition is the task.
- Read `fundamental-charts.md` for chart-family baselines and `multivariate.md` before adding several attributes to one mark.

## 4. Evaluate perceptual effectiveness

Evaluate effectiveness along five separate dimensions:

### Accuracy

- Ask how accurately viewers must estimate, compare, or retrieve magnitude.
- Use aligned position or length for high-precision comparisons.
- Do not expect precise judgments from area, angle, color, or volume without labels or another lookup path.
- Test the actual decision, not only whether viewers can describe the chart.

### Discriminability

- Ask how many distinct states viewers can separate at the rendered mark size.
- Test channels in their final spatial arrangement; alignment and surrounding marks change discriminability.
- Reduce categorical cardinality through domain grouping, filtering, search, or faceting before inventing more colors or shapes.
- Preserve contextual distribution when isolating subsets; use a subdued reference layer if needed.
- Do not adopt a universal maximum such as “five colors.” Capacity depends on palette, size, separation, frequency, display, and task, but it falls rapidly as categories and channels multiply.

### Salience

- Ask what attracts attention first and whether that matches the analytical priority.
- Reserve the strongest contrast for the intended focus.
- Do not let a large mark, saturated region, animation, or dark border become salient merely because of styling.

### Separability

- Ask whether viewers must attend to each encoded attribute independently.
- Prefer separable combinations such as position and hue when each variable must be queried alone.
- Treat width and height, or related shape dimensions, as integral when viewers naturally perceive them holistically.
- Avoid placing two critical variables on channels that interfere or create a difficult conjunction search.

### Grouping

- Ask which marks form a perceptual unit before a legend is read.
- Check whether proximity, similarity, connection, enclosure, continuity, and closure tell the same structural story.
- Remove accidental groups produced by panel spacing, background bands, gridlines, or repeated color.

## 5. Control salience and visual search

- Use a single strong feature difference for rapid target finding when possible.
- Avoid requiring users to find “red triangles among red circles and blue triangles”; conjunctive searches are slower and more effortful than a single-feature contrast.
- Remember that popout is context dependent. A feature that is salient in a sparse field may disappear in a dense or heterogeneous one.
- Keep background and contextual marks quiet but still legible. Faded context must not become inaccessible.
- Use motion only for a transient state change or named temporal task. Persistent or decorative motion captures attention repeatedly.
- Direct attention with annotations, reference marks, or staged disclosure when a static accent is insufficient.
- Test search with representative density and category counts, not a simplified demo.

Do not encode a fixed pre-attentive time threshold as a harness guarantee. Experimental timing depends on the task, stimulus, and viewing conditions.

## 6. Coordinate multiple channels

- Give each channel one declared semantic role.
- Avoid reusing the same hue for unrelated meanings across panels.
- Use redundancy deliberately: for example, color plus direct label for an important category or color plus sign/position for positive versus negative.
- Do not double-encode by accident. A faceted category already has a spatial identity; repeating it in color may be unnecessary or may free color for another variable.
- Limit the number of simultaneous variables when users must tune into one. Split, facet, filter, or coordinate views instead.
- Use integral encodings only when holistic shape is the intended signal and exact component reading is secondary.
- Keep channel semantics stable across small multiples, states, filters, and animation frames.
- Document computed channels such as force-layout position, uncertainty bands, and model lines separately from observed attributes.

## 7. Build intentional groups

Gestalt principles are design forces, not a rigid universal ranking.

- **Proximity:** place related elements closer than unrelated elements, with enough spacing to survive resizing.
- **Similarity:** reuse color, shape, texture, or orientation only when shared membership is intended.
- **Connection:** use lines or connectors for explicit relationships; connection usually overrides weaker similarity cues.
- **Enclosure:** use boundaries or background regions for declared sets, facets, or selected groups. Avoid unnecessary boxes around every element.
- **Continuity:** align marks and paths when tracing a sequence or trend matters; reduce crossings that create false continuations.
- **Closure:** ensure gaps, cropped regions, and partial contours do not imply a completed shape or missing boundary unintentionally.

When principles conflict, test the named task. A grouping rule that supports overview may hinder exact lookup or path tracing.

## 8. Add contextual components

Marks and channels are insufficient without decoding support.

- Label axes with the variable, unit, transform, and time or spatial semantics.
- Use ticks and gridlines only at useful reference values; keep them subordinate to the data.
- Provide a legend for unfamiliar mappings and direct labels when lookup speed or accessibility justifies the space.
- Align legend order with visual, ordinal, stacked, or reading order.
- Use reference lines for meaningful targets, baselines, thresholds, or comparisons and label what they represent.
- Separate observed values, uncertainty, fitted models, forecasts, and annotations through both style and legend language.
- Use a descriptive title and subtitle for explanatory work; avoid titles that assert a conclusion the evidence does not support.
- Annotate the evidence and its context rather than narrating decorative shapes.
- Preserve source, denominator, sample size, and uncertainty near the view when they affect interpretation.

Decoration can support tone, engagement, memory, or explanation, but remove it when it competes with data, invents scale, changes grouping, or captures attention without a task. Do not optimize a numeric “data-ink ratio” at the expense of necessary context or accessibility.

## 9. Select a color-scale family

Choose color by semantic role before choosing hues.

| Data role | Scale family | Required structure |
| --- | --- | --- |
| Ordered magnitude | Sequential | Monotonic perceived lightness; one directional progression |
| Signed deviation or threshold | Diverging | Meaningful center plus two ordered arms |
| Category identity | Categorical | Distinct hues with broadly comparable salience |
| Cyclic quantity | Cyclic | Endpoints meet without a false discontinuity |
| Focus or selection | Highlight | Strong accent against a quiet context |
| Missing or unavailable | Status color/pattern | Visibly separate from every valid data value |

### Sequential

- Use lightness as the primary order cue. A single hue is simple; a multi-hue ramp is acceptable only when perceived order remains monotonic.
- Decide and label which end represents more. Do not assume every audience reads dark as high.
- Avoid a rainbow ramp for ordinary magnitude: hue changes introduce false boundaries and ambiguous order.

### Diverging

- Use only for a defensible zero, target, baseline, midpoint, or other reference.
- Use a neutral center and two distinguishable hue arms with comparable lightness progression.
- Do not center the palette at the data midpoint merely because the software default does so.
- Decide whether the numeric domain should be symmetric around the reference; palette symmetry does not require hiding unequal real ranges.

### Categorical

- Keep non-highlight categories at similar salience unless priority is encoded intentionally.
- Prefer a few named, distinguishable colors. For high cardinality, group, facet, filter, label, or search instead of cycling through barely separable hues.
- Keep category-color assignments stable across views and sessions when comparison depends on memory.
- Treat cultural color meanings as hypotheses, not universals. Explain safety, political, financial, or status semantics when ambiguity is consequential.

### Cyclic and highlight

- Use a cyclic palette for direction, phase, angle, day-of-year, or another quantity whose endpoints are adjacent.
- Use one accent family for selection or emphasis and suppress competing accents.
- Preserve selected-state meaning without color alone through outline, shape, label, pattern, or position.

## 10. Construct and test color

- Use a perceptually oriented space such as CIELAB/LCh or OKLab/OKLCh for interpolation and distance reasoning, then verify the final display gamut. These spaces are approximately, not perfectly, perceptually uniform.
- Do not use numeric RGB or HSL distance as perceptual distance. RGB describes device primaries; HSL/HSV is convenient but not uniform.
- Preserve monotonic lightness in sequential scales and matched lightness progression across diverging arms.
- Check gamut clipping; clipped colors can collapse distinctions or break a lightness sequence.
- Use lower chroma for large filled regions and sufficient contrast for small marks. Perceived color changes with mark size.
- Test palettes on the actual background and with surrounding colors. Simultaneous contrast can change apparent lightness and hue.
- Distinguish data-mark contrast from text and interface contrast. WCAG text contrast is necessary for labels and controls but is not by itself proof that data colors are distinguishable.
- Avoid relying on red versus green. Test common color-vision-deficiency simulations, grayscale, low contrast, and projector-like conditions.
- Provide redundant cues for essential categories, status, sign, and selection.
- Use a vetted palette library when possible, but validate its family, domain, background, mark size, and accessibility for the current task.
- Show scale endpoints, center, units, missing values, and clipping in the legend.

## 11. Sketch, critique, and revise

Use sketching as a reasoning loop, not a presentation exercise.

1. Define the requirements and the visual queries the design must support: find, compare, trace, identify, estimate, or summarize.
2. Externalize several low-cost alternatives before polishing one.
3. Inspect each sketch as a new viewer: what is seen first, what groups, what can be compared, and what requires a legend?
4. Modify marks, channels, grouping, and context in response to that critique.
5. Repeat the see-move-see loop, then prototype the strongest alternatives with representative data.
6. Delay aesthetic refinement until task and encoding failures have been addressed.
7. Ask another representative viewer to perform the visual queries when risk or audience breadth justifies it.

Distinguish concept sketches, which organize ideas, from prototype sketches, which approximate the final view. Lines, arrows, and enclosures are semantically flexible during ideation; define their meanings before implementation. Treat the cited expert-versus-novice sketching study as suggestive evidence from a very small sample, not a general performance law.

## 12. Validate the complete encoding

- Every mark has a declared data item or contextual role.
- Every channel has one declared attribute or layout role.
- Nominal, ordinal, quantitative, temporal, and spatial relations are expressed without invented order or structure.
- The primary task uses the most effective available channel.
- Required distinctions survive actual mark size, density, alignment, and display conditions.
- Salience points to analytical priority rather than decoration or accidental contrast.
- Multi-channel combinations are separable or intentionally integral.
- Proximity, similarity, connection, enclosure, continuity, and closure do not create competing group structures.
- Axes, labels, legends, references, annotations, units, and uncertainty make the view decodable.
- The color family matches sequential, diverging, categorical, cyclic, highlight, or missing-value semantics.
- Color order, center, contrast, gamut, background, and color-vision-deficiency behavior have been tested.
- Essential meaning remains available without color, hover, animation, or fine visual acuity alone.
- At least one plausible alternative has been sketched and rejected for a stated task-based reason.

## Source basis and corrections

This branch operationalizes Robert Krueger's lectures on graphical encoding, graphical perception, and color; Colin Ware's chapter “Creative Meta-seeing”; and Chun-Heng Ho and Hang-Qing Zhang's study of visual thinking in product-design sketching. It preserves marks and channels, expressiveness and effectiveness, graphical-perception rankings, discriminability, salience, separability, Gestalt grouping, contextual components, color perception and scale families, and iterative visual critique. It adds harness-ready contracts and guards where course shorthand could be overgeneralized: perceptual rankings are task dependent, pre-attentive timing and categorical-color limits are not fixed guarantees, perceptual color spaces are approximate, cultural semantics vary, accessibility requires redundant cues, and the expert-novice sketching findings come from a very small study.
