# Model Context Protocol (MCP)

In late 2024, Anthropic introduced the Model Context Protocol (MCP), a shared protocol designed to standardize how AI systems define, discover, and invoke external tools. As described by Hou et al. (2026), MCP provides a common framework that separates tool implementation from how tools are used, enabling AI systems to combine knowledge retrieval with secure tool execution in one unified model.

MCP also supports runtime discovery and schema negotiation. In practice, a client can inspect the available tools, learn their capabilities, and call them in a consistent way. The protocol further supports bidirectional communication, which allows more flexible interaction between AI applications and external systems.

A key feature of MCP is that it is open-source and platform-agnostic, making it broadly adaptable across different software environments and ecosystems.

## MCP workflow

In the MCP workflow, a user prompt moves through a sequence of steps, including intent interpretation, tool selection, and API invocation. These interactions span the MCP host, client, and server. The server exposes tools, resources, and prompts that connect the model to external sources such as web services, databases, and local files.



## Reference

Hou, X., Zhao, Y., Wang, S., & Wang, H. (2026). Model Context Protocol (MCP): Landscape, Security Threats, and Future Research Directions. ACM Transactions on Software Engineering and Methodology. https://doi.org/10.1145/3796519
