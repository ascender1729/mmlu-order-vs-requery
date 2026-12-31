"""Amazon Bedrock model ids used in the September 2026 run (us-east-1)."""

MODELS = {
    "llama3.1-8b": "us.meta.llama3-1-8b-instruct-v1:0",
    "llama4-scout-17b": "us.meta.llama4-scout-17b-instruct-v1:0",
    "llama3.3-70b": "us.meta.llama3-3-70b-instruct-v1:0",
    "llama4-maverick": "us.meta.llama4-maverick-17b-instruct-v1:0",
    "claude-haiku-4.5": "us.anthropic.claude-haiku-4-5-20251001-v1:0",
    "claude-sonnet-4.5": "us.anthropic.claude-sonnet-4-5-20250929-v1:0",
    "claude-opus-4.8": "us.anthropic.claude-opus-4-8",
    "qwen3-32b": "qwen.qwen3-32b-v1:0",
    "qwen3-next-80b": "qwen.qwen3-next-80b-a3b",
    "deepseek-v3.2": "deepseek.v3.2",
    "kimi-k2.5": "moonshotai.kimi-k2.5",
    "mistral-large-3": "mistral.mistral-large-3-675b-instruct",
}

# Rejected an explicit temperature, so it ran at the provider default, not 0.
NO_TEMP = {"us.anthropic.claude-opus-4-8"}
