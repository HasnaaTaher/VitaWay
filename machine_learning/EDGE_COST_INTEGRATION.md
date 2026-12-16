# ML Edge Cost Integration

Call `add_predicted_edge_weights` after loading the road graph and before running A*.

```python
from road_network.road_network import load_road_network
from machine_learning.edge_cost_integration import add_predicted_edge_weights

# Load the graph with distance_km and traffic_level per edge.
graph, nodes = load_road_network()

# Add the model's predicted travel time (minutes) to each edge.
weighted_graph = add_predicted_edge_weights(graph)

# Pass weighted_graph to A*. A* should read edge["weight"].
# edge["predicted_time"] is also available for display/reporting.
```

To make a reproducible run, pass a datetime explicitly:

```python
from datetime import datetime
weighted_graph = add_predicted_edge_weights(
    graph,
    departure_time=datetime(2026, 12, 14, 15, 30),
)
```

`departure_time` supplies the model features `departure_hour`, `day_of_week`
(Monday=0), and `is_weekend` (Saturday/Sunday=1). The function returns a deep
copy, so the original loaded graph is unchanged. Both directions of a road are
predicted separately because each directed adjacency entry is an edge.
