# Trees and Networks

Use this branch when relationships among entities are analytically important. Decide what structure the data actually forms before choosing a layout.

## 1. Classify the relationship structure

Record:

```yaml
relation_structure: tree | DAG | network | compound
directed: true | false
weighted: true | false
node_identity: <stable key>
edge_semantics: <what a relationship means>
task: <topology, path, hierarchy, flow, attribute, or overview task>
```

- A rooted tree is connected and acyclic, with exactly one parent for every node except the root.
- Multiple parents imply a directed acyclic graph or network, not a tree.
- Cycles imply a network, even when the data is described informally as a hierarchy.
- A compound graph combines containment with cross-boundary links. Preserve both relation types explicitly.
- Do not infer edge direction, weight, or absence from visual proximity.

## 2. Name the graph task

Choose a view for the question, not for the data label:

- **Hierarchy:** parent, child, ancestor, descendant, depth, subtree, or part-to-whole.
- **Neighborhood:** adjacency, degree, common neighbors, or local context.
- **Path:** reachability, route, shortest path, or sequence of connections.
- **Structure:** components, bridges, clusters, repeated patterns, or outliers.
- **Flow:** direction, volume, origin-destination, or dependency.
- **Attributes:** compare values on nodes or edges.
- **Overview:** size, density, distribution, or major group structure.

If the primary question is an attribute comparison, a sorted table, bar chart, or small multiple may be more direct than a graph drawing.

## 3. Select a representation

| Representation | Prefer when | Main limitation |
| --- | --- | --- |
| Node-link | The graph is small or sparse and paths or neighborhoods matter | Crossings and occlusion grow quickly |
| Adjacency matrix | The graph is large or dense and clusters or connectivity patterns matter | Individual paths are difficult to trace; ordering controls what is visible |
| Arc diagram | Nodes have a meaningful linear order | Long and crossing arcs obscure detail |
| Geographic network | Location is part of the question | Geography can dominate topology; also load `geospatial.md` |
| Chord diagram | Aggregate flow among a modest number of groups matters | Precise source-target tracing and comparison are difficult |
| Layered node-link | Direction, dependency, or stage progression matters | Long edges and crossings can still dominate |
| Tree node-link | Ancestry and path-to-root matter | Deep or broad trees consume space |
| Icicle | Hierarchical structure and part-to-whole comparison both matter | Deep levels receive little space |
| Sunburst | Radial continuity or compact overview is valuable | Angle, arc length, labels, and nonadjacent comparisons are difficult |
| Treemap | Containment and an additive size measure matter | Ancestry, depth, and precise area comparison are weak |
| Dendrogram | The hierarchy is produced by hierarchical clustering | Merge structure depends on the distance metric and linkage |
| Hybrid | Dense subgraphs or containment and links both matter | Coordination and interaction costs increase |

Do not use a chord diagram, sunburst, or force layout merely because it looks network-like.

## 4. Choose layout and encoding deliberately

- Use a fixed circular, ranked, geographic, or domain order when that order has meaning.
- Use force-directed layouts for exploratory structure in modest graphs. Position and Euclidean distance are layout outcomes, not measured attributes.
- Fix the random seed or preserve prior coordinates when users must compare states. Unstable layouts destroy the mental map.
- Use layered layouts for directed flow or dependency; make direction readable with rank, arrows, or both.
- Encode important node attributes with position, size, shape, or color only when the channel matches the variable type.
- Encode edge weight with width or value when comparison is needed, and include units. Avoid large width ranges that hide thin edges.
- Label selected or important nodes directly. Do not rely on hover as the only identification method.
- Explain what absent edges mean: no relation, unobserved relation, or filtered relation.

Layout runtime and quality depend on the algorithm and implementation. Do not repeat a universal complexity claim for force-directed layouts.

## 5. Control density without hiding semantics

- Filter with visible criteria and show how many nodes and edges remain.
- Aggregate only with a documented grouping rule; preserve access to members and original edge counts or weights.
- Edge bundling can reveal corridors and reduce clutter, but it makes individual source-target tracing less reliable.
- Community aggregation can create an overview, but the result is an algorithmic model, not a discovered ground truth.
- If sampling edges or nodes, disclose the sampling rule and prevent users from interpreting missing items as absent relations.
- Consider a matrix or a hybrid view before adding transparency to an unreadable node-link diagram.

## 6. Handle trees and clustered hierarchies honestly

- Validate the root, parent uniqueness, disconnected nodes, cycles, and maximum depth.
- Preserve meaningful sibling order. If no order exists, state how it was generated.
- Use treemap area only for a nonnegative additive measure. Parent totals must equal, or explicitly differ from, the sum of their children.
- In a dendrogram, merge height represents dissimilarity only when the clustering method defines it that way.
- Disclose distance metric, feature scaling, linkage method, and cut threshold for hierarchical clustering.
- Leaf order within a valid dendrogram can be arbitrary; do not interpret nearby leaves as a unique ordering.

## 7. Treat derived groups as hypotheses

For community detection or graph clustering, report the algorithm, weights, resolution or stopping rule, random seed when relevant, and stability across plausible settings. Louvain-style communities can change with resolution and initialization. Do not name or narrate a community until its attributes have been inspected.

## 8. Add interaction only for a named task

Also read `interaction.md` when interaction is required.

- Select a node to reveal its attributes and immediate neighborhood.
- Highlight a complete path without fading context below legibility.
- Coordinate matrix rows and columns with node-link selections.
- Let users expand or collapse subtrees while showing hidden descendant counts.
- Preserve layout stability across filtering, expansion, and time changes.
- Provide search for known-node lookup in large graphs.

## 9. Validation checklist

- The data satisfies the declared tree, DAG, network, or compound structure.
- Node and edge identities, direction, weights, units, and missingness are defined.
- The representation supports the named topology or attribute task.
- Layout position is not presented as a measured variable unless it is one.
- Filtering, sampling, aggregation, bundling, and community detection are disclosed.
- Dense and disconnected cases remain interpretable.
- Color, hover, and animation are not the sole carriers of meaning.

## Source basis and corrections

This branch operationalizes Robert Krueger's lecture on networks and trees. It preserves the lecture's task distinctions, node-link versus matrix tradeoffs, layout families, hierarchy views, clustering, and clutter-reduction strategies. It adds implementation guards where lecture shorthand could mislead: tree validity is tested explicitly, force-layout complexity is not treated as universal, and communities or clusters are reported as model-dependent results rather than truth.
