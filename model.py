"""AI agents sharing one rate-limited API: do retries help or make it worse?

Each agent has a queue of tasks. Every step the API can serve a fixed
number of calls. A failed call (rate limit) is retried according to the
policy being tested: immediate, fixed backoff, or exponential backoff
with jitter. Tasks that wait past their deadline are dropped.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass, field

import mesa
from mesa.experimental.scenarios import Scenario


class CongestionScenario(Scenario):
    n_agents: int = 60
    capacity: int = 20
    policy: str = 'immediate'
    task_rate: float = 0.35
    deadline_steps: int = 25


@dataclass
class Task:
    created: int
    deadline: int
    attempts: int = 0


class ApiAgent(mesa.Agent):
    def __init__(self, model, policy: str):
        super().__init__(model)
        self.policy = policy
        self.tasks: list[Task] = []
        self.next_try = 0
        self.completed = 0
        self.dropped = 0
        self.wasted_calls = 0
        self.waits: list[int] = []

    def add_task(self, now: int, deadline_steps: int) -> None:
        self.tasks.append(Task(created=now, deadline=now + deadline_steps))

    def step(self) -> None:
        now = self.model.time_step
        # drop expired tasks first
        alive = []
        for t in self.tasks:
            if now > t.deadline:
                self.dropped += 1
            else:
                alive.append(t)
        self.tasks = alive
        if not self.tasks or now < self.next_try:
            return
        task = self.tasks[0]
        task.attempts += 1
        if self.model.serve_one():
            self.tasks.pop(0)
            self.completed += 1
            self.waits.append(now - task.created)
            self.next_try = now + 1
        else:
            self.wasted_calls += 1
            self.next_try = now + self._backoff(task.attempts)

    def _backoff(self, attempts: int) -> int:
        if self.policy == "immediate":
            return 1
        if self.policy == "fixed":
            return 3
        # exponential with jitter; model.rng is a numpy Generator in Mesa 4
        base = min(2 ** attempts, 16)
        return int(base + self.model.rng.integers(0, base + 1))


class CongestionModel(mesa.Model):
    def __init__(self, n_agents=None, capacity=None, policy=None,
                 task_rate=None, deadline_steps=None, rng=42, scenario=None):
        # run_scenarios passes scenario=...; direct use passes plain kwargs.
        if scenario is not None:
            super().__init__(scenario=scenario)
        else:
            super().__init__(rng=rng, scenario=CongestionScenario)
        sc = self.scenario
        self.n_agents = n_agents if n_agents is not None else sc.n_agents
        self.capacity = capacity if capacity is not None else sc.capacity
        self.policy = policy if policy is not None else sc.policy
        self.task_rate = task_rate if task_rate is not None else sc.task_rate
        self.deadline_steps = deadline_steps if deadline_steps is not None else sc.deadline_steps
        self.time_step = 0
        self.served_this_step = 0
        self.total_calls = 0
        for _ in range(self.n_agents):
            ApiAgent(self, self.policy)
        self.datacollector = mesa.DataCollector(model_reporters={
            "completed": lambda m: sum(a.completed for a in m.agents),
            "dropped": lambda m: sum(a.dropped for a in m.agents),
            "wasted_calls": lambda m: sum(a.wasted_calls for a in m.agents),
            "pending": lambda m: sum(len(a.tasks) for a in m.agents),
        })

    def serve_one(self) -> bool:
        self.total_calls += 1
        if self.served_this_step < self.capacity:
            self.served_this_step += 1
            return True
        return False

    def step(self) -> None:
        self.served_this_step = 0
        # new work arrives
        for agent in self.agents:
            if self.rng.random() < self.task_rate:
                agent.add_task(self.time_step, self.deadline_steps)
        self.agents.shuffle_do("step")
        self.datacollector.collect(self)
        self.time_step += 1

    def summary(self) -> dict:
        waits = [w for a in self.agents for w in a.waits]
        completed = sum(a.completed for a in self.agents)
        dropped = sum(a.dropped for a in self.agents)
        wasted = sum(a.wasted_calls for a in self.agents)
        return {
            "policy": self.policy,
            "completed": completed,
            "dropped": dropped,
            "wasted_calls": wasted,
            "total_calls": self.total_calls,
            "wasted_share": round(wasted / self.total_calls, 3) if self.total_calls else 0,
            "mean_wait": round(statistics.mean(waits), 2) if waits else None,
            "p95_wait": sorted(waits)[int(0.95 * (len(waits) - 1))] if waits else None,
        }


def run(policy: str, steps=200, seed=42, **kwargs) -> dict:
    model = CongestionModel(policy=policy, rng=seed, **kwargs)
    for _ in range(steps):
        model.step()
    return model.summary()


if __name__ == "__main__":
    for policy in ("immediate", "fixed", "exponential"):
        print(run(policy))
