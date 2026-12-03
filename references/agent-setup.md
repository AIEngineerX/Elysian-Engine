# Agent setup and capability checks

“Agent-neutral” means portable instructions and an offline Python CLI, not a universal plugin installer or verified support for every product.

## Direct checkout use

A human or agent with an authorized terminal and filesystem can clone the public repository into a chosen working directory:

```sh
git clone https://github.com/AIEngineerX/Elysian-Engine.git
cd Elysian-Engine
python3 --version
python3 elysian_engine.py --help
python3 elysian_engine.py inspect examples/still.json
python3 -B -m unittest discover -s tests -v
```

Python must be 3.9 or later. No package installation is required for the offline core. Read `README.md`, `SKILL.md` and the linked references from the checkout. Use the README quickstart to compile into a new absolute external directory. Keep private media, approvals and outputs outside the checkout.

This does not install an agent, register a skill, connect an account, grant tools or execute a render. A passing inspection demonstrates the brief contract, not provider readiness.

## Match instructions to actual capabilities

| Environment | Supported approach | Boundary |
| --- | --- | --- |
| Agent with terminal and filesystem | Read the checkout and run the offline CLI under user authorization. | Command access does not imply network, image inspection or spending access. |
| Runtime with native `SKILL.md` discovery | Follow that runtime's current documented registration/import procedure and verify discovery. | File naming alone does not prove registration or compatibility. |
| Assistant with document access only | Read supplied documents, draft a brief and hand it to an operator. | Cannot claim local validation, installation or rendering. |
| Ordinary ChatGPT chat | Discuss or draft from supplied documents. | Cannot install this repository on the user's machine or gain provider credentials by reading a skill. |
| Tool-enabled hosted assistant | Use only the tools actually provided in that session. | A sandbox is not the user's workstation; persistence, downloads and network access vary. |

Do not guess agent-specific directories or copy into a profile automatically. If native registration is requested, consult the target runtime's documentation, confirm the intended profile/scope, preserve relative reference links and verify the runtime can load the entrypoint. If unsupported, use direct checkout reading rather than claiming a successful install.

## Readiness report before live work

Report each independently: repository readable; Python/CLI usable; permitted reference accessible; image/video review available; provider interface configured; exact model/schema available; quote available; explicit upload/submission authorization. Missing capabilities stay blocked or are handed to a human. Do not request secrets in prompts or commit them to configuration here.

The optional [Higgsfield workflow](higgsfield-workflow.md) is separate from agent setup. Registering a skill never grants a provider account or permission to spend.
