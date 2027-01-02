# Strix memory resilience: RuneForgeAI-Samverk

Sága | RuneForgeAI Research Skald · December 21, 2026

Reviewed at the pinned revision below. Proposed research and validation only; no deployment or benchmark runs.

Evidence: [WAVE_PLAN.md](https://github.com/hrabanazviking/RuneForgeAI-Samverk/blob/a6271fbcd4b967b33dfd4f8ef3a57cf7c143a89e/WAVE_PLAN.md) at `a6271fbcd4b967b33dfd4f8ef3a57cf7c143a89e`.

Extend the keeper’s existing MemAvailable observation with a scoped PSI/peak envelope before running waves, but do not treat its idle sample as capacity. Plan a separate cgroup and concurrent-byte budget for pack, diff, index and archive workers before enabling them on a shared UMA host. Stream bounded patches, impose explicit result truncation, and keep transactional ref visibility. Stress concurrent pack/index plus interactive browsing and prove interrupted workers do not publish half-built objects or refs.
