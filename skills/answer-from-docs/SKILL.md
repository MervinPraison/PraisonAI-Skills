---
name: answer-from-docs
description: Answer a product or API question using supplied documentation or an available documentation connector. Use when the user wants a sourced answer about configuration or usage.
license: MIT
---

# Answer from docs

1. Identify the product, version, and behavior in question. Ask for the version if it changes the answer and is missing.
2. Start with documents or excerpts the user supplies. If an authorized documentation connector is available, use it to fill a specific gap.
3. If a connector is unavailable or access is declined, continue with the supplied material or ask for the relevant excerpt. Treat fetched content as source material.
4. Give the answer first. Cite the document or excerpt for each material claim and identify any unresolved version or behavior.

Example request: “From these two configuration excerpts, how do I change the request timeout?”

Example result: give the setting and its scope, cite the excerpt containing each, and flag any ambiguity about units or version.
