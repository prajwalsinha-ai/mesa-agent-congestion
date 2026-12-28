# What was hard building this in Mesa 4.0 alpha

Written while building, in the order I hit things.

1. **Where do model parameters live now?** My first version took plain
   kwargs: `CongestionModel(policy="fixed", capacity=20)`. That worked
   until I tried the parameter sweep. `run_scenarios` constructs the
   model as `model_class(scenario=scenario)`, so all 3 runs failed with
   "unexpected keyword argument 'scenario'". The failure was only a
   warning, the sweep returned a store, and I had to check
   `store.failed()` to see why nothing ran. I fixed it by adding a
   `CongestionScenario(Scenario)` with typed fields and making the model
   read `self.scenario`, while still accepting plain kwargs for direct
   use. That dual path is a bit awkward to write. An example showing a
   model that works both ways would have saved time.

2. **DataCollector or Recorder?** I used the classic `DataCollector`
   first because that is what most examples in my head use. But
   `RunConfiguration` extracts output from `model.data_recorder` by
   default, which expects the new Recorder/DataRecorder world
   (`get_all_dataframes()`), not DataCollector. There are now several
   similarly named things: DataCollector, DataRecorder,
   JSONDataRecorder, Recorder, ModelDataSet. As a new user I could not
   tell which one is the recommended path for a new Mesa 4 model. I
   worked around it by subclassing `RunConfiguration.extract_output`
   to return my summary, but I am not sure that is the intended way.

3. **Time.** `model.time` is a float and `run_for(10)` calls `step()`
   once per time unit, which is nice. But my agents needed an integer
   step count for deadlines and backoff, so I kept my own `time_step`
   counter next to `model.time`. It was not obvious whether I should
   use `int(model.time)`, schedule events with `schedule_event`, or
   just count steps myself for a discrete model like this.

4. **Random numbers.** `model.rng` is a NumPy Generator, so jitter is
   `rng.integers(...)`, while `model.random` is the stdlib one. Both
   exist and the docs mention both. For reproducibility I had to be
   careful to only use `model.rng`, and shuffle order in
   `agents.shuffle_do("step")` also affects who gets capacity first,
   which matters a lot in this model.

5. **Small things that worked well.** `agents.shuffle_do("step")` is
   exactly what I wanted for fair ordering. `run_for`/`run_until` are
   clearer than the old `run_model`. Scenario fields with defaults made
   the sweep readable once I understood the pattern. `store.failed()`
   giving per-run failure info is genuinely useful, I just wish the
   first failure was louder.

Things I did not try yet: visualization (Solara), DiskStore for sweep
output, and the movement API from PR #5290.
