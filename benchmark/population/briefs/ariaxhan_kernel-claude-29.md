## Problem

detect-secrets.sh catches AWS, GitHub, OpenAI, and private keys. Missing:
- Anthropic API keys (\`sk-ant-\`)
- Google Cloud service account keys (\`\"type\": \"service_account\"\`)
- Azure connection strings

## Fix

Add patterns to detect-secrets.sh:
```bash
# Anthropic keys
grep -rE 'sk-ant-[a-zA-Z0-9]{20,}' \"\$FILE\" && FOUND=1
# GCP service account
grep -rE '\"type\":\\s*\"service_account\"' \"\$FILE\" && FOUND=1
# Azure connection strings
grep -rE 'DefaultEndpointsProtocol=https;AccountName=' \"\$FILE\" && FOUND=1
```

Add corresponding tests (following the dynamic-construction pattern from existing tests to avoid self-detection).

## Done when

- [ ] 3 new secret patterns added
- [ ] Tests for each new pattern
- [ ] Existing tests still pass