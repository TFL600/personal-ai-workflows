# Syllabus: AI verification (example)

A reading list, one source per day, which the user reads themselves. The numbered order is the default arc (`nextArc` in state). Replies can reorder it or insert detours. Each entry says what to probe. Mark an entry **Already read** to skip it.

## Checking a model by rerunning it

1. **Defeating Nondeterminism in LLM Inference** (Thinking Machines, Sep 2025). https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference
	- Batch invariance as the real cause of nondeterminism. Probe: what fully deterministic inference would do to the thresholds a verifier has to set.
2. **TOPLOC: A Locality Sensitive Hashing Scheme for Trustless Verifiable Inference** (ICML 2025). https://arxiv.org/abs/2501.16007
	- Hashing activations so a third party can check a claimed output. Probe: what an adaptive attacker would try, and what the scheme assumes they cannot do.

## Verifying training

3. **What does it take to catch a Chinchilla?** (Shavit, 2023). https://arxiv.org/abs/2303.11341
	- The founding paper on monitoring large training runs through their compute. Probe: which assumptions have aged since 2023.

## Open phase

After the arc, the tutor follows the user's replies and `## Threads to pull` in the thread.
