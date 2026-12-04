-- What each call used (tokens per model) and an estimated cost, written by the voice worker.
-- Estimates come from list prices in apps/agent/src/agent_builder/usage_cost.py.
alter table public.calls add column if not exists usage jsonb;
