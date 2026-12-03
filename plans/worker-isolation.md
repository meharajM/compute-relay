# Worker isolation implementation

The canonical plan is now [security-plan.md](../security-plan.md). It covers a clean installation on the physical Linux Worker, with no migration or legacy compatibility path.

The user authorized use of the Worker without data recovery; SSH was restored. The Bubblewrap primitive and five boundary tests exist, but app transport, capability brokers, and complete product integration remain unfinished. See the canonical plan for the implementation order, diagrams, verification matrix, and release gates.
