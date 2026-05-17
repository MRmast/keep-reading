---
name: translate
description: Translate an academic paper into Chinese, paragraph by paragraph, using LLM. Preserves technical terminology.
version: "1.0"
tags: [translate, paper, chinese, llm]
required_tools: [pdf_parser, file_system]
input_schema:
  - name: paper_id
    type: string
    description: ID of the paper to translate
    required: true
  - name: sections
    type: list
    description: Optional list of section names to translate
    required: false
    default: null
output_schema:
  paper_id: string
  translations: list of {index, original, translated}
executor: skills.executors.translate:execute
---

# translate

## Purpose
Translate an academic paper from English to Chinese paragraph by paragraph. Technical terminology is preserved and transliterated where appropriate.

## Execution Strategy
1. Load the paper from the repository by `paper_id`
2. Extract text from PDF using `pdf_parser` tool, or fall back to abstract
3. Split text into paragraphs
4. For each paragraph, call the LLM with a system prompt defining the translator role
5. Short paragraphs (< 10 chars) are kept as-is
6. Collect all translations into a structured result

## Parameters
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| paper_id | string | Yes | — | ID of the paper to translate |
| sections | list | No | null | Optional section filter |

## Output Format
```json
{
  "paper_id": "abc123",
  "translations": [
    {"index": 0, "original": "...", "translated": "..."}
  ]
}
```

## Examples

### Example 1: Translate a paper
**Input:**
```json
{"paper_id": "abc123"}
```

**Expected Output:**
```json
{
  "paper_id": "abc123",
  "translations": [
    {"index": 0, "original": "Abstract", "translated": "摘要"}
  ]
}
```
