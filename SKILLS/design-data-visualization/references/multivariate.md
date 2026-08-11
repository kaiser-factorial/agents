# Multivariate Visualization

Use this branch when each observation has several analytically relevant attributes. Start from the observational unit and comparison task; the number of columns alone does not determine the visual form.

## 1. Define the feature space

Record:

```yaml
entity: <one observation represents>
variables:
  - field: <name>
    type: quantitative | ordinal | categorical | temporal
    unit: <unit or none>
    role: identifier | feature | outcome | group | weight
task: <relationship, profile, cluster, outlier, separation, or contribution>
preprocessing: [<imputation, transform, centering, scaling>]
similarity: <metric, if used>
```

- Separate identifiers, explanatory features, outcomes, labels, and weights.
- Preserve units and distinguish missing values from zeros.
- Check whether multiple rows belong to the same entity or time series before treating rows as independent observations.
- Do not include a known outcome or label in unsupervised distance calculations unless that is intentional and disclosed.

## 2. Name the analytical task

- **Pairwise relationship:** association, nonlinearity, heteroscedasticity, or conditional pattern between variables.
- **Profile comparison:** how several attributes differ across items or groups.
- **Cluster exploration:** candidate groups under a stated similarity definition.
- **Outlier detection:** unusual values, combinations, or profiles.
- **Class separation:** whether known groups occupy different parts of feature space.
- **Dimension contribution:** which variables drive variation or a derived projection.

Correlation, proximity, clustering, and projection do not establish causality.

## 3. Select a representation

| Representation | Prefer when | Main limitation |
| --- | --- | --- |
| Scatterplot | Two quantitative variables drive the question | Overplotting can hide frequency |
| Scatterplot with extra channels | One or two additional variables are essential | Channel capacity is limited and mixed encodings become hard to compare |
| Scatterplot matrix | Pairwise relationships among a manageable number of quantitative variables matter | Repetition and screen cost grow quadratically |
| Parallel coordinates | Whole profiles across many quantitative or ordinal variables matter | Axis order, crossings, and overplotting strongly affect interpretation |
| Parallel sets | Flows or combinations among categorical variables matter | Width tracing becomes difficult with many categories |
| Heatmap or Table Lens | Many rows-by-features require compact comparison | Scaling and ordering control visible structure |
| Small multiples | A few comparable measures or groups need stable repeated encodings | Uses space and requires consistent scales |
| Glyph or star plot | A small number of attributes must form compact item profiles | Area, angle, and learned mappings reduce precision |
| PCA or MDS view | A lower-dimensional overview with inspectable assumptions is needed | Information is lost and axes may be abstract |
| t-SNE or UMAP view | Local-neighborhood exploration is the explicit task | Global distance, density, and cluster size are unreliable |

Prefer a table or conventional small multiples when exact values or a modest number of attributes matter more than overall shape.

## 4. Limit visual-channel overload

- Position on aligned axes is usually more precise than length, angle, area, color, or shape.
- Add size, color, or shape to a scatterplot only when each channel answers a named subtask.
- Avoid 3D scatterplots for ordinary multivariate analysis: occlusion, perspective, axis alignment, and navigation costs usually exceed the benefit. Three-dimensional rendering does not create more display area.
- Use redundant cues when a categorical distinction is important, and do not rely on color alone.
- Glyphs and faces require users to learn mappings and do not make many variables preattentive. Use them for overview, not precise comparison.

## 5. Configure pairwise and profile views

For scatterplot matrices:

- keep variable order consistent and deliberate;
- use the diagonal for variable names or univariate distributions;
- manage overplotting with small marks, transparency, binning, or density summaries;
- use linked brushing to connect the same observations across cells.

For parallel coordinates:

- state normalization and axis direction;
- order adjacent axes by task or a disclosed similarity rule;
- allow reordering because nonadjacent relationships are hard to see;
- use filtering, brushing, aggregation, or cluster summaries when polylines overwhelm the display;
- distinguish selected lines without erasing the distributional context;
- use parallel sets or another categorical view rather than pretending nominal categories have numeric distance.

## 6. Make preprocessing visible

- Scaling changes distances, clusters, PCA, and many layouts. Report whether variables were raw, centered, standardized, normalized, or transformed.
- Imputation can create artificial similarity. Report method and missingness rate, and consider a missingness view.
- Skewed variables may need a justified transform; preserve the ability to interpret original units.
- Highly correlated features can dominate distance-based methods through repeated information.
- Choose and name the distance or similarity metric. Euclidean distance is not a neutral default for every mixture of types and units.

## 7. Treat clustering as model-dependent

- State the clustering algorithm, features, scaling, metric, hyperparameters, seed, and selection rule for the number of clusters.
- For k-means, remember that the objective favors roughly spherical groups under Euclidean distance and is sensitive to scaling and initialization.
- For hierarchical clustering, state the distance metric, linkage, and dendrogram cut. Also read `trees-networks.md` for dendrogram rules.
- Test stability across plausible preprocessing and parameter choices.
- Label clusters only after inspecting their distributions and source records. A cluster is an analytical hypothesis, not a natural kind.

## 8. Use dimensionality reduction cautiously

Every projection discards information. Match the method to what must be preserved.

- **PCA:** linear directions of maximum variance. Centering and scaling change the result. Report explained variance and inspect loadings; components are not automatically semantic or causal.
- **MDS and related methods:** optimize preservation of stated distances; interpret the stress or fit measure and the chosen metric.
- **Nonlinear projections:** t-SNE and UMAP are useful for local-neighborhood exploration but are sensitive to hyperparameters, initialization, preprocessing, and sampling. Do not compare apparent cluster area, density, or long-range separation as if they were faithful measurements.
- Fix seeds when reproducibility matters, but do not confuse a stable rerun with robustness.
- Pair every projection with linked raw attributes, profiles, or source records so users can verify what the two-dimensional pattern represents.
- Compare conclusions across plausible settings before narrating clusters or outliers.

## 9. Add interaction for verification

Also read `interaction.md` when interaction is required. Useful operations include linked brushing, attribute selection, axis reordering, filter controls, projection-parameter comparison, and details on demand. Keep selections keyed to stable observation identifiers and make preprocessing state visible.

## 10. Validation checklist

- The entity, feature roles, types, units, and missingness are explicit.
- Preprocessing and similarity definitions are reproducible.
- The representation supports the named pairwise, profile, cluster, outlier, or contribution task.
- Overplotting and channel overload have been tested.
- Known labels are not leaked into an unsupervised view unintentionally.
- Clusters and projections are described as method-dependent evidence.
- A linked raw-value view can verify derived patterns.
- Meaning does not depend on color, hover, or motion alone.

## Source basis and corrections

This branch operationalizes Robert Krueger's lecture on multivariate data, including scatterplot matrices, Table Lens, parallel coordinates and sets, glyphs, clustering, PCA, and nonlinear dimensionality reduction. It adds explicit controls for feature roles, scaling, missingness, stochasticity, projection artifacts, and model-dependent clusters so the harness does not turn exploratory patterns into unsupported facts.
