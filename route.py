import argparse
from bisect import bisect_right
import heapq
import json
import math
from pathlib import Path


def minutes_at(profile, hour):
    index = bisect_right(profile, (hour, math.inf))
    if index == 0:
        return profile[0][1]
    if index == len(profile):
        return profile[-1][1]
    left_time, left_value = profile[index - 1]
    right_time, right_value = profile[index]
    fraction = (hour - left_time) / (right_time - left_time)
    return left_value + fraction * (right_value - left_value)


def read_network(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    stops = data["stops"]
    if not isinstance(stops, list) or not stops or any(
        not isinstance(stop, str) or not stop.strip() for stop in stops
    ):
        raise ValueError("stops must be a nonempty list of stop names")
    graph = {stop: [] for stop in stops}
    if len(graph) != len(stops):
        raise ValueError("stop names must be unique")
    segment_ids = set()
    for edge in data["segments"]:
        source, target = edge["from"], edge["to"]
        segment_id = edge["id"]
        if not isinstance(segment_id, str) or not segment_id or segment_id in segment_ids:
            raise ValueError("segment IDs must be nonempty and unique")
        if source not in graph or target not in graph:
            raise ValueError(f"{segment_id}: stop does not exist")
        step_free = edge["step_free"]
        if not isinstance(step_free, bool):
            raise ValueError(f"{segment_id}: step_free must be true or false")
        points = edge["profile"]
        if not isinstance(points, list) or not points:
            raise ValueError(f"{segment_id}: profile must contain time and duration pairs")
        profile = []
        for hour, duration in points:
            if type(hour) not in (int, float) or not 0 <= hour <= 24:
                raise ValueError(f"{segment_id}: profile hours must be between 0 and 24")
            if type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0:
                raise ValueError(f"{segment_id}: durations must be finite and positive")
            if profile and hour <= profile[-1][0]:
                raise ValueError(f"{segment_id}: profile hours must be strictly increasing")
            profile.append((hour, duration))
        segment_ids.add(segment_id)
        graph[source].append((target, segment_id, step_free, profile))
    return graph, segment_ids


def shortest_route(graph, origin, destination, hour, step_free, closed):
    best = {origin: 0.0}
    previous = {}
    queue = [(0.0, origin)]
    while queue:
        total, stop = heapq.heappop(queue)
        if total != best[stop]:
            continue
        if stop == destination:
            legs = []
            while stop != origin:
                parent, segment, duration = previous[stop]
                legs.append({"from": parent, "to": stop, "segment": segment, "minutes": round(duration, 2)})
                stop = parent
            return {"minutes": round(total, 2), "legs": list(reversed(legs))}
        for target, segment, accessible, profile in graph[stop]:
            if segment in closed or (step_free and not accessible):
                continue
            duration = minutes_at(profile, hour)
            candidate = total + duration
            if candidate < best.get(target, math.inf):
                best[target] = candidate
                previous[target] = (stop, segment, duration)
                heapq.heappush(queue, (candidate, target))
    return None


def main():
    parser = argparse.ArgumentParser(description="Plan a route through a synthetic transit network.")
    parser.add_argument("network", type=Path)
    parser.add_argument("origin")
    parser.add_argument("destination")
    parser.add_argument("--hour", type=float, default=12)
    parser.add_argument("--step-free", action="store_true")
    parser.add_argument("--close", action="append", default=[], metavar="SEGMENT")
    args = parser.parse_args()
    try:
        graph, segment_ids = read_network(args.network)
        if args.origin not in graph or args.destination not in graph:
            raise ValueError("origin and destination must be in the network")
        if not 0 <= args.hour <= 24:
            raise ValueError("--hour must be between 0 and 24")
        unknown = set(args.close) - segment_ids
        if unknown:
            raise ValueError(f"unknown closed segments: {', '.join(sorted(unknown))}")
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    result = shortest_route(graph, args.origin, args.destination, args.hour, args.step_free, set(args.close))
    if result is None:
        print(json.dumps({"status": "unreachable"}))
        return 1
    print(json.dumps({"status": "ok", **result}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
