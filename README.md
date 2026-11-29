# Transit Route Planner

Find a route through a fictional transit network and see how step-free requirements, closures and changing travel times affect the result. The command returns a JSON itinerary with each segment and its estimated duration.

## Quick start

Requires Python 3.11 or later. Run these commands from the repository root.

```console
python route.py network.json Harbor Museum --hour 10
python route.py network.json Harbor Museum --hour 10 --step-free
python route.py network.json Harbor Museum --hour 10 --step-free --close market-museum
```

The sample returns 8, 11.5 and 14.5 minutes. Closing all usable paths returns `{"status": "unreachable"}` and exit code 1. An invalid network or command returns exit code 2.

## Data and design

`network.json` contains named stops and directed segments. Each segment has an ID, a step-free flag and a list of `[hour, minutes]` pairs in ascending order. Dijkstra's algorithm searches the graph with positive edge weights. Every edge uses the same selected hour, with linear interpolation between samples and endpoint values beyond the sampled interval. The result is a snapshot estimate. Live routing would require departure schedules and updated accessibility information.

## Inspiration

This independent project revisits graph traversal, priority queues and numerical modelling introduced during my undergraduate studies at the University of Toronto. I used a fictional transit scenario to explore how route constraints change algorithmic decisions. [University of Toronto Scarborough computer science course portal](https://cms-pcrs.utsc.utoronto.ca/)
