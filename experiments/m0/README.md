# M0 experiments

Throwaway. M1 deletes this directory. The criteria below were committed before the first run.

## H1: the runner can load a workflow from a Pax plugin class without starting Pax

True only if all hold:

1. A script loads a `Plugin` subclass from a `module:Class` string, builds it and gets its capabilities.
2. A plain `pydantic_ai.Agent` with a scripted model calls the plugin's tool.
3. No Pax app or session is built, no Pax settings file is opened, nothing is written under `HOME`.
4. With the working directory holding a `.pax/settings.json` that declares a plugin, or a malformed one,
   the run succeeds and the declared plugin is never imported.

## H2: Harness persistence and spend limits can serve as journal and budget

Journal, true only if a job made of plain function steps (no agent), killed midway and rerun in a new process:

1. does not repeat a finished effect,
2. can look an effect up by a stable key,
3. has recorded the intent before acting, so an interrupted effect reads as unknown.

Budget, true only if one job can be limited in all of:

1. attempts, cost (or tokens) and time,
2. across a process restart, without writing our own store or running a server,
3. with exhaustion surfacing as something the caller can turn into `unknown`.

H2 is true only if both parts are.
