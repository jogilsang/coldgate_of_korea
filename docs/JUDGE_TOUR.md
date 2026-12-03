# Two-minute tour for a judge
1. Open `docs/img/architecture.png` (10 s): three layers outside the model, numbered 1-4.
2. Open `docs/report.html` (40 s): top cards are the headline; scroll to A16, the poisoned name in plain Korean that slips past keyword filters.
3. Open `docs/img/run_misdirection.png` (20 s): a live run, same record, two answers.
4. Open `docs/img/run_broken_diode.png` (20 s): the client diode is off on purpose and the Lambda hook still stops the run.
5. Read `RULES.md` (20 s): eight rules, each with the layer that enforces it.
6. Optional (no AWS needed): `pytest -q tests` runs the rule core in under a second.
