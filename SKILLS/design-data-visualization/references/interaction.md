# Interaction

Use this branch when a visualization must support exploration, navigation, filtering, comparison, or retrieval through user action. Interaction must answer a named analytical task; animation or hover alone does not make a view meaningfully interactive.

## 1. Define the interaction contract

For each interaction, record:

```yaml
task: <what the user is trying to learn or accomplish>
target: data | mapping | view
action: <select, pan, zoom, filter, reorder, aggregate, remap, or inspect>
state_change: <what changes>
feedback: <visible response>
reversible: true | false
state_visibility: <where active state is shown>
persistence: transient | session | shareable
```

The Shneiderman sequence—overview first, zoom and filter, then details on demand—is a useful starting scaffold, not a mandatory order for every task.

## 2. Cover the relevant user tasks

- **Overview:** establish scope, distribution, and major structure.
- **Zoom:** inspect a region or level at greater detail.
- **Filter:** remove items that do not meet explicit criteria.
- **Details on demand:** retrieve attributes for a chosen item or aggregate.
- **Relate:** reveal connections, counterparts, or the same records in another view.
- **History:** revisit, undo, compare, or replay prior states.
- **Extract:** save results, selected records, or query parameters.

Do not force overview first when the user begins with a known-item lookup, alert, or precise query.

## 3. Choose an interaction mechanism

| Mechanism | Changes | Use for |
| --- | --- | --- |
| Select or brush | Data state | Identify items, compare subsets, or drive linked views |
| Details panel | Visible attributes | Inspect exact values without crowding the overview |
| Geometric zoom | View scale | Enlarge existing marks and spatial detail |
| Semantic zoom | Mapping or aggregation | Change representation or granularity at meaningful thresholds |
| Pan | View extent | Move through a continuous space while retaining scale |
| Reorder or rearrange | Spatial arrangement | Expose patterns in matrices, axes, categories, or panels |
| Remap | Visual encoding | Compare alternative variables or encodings |
| Aggregate or drill | Data granularity | Move between summaries and members |
| Filter | Included data | Focus on records matching visible conditions |
| Coordinate views | Selection, filter, or navigation across views | Relate representations, subsets, attributes, or granularities |

Make the mechanism predictable: the same gesture should not silently perform different analytical operations in different places.

## 4. Keep interaction state legible

- Show active filters, selections, aggregation level, sort order, time window, and altered encodings.
- Distinguish temporary hover from persistent selection.
- Provide a clear reset and, for compound filters, expose AND/OR semantics.
- Report selected and remaining counts so absence is not confused with filtering.
- Design empty, loading, error, and no-match states.
- Give immediate perceptible feedback, then show progress when computation continues.
- Avoid controls whose visual state and data state can diverge.

## 5. Preserve orientation during navigation

- Keep axes, scale, landmarks, breadcrumbs, or an overview context visible when zooming and panning.
- Treat semantic zoom as a change of representation, not merely magnification; disclose changes in aggregation or meaning.
- Use focus-plus-context only when the distortion is understandable and the context remains legible.
- Preserve the mental map across filtering and updates when stable position matters.
- Constrain navigation when empty space or invalid scale ranges provide no analytical value.

## 6. Design multiple coordinated views parsimoniously

Multiple views may show:

- the same data with different representations;
- different subsets;
- different attributes;
- different granularities;
- different transformations.

Add a view only when it contributes diversity, complementarity, or useful decomposition. Then check:

- **Parsimony:** every panel answers a distinct subtask.
- **Self-evidence:** users can tell what each view contains and how views relate.
- **Consistency:** shared variables, colors, units, scales, and interaction meanings remain aligned.
- **Attention management:** selection and updates do not make users hunt for the changed panel.
- **Resource fit:** rendering, computation, and display costs remain acceptable.

Use stable keys for linking. Define whether a selection highlights, filters, navigates, or aggregates other views. Prevent circular update loops and make asymmetric links explicit.

## 7. Build dynamic queries as reversible exploration

- Apply incremental updates quickly enough to preserve the action-result relationship.
- Keep the query state visible and directly editable.
- Support undo, reset, and progressive refinement.
- Debounce expensive recomputation without hiding that a new result is pending.
- Define inclusive/exclusive bounds, categorical multi-select logic, missing-value behavior, and timezone semantics where relevant.
- Preserve a reproducible query representation when users need to share or audit results.

## 8. Support history and extraction

- Record meaningful state changes, not every pointer movement.
- Provide undo and redo for reversible analytical actions.
- Let users bookmark or compare important states when exploration branches.
- Include filters, transforms, aggregation, encoding choices, and data version in exported state.
- When extracting records, distinguish the visible sample, selected set, filtered population, and aggregate.

## 9. Make interaction accessible and robust

- Provide keyboard access, visible focus, and non-drag alternatives for essential controls.
- Do not put required values or commands behind hover alone; provide focus, selection, or a persistent details path.
- Use sufficiently large targets and support touch where required.
- Respect reduced-motion preferences and avoid motion that changes data meaning without explanation.
- Announce material state changes to assistive technology.
- Preserve usable behavior under slow responses, partial data, resizing, and repeated actions.

## 10. Validation checklist

- Every interaction maps to a named analytical task and a declared data, mapping, or view change.
- Active state and feedback are visible, and reversible actions have reset or undo.
- Selection, filtering, navigation, and aggregation are not conflated.
- Semantic zoom and drill-down disclose changes in representation or grain.
- Linked views use stable keys and consistent encodings.
- History and exports preserve the parameters needed to reproduce the result.
- Essential operations work without hover, color, fine motor precision, or motion.
- Latency, empty results, errors, and concurrent updates have defined behavior.

## Source basis and corrections

This branch combines Robert Krueger's interaction lecture with Ben Shneiderman's task-by-data-type taxonomy. It operationalizes selection, navigation, rearrangement, remapping, aggregation, filtering, focus-plus-context, coordinated views, dynamic queries, history, and extraction. It treats the information-seeking mantra as a starting point rather than a universal sequence and adds explicit state, accessibility, performance, and reproducibility contracts for implementation.
