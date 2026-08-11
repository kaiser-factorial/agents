# Geospatial visualization

Use this branch when spatial position, distance, direction, topology, context, distribution, or movement affects the analytical question.

## 1. Decide whether space is the subject

Use a map when the task requires one or more of:

- locating entities or events;
- understanding surrounding spatial context;
- comparing spatial distributions or regional patterns;
- detecting clusters, gaps, spatial outliers, or boundaries;
- reasoning about distance, accessibility, containment, intersection, or adjacency;
- tracing movement, routes, direction, or flow.

Prefer a non-map view when the task is only ranking, exact comparison, or lookup and geography does not change the answer. For example, use a sorted bar chart rather than a map to show the ten highest-valued postal codes unless their spatial arrangement matters.

Distinguish:

- **Spatial data:** geometry or fields are the phenomenon, such as terrain, parcels, roads, or wind.
- **Spatially referenced data:** ordinary records carry location attributes, such as people, stores, reports, or sensors.

Do not let the presence of latitude, longitude, or region names decide the visual form by itself.

## 2. Define the spatial semantics

Record these fields before selecting a representation:

```yaml
geometry: point | line | polygon | raster | trajectory | scalar-field | vector-field
support: individual | sample-location | region | grid-cell | network | continuous-domain
measure: occurrence | count | rate | proportion | magnitude | category | direction | flow
task: locate | compare | distribution | cluster | outlier | distance | containment | movement
crs: <coordinate reference system or unknown>
nearness: geodesic | planar | network | travel-time | least-cost | connectivity | space-time
```

Treat Tobler's First Law - nearby things are often more related than distant things - as an empirical starting point, not a causal law.

- Define both **near** and **related** for the problem.
- Treat spatial autocorrelation and heterogeneity as information about pattern.
- Do not infer causality from spatial association.
- Do not assume Euclidean distance. Nearness may mean road distance, travel time, terrain-weighted cost, connectivity, or temporal coincidence.
- Separate local from global pattern. Local interactions can produce aggregate structure, while a global summary can hide local differences.

If reporting Moran's I or another spatial statistic, disclose the spatial weights or neighborhood definition and the inferential procedure. Do not interpret the statistic without them.

## 3. Select the map representation

| Data and task | Default representation | Required cautions |
|---|---|---|
| Individual located events | Dot map | Preserve individual records; cluster, sample, or aggregate when overplotting destroys count or location evidence. |
| Magnitude attached to locations | Proportional-symbol map | Encode magnitude by symbol area, not radius; disclose overlap and size scale. |
| Category attached to locations | Categorical symbols | Use distinguishable shapes or hues and direct labels when possible. |
| Region-level rate or normalized value | Choropleth | Use meaningful regions, a suitable projection, visible missingness, and a disclosed scale or classification. |
| Raw counts by unequal regions | Usually proportional symbols or normalized choropleth | Do not let population or region size masquerade as intensity. Show counts directly only when the count itself is the question. |
| Concentration of event locations | Hexbin, grid aggregation, or KDE | State cell size or bandwidth; do not present an estimated surface as observed exact values. |
| Sampled scalar attribute | Interpolated field, raster, contours, or symbols | Interpolation requires a plausible continuous phenomenon and a stated method. Show sampling coverage and uncertainty. |
| Sparse paths or trips | Trajectory or route map | Preserve direction and time ordering when relevant. |
| Dense movement | Regional or network aggregation, flow map, edge density, or small multiples | Raw trajectories clutter quickly. State the aggregation unit and preserve direction. |
| Direction and magnitude at locations | Vector-field glyphs or stream/particle traces | Provide a scale and a static direction cue; animation alone is insufficient. |
| True vertical or volumetric structure | 3D spatial view | Use only when height, depth, occlusion, or surfaces are part of the data question. |

Use a quiet basemap. Remove labels, roads, boundaries, and terrain that do not provide task-relevant context.

## 4. Choose projection and distance deliberately

Every flat map distorts some combination of area, angle, shape, direction, or distance. Choose the property from the task:

- **Equal-area:** Prefer for area-based comparison and most statistical choropleths, especially across large extents.
- **Conformal:** Preserve local angles and small shapes; use for tasks where local direction or shape matters. Do not equate conformality with straight rhumb lines in general; straight rhumb lines are a Mercator-specific property.
- **Equidistant:** Preserve specified distances from one or more designated points, not all pairwise distances globally.
- **Azimuthal:** Consider when direction or distance from a chosen center is central.
- **Compromise:** Use for general-reference views when no metric property dominates.
- **Web Mercator:** Accept for familiar interactive basemaps and local navigation; do not use its apparent areas for global area comparison.

Validate the coordinate reference system of every layer before overlaying or measuring.

- Do not compute large-distance measurements with planar Pythagorean distance on raw longitude and latitude.
- Use geodesic distance on the reference ellipsoid when physical surface distance matters.
- Use a projected local coordinate system for suitable small-area planar analysis.
- Use network or least-cost distance when routes, congestion, terrain, access, or barriers define nearness.
- State any approximation and its valid extent.

