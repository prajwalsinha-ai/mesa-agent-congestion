# mesa-agent-congestion

What happens when many AI agents share one rate-limited API and all of
them retry at once? I build agent tools, so this is a problem I actually
hit: one provider slows down, every agent retries, and the retries
themselves become the load.

This is a small Mesa 4.0 alpha model. 60 agents get new tasks over time.
The API can serve a fixed number of calls per step. When a call is
rejected, the agent retries using one of three policies:

- `immediate`: try again next step
- `fixed`: wait 3 steps
- `exponential`: exponential backoff with jitter

Tasks that wait longer than 25 steps are dropped, like a user giving up.

## Run it

Needs Mesa 4.0 alpha (tested with 4.0.0a3.dev).

```bash
python model.py     # one run per policy, seed 42
python sweep.py     # 10 seeds x 3 capacities, writes results/sweep.csv
python -m pytest tests -q
```

## What I found

At capacity 20 calls/step, averaged over 10 seeds:

| policy | completed | dropped | wasted calls | mean wait |
|---|---|---|---|---|
| immediate | 3991 | 23 | 54% | 4.7 |
| fixed | 3948 | 55 | 29% | 5.4 |
| exponential | 3957 | 93 | 21% | 4.3 |

Immediate retry finishes slightly more tasks, but more than half of all
calls are wasted retries. Exponential backoff cuts wasted calls to about
a fifth and waits are shorter on average, but more tasks pass their
deadline and get dropped. There is no free win, it is a trade between
provider load and dropped work.

Capacity matters more than policy. At 25 calls/step there is almost no
congestion at all. At 15, every policy wastes a lot and drops hundreds
of tasks. See `results/sweep.csv` and `results/wasted_calls.svg`.

## Limits

One shared API, one task at a time per agent, fixed capacity, no partial
failures or provider-side queue. It is a toy for comparing retry
policies, not a capacity planner.

Notes on what was hard while building this with Mesa 4 alpha are in
`FRICTION.md`.
