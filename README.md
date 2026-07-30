# pilot_ITS_experiments

These experiments are not directly part of my bachelor's work but are intended to explore what is possible in the design of a minimal viable intelligent tutoring system (ITS) using multi-agent LLMs with an ad-hoc A2A and MCP.

## Status and scope

**This is exploratory pilot work, not thesis work.** Nothing here is a thesis deliverable:
no thesis has been applied for or begun. The purpose is to learn what these tools can do and
to find out which ideas are even technically feasible, well before any formal proposal
exists.

Consequently, the experiments in this repository are **not** a plan of record. Whatever a
future thesis might investigate would be decided at that time, and would very likely differ
from what is tried here — several experiments below exist precisely to find out that an idea
*doesn't* work, which is a good outcome for a pilot and a bad one for a plan.

## Goals

Here are the main goals of this project:

- Try out different MCP servers, including MCP lab concepts
- Learn more about A2A
- Explore and implement architectures similar to the ones described in the references below
- Probe whether a persistent, probabilistic misconception model can double as a cache over
  earlier diagnostic inference — and where that reuse becomes unsafe

## Experiments

Two strands live here:

- `MCP_Experiments/` and `Agent_experiments/` — the original standalone spikes: a symbolic
  calculus MCP server and a local-model agent demo. Kept as pedagogical reference.
- `components/` and `experiments/` — a component gallery of minimal "hello X" primitives plus
  a set of small, falsifiable experiments built on them. See
  [POC_PROGRAM.md](POC_PROGRAM.md) for the index, how to run them, and results so far.

## Data attribution

This project uses the **Eedi — Mining Misconceptions in Mathematics** dataset:

> Jules King, L Burleigh, Simon Woodhead, Panagiota Kon, Perpetual Baffour, Scott Crossley,
> Walter Reade, and Maggie Demkin. *Eedi - Mining Misconceptions in Mathematics.*
> https://kaggle.com/competitions/eedi-mining-misconceptions-in-mathematics, 2024. Kaggle.

Licensed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
Used here for non-commercial academic research.

**Changes / derived material.** The dataset files themselves are *not* redistributed in this
repository (see `.gitignore`); obtain them from Kaggle as described in
[data/eedi/README.md](data/eedi/README.md). This repository contains material *derived* from
the dataset: an executable rule library keyed on Eedi `MisconceptionId`s, short quoted
misconception names used as labels in code and reports, a dev/held-out split of the question
set, and aggregate statistics computed over it.

## References

### Related work on multi-agent tutoring systems

- Wang, T., Zhan, Y., Lian, J., Hu, Z., Yuan, N. J., Zhang, Q., Xie, X., & Xiong, H. (2025). LLM-powered Multi-agent Framework for Goal-oriented Learning in Intelligent Tutoring System. Companion Proceedings of the ACM on Web Conference 2025, 510–519. https://doi.org/10.1145/3701716.3715244

- Gandour, A., & Sarirete, A. (2026). PhysicsAgentTutor: A Diagnostic Reasoning Agent for Personalized Physics Tutoring. 2026 23rd International Learning and Technology Conference (L&T), Learning and Technology Conference (L&T), 2026 23rd International, 23, 305–310. https://doi.org/10.1109/LT68265.2026.11592525

- Zhu, Y., Liu, L., Yu, J., & Zhang, D. (2026). LLM-Based Multi-Agent Orchestration: A Survey of Frameworks, Communication Protocols, and Emerging Patterns. Future Internet, 18(6), 326. https://doi.org/10.3390/fi18060326

### MCP lab / embodied AI related work

- Fu, L., Salimpour, S., Militano, L., Edelman, H., Queralta, J. P., & Toffetti, G. (2025). ROSBag MCP Server: Analyzing Robot Data with LLMs for Agentic Embodied AI Applications. 2025 International Conference on Robotic Computing and Communication (RoboticCC), Robotic Computing and Communication (RoboticCC), 2025 International Conference on, ROBOTICCC, 70–77. https://doi.org/10.1109/RoboticCC68732.2025.00025

