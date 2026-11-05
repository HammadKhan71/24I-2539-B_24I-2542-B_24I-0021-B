# LIFELINE — Approach note (Iteration 1)

Group seed **s = 20**. All randomness derives from `s` and the case number `k`
through an independent, reproducible RNG stream per case and per module
(`generator/rng.py`). Every planted object is correct by construction and is
re-checked independently by our validator.

---

## 1. From story to numbers

For each case study we chose sizes, distributions and graph shapes so that the
signature rules hold by construction, and we tie each main choice to a sentence
of the story.

**1. Delta Flood.** *"A flat delta of small villages joined by raised roads …
roads go under water in waves. Food and water matter most."* A flat delta is a
sparse but well-connected mesh, so we target an **average degree of 2.3–3.1**
(inside 2.2–3.2). "Roads go under water in waves" → **≥ 3 closure waves**.
Flooding makes travel costly, so **≥ 40% of locations carry penalty ≥ 2**.
"Food and water matter most" → crate categories are drawn so **cat 0+1 ≥ 58%**.

**2. Mountain Earthquake.** *"A valley town with a few roads and almost no
alternatives … the injured need medicine and tools. Bursts of urgent calls
follow each aftershock."* Few roads/alternatives → a near-tree network,
**average degree 2.05–2.55** (inside 2.0–2.6). "Medicine and tools" → crates
biased to **cat 2+3 ≥ 50%**. "Bursts of urgent calls" → alarm priorities drawn
high so the **mean priority ≥ 6.0**.

**3. Coastal Cyclone.** *"A port city and fishing villages. Storm surge closes
roads in waves. Rescue windows are short and overlap. The radio is full of
noise."* "Shelters" everywhere → **≥ 25% of locations are type S**. "Closes
roads in waves" → **≥ 3 waves**. "Short and overlapping rescue windows" → we
cluster windows around shared centres so **each window overlaps ≥ 2 others on
average**. "Radio full of noise" → a high-entropy log using **≥ 30 of the 38
symbols**.

**4. Urban Flash Flood.** *"A dense city with many alternative routes. Calls
arrive faster than anyone can answer them. Rare equipment is available."* Dense
grid → **average degree ≥ 3.6**. "Calls arrive faster than answered" → on tiers
M/L we set the alarm rate so **alarms per tick ≥ 1.5**. "Rare equipment" →
**cat 4 (Rare) ≥ 14%**.

**5. Landslide Corridor.** *"A single mountain highway along a gorge. A collapse
cuts off whole communities."* A single highway → a **corridor (path) backbone**
with the HQ at one end, giving **average degree ≤ 2.35** and **no location with
more than 4 roads**; extra roads are added only as short, local chords so the
**farthest location stays ≥ ⌊V/4⌋ roads from the HQ**. "A collapse cuts off
communities" → the far end of the corridor is a degree-1 relief target and one
wave closes its single road, so **the union of all waves leaves a target
unreachable**.

**6. Outbreak Camp.** *"A relief camp with an outbreak. Medicine and water count
and supplies spoil. Radio beacons repeat the same messages."* "Medicine and
water" → **cat 2+1 ≥ 58%**. "Supplies spoil" → **≥ half of crates expire by
hour 300**. "Beacons repeat the same messages" → one dominant symbol makes
**the most common symbol ≥ 25% of the log**.

Common ranges (crate counts, V, E, log length, windows, alarms, sites, …)
follow the Section-3 tier table exactly; `generator/config.py` is the single
source of truth.

---

## 2. Planted objects and claims — correct by construction

- **Tour (`tour`, `tour_length`).** We write a permutation of all sites starting
  at site 0 and set `tour_length` to its *measured* closed Manhattan length. On
  tiers L and X we build the tour from a nearest-neighbour pass improved by
  2-opt, so it is provably **no longer than the nearest-neighbour tour**.
- **Vertex cover (`sensor_cover`, `sensor_k`).** We first choose a cover set of
  `k` nodes (2 ≤ k ≤ n/2), then generate **every edge with at least one endpoint
  in the cover**; the cover therefore touches every edge by construction.
- **Safety assignment (`safety_planted`).** We fix a random 0/1 assignment first,
  then generate each 3-literal clause with **at least one literal already
  satisfied** by that assignment, so it satisfies every rule.
- **Ration selection (`rations`, `rations_target`).** We mark a random non-empty
  subset as `planted = 1` and set `rations_target` to **their exact sum**.