## 5. Handle choropleths and classification

Use choropleths only when the value is meaningfully attached to regions.

Before mapping:

1. Confirm the denominator and observational grain.
2. Normalize counts when exposure or population differs and the analytical question concerns relative prevalence.
3. Mark missing or suppressed values separately from zero.
4. Inspect the distribution before choosing a scale or class method.
5. Preserve a stable classification across maps intended for comparison.

Choose classification deliberately:

- **Continuous scale:** Preserve ordering and avoid arbitrary boundary effects when exact class membership is unnecessary.
- **Equal interval:** Use when equal numeric steps are meaningful; expect uneven numbers of regions per class for skewed data.
- **Quantile:** Balance the number of regions per class; disclose that similar values may be separated and different values grouped.
- **Natural breaks:** Emphasize clusters in one distribution; avoid for comparisons across datasets unless breaks are fixed.
- **Semantic thresholds:** Prefer when domain-defined boundaries exist and are defensible.

Use sequential color for ordered magnitude, diverging color for meaningful deviation around a stated center, and categorical color for unordered classes. Do not encode ordered values with an unordered rainbow palette.

Add a companion ranked or distribution view when precise comparison matters, regions are too small to read, or the spatial pattern and numeric ranking are both important.

## 6. Distinguish density from interpolation

These operations answer different questions:

### Estimate event density

Use binning, kernel density estimation, or splatting when points are samples from an underlying population of **items or events**, such as crime reports, destinations, or drop-offs.

- The result estimates event concentration.
- Bandwidth or cell size controls the visible pattern and must be disclosed.
- Edge effects and uneven observation effort can create misleading gradients.

### Interpolate attribute values

Use interpolation when samples measure an **attribute assumed to vary across space**, such as temperature.

- Use bilinear interpolation for suitable gridded samples.
- Use inverse-distance weighting, kriging, or another justified model for irregular samples.
- Do not interpolate categories or a phenomenon that lacks a plausible continuous surface.
- Show sample locations, coverage gaps, extrapolated regions, and uncertainty when they affect interpretation.

Use binning or isolines when boundaries or thresholds are easier to discriminate than continuous color, but disclose the thresholds and boundary sensitivity.

## 7. Represent movement and flow

Treat a trajectory as ordered space-time observations, not merely a polyline.

- Preserve temporal order, direction, sampling frequency, and gaps when they affect the task.
- Avoid drawing every trajectory at full opacity when overlap destroys structure.
- Aggregate by region, direction, network segment, origin-destination pair, or similarity only when the aggregation matches the question.
- Use edge density or splatting for dense route concentration, while retaining an on-demand path-level view when individual evidence matters.
- Use animation to indicate direction or temporal evolution only with a persistent static summary; change blindness makes animation alone unreliable.
- Use vector fields when the phenomenon is direction and magnitude throughout space rather than a collection of individual objects.

For spatiotemporal tasks, preserve both spatial and temporal resolutions and state how tracking or storage frequency limits the pattern.

## 8. Layers, topology, and interaction

Use raster models for regularly gridded or continuously varying surfaces. Use vector points, lines, and polygons for discrete geometry and boundaries.

When combining layers:

- confirm compatible coordinate systems and spatial grain;
- state whether the relationship is containment, intersection, adjacency, proximity, or similarity;
- avoid implying precision beyond the coarsest layer;
- expose layer toggles only when comparing or isolating layers is a real task;
- adapt detail to zoom while keeping classification and meaning stable;
- provide keyboard-accessible, persistent alternatives to hover-only details.

## 9. Reject common failure modes

Do not approve the design until these checks pass:

- The question requires spatial reasoning; otherwise recommend a non-map view.
- Projection and distance metric match the analytical task.
- All overlaid layers use compatible coordinate systems.
- Counts, rates, proportions, and denominators are not conflated.
- Choropleth bins, color scale, missingness, and classification are disclosed.
- Small samples and unstable rates are visible or qualified.
- Small regions and skewed spatial distributions remain interpretable.
- Density estimation is not described as measured attribute interpolation, or vice versa.
- Aggregation, smoothing, and interpolation parameters are explicit.
- Spatial association is not presented as causal evidence.
- 3D, motion, color, and hover are not the sole carriers of essential information.
- Legends include units; symbols and flows include interpretable scales and direction.
- A table, bar chart, small multiple, or linked companion view is considered when exact comparison matters.

## Source basis

This branch distills and operationalizes:

- Robert Krueger, *Information Visualization, Week 6: Geographic Visualization* (Spring 2026 lecture).
- Harvey J. Miller, “Tobler's First Law and Spatial Analysis,” *Annals of the Association of American Geographers* 94(2), 2004, pp. 284-289.

The branch corrects one lecture shorthand: conformal projections preserve local angles; straight rhumb lines are a specific property of Mercator rather than the definition of conformality.