- **Radio (`radio_patterns.count`, `edit_bound`).** Pattern counts are the exact
  overlapping-occurrence counts; `edit_bound` is the exact Levenshtein distance
  of the two reports (so it is the true minimum, and ≤ `len(a)+len(b)`).
- **Tier-S claims (`claims`).** For the small cases we compute the true optima by
  exact methods — 0/1 knapsack DP, weighted interval scheduling, rod-cutting DP,
  Held–Karp TSP, branch-and-bound minimum vertex cover — and store them. The
  validator recomputes each independently and compares.

The cross-case **variety rules** are enforced by re-rolling a single case's
independent RNG *salt* until it lands in the required quota or band (greedy-
suboptimal S cases, fewest-roads-costlier S cases, and the M/L safety-ratio
spread), which never disturbs any other case.

---

## 3. The traps (cases 46–49, tier X)

- **46 — Dock-order trap (study 5 story).** 1 500–3 000 crates whose list, in
  `crate_id` order, is already **monotone in value, weight and expiry** (3 of 5
  fields). Hostile because a sort looks unnecessary yet the other two fields
  (serial, value/kg) are not ordered. *Covered by V8(46)*, which re-checks
  monotonicity of all five fields.
- **47 — Best-looking-crate trap (study 6 story).** 12–60 crates where taking
  crates by decreasing value/kg and skipping misfits reaches **≤ 60% of the
  optimal knapsack value**. A high-ratio decoy of weight W/2+1 is taken first
  and then blocks the pair of weight-W/2 crates that the optimum uses. Capacity
  stays within 10–70% of total weight and all weights ≤ 20. *Covered by
  V8(47)*, which recomputes both the greedy and the exact optimum.
- **48 — Shortest-looks-cheapest trap (study 1 story).** 1 500–3 000 locations
  with a hop-diameter ≥ 500. A target is reachable by a 1-hop but expensive road
  and by a cheap multi-hop detour, so **every fewest-roads route costs ≥ 1.5× a
  cheapest route**. *Covered by V8(48)*, which recomputes hop distances
  (BFS), cheapest costs (Dijkstra) and the cheapest min-hop cost (hop-bounded
  DP).
- **49 — Near-miss trap (study 2 story).** 50 000–100 000 symbols that are ≥ 90%
  a repetition of a one-symbol block. Patterns share an all-`dom` prefix so
  **their (length−1) prefix matches at ≥ half of all start positions**, while
  one pattern ends in an absent symbol so its full form never occurs. *Covered
  by V8(49)*, which recomputes the dominant-block coverage and the prefix match
  counts.

---

## 4. What will be hard (the two hardest relief decisions per study)

- **1. Delta Flood.** (a) *Route planning* — many penalised nodes make the
  cheapest route diverge from the fewest-roads route, so a BFS answer is wrong.
  (b) *Inventory* — a food/water-heavy mix with varied weights makes the
  value/kg greedy miss the optimal knapsack packing.
- **2. Mountain Earthquake.** (a) *Emergency queue* — bursty high-priority
  alarms at equal ticks force a careful per-tick ordering. (b) *Network
  planning* — a near-tree graph has few redundant roads, so the minimum-cable
  spanning structure is tight and sensitive to one wrong edge.
- **3. Coastal Cyclone.** (a) *Rescue scheduling* — dense overlapping windows
  make the compatible-set choice (count vs value) genuinely combinatorial.
  (b) *Radio logs* — a high-entropy log stresses phrase search and the
  prefix-free code length.
- **4. Urban Flash Flood.** (a) *Emergency queue* — ≥ 1.5 alarms/tick means the
  backlog never clears, so the release order dominates outcomes. (b) *Route
  planning* — many alternative routes make the cheapest-vs-shortest gap subtle.
- **5. Landslide Corridor.** (a) *Route planning / reachability* — closures can
  cut a target off entirely, so the engine must report "no route" correctly.
  (b) *Network planning* — the corridor shape leaves almost no slack for
  re-linking reachable locations cheaply.
- **6. Outbreak Camp.** (a) *Inventory under spoilage* — expiry interacts with
  value/weight, so a naïve ratio greedy loads soon-to-spoil crates. (b) *Radio
  logs* — a highly repetitive log makes compression gains large but phrase
  search prone to near-miss false starts.
