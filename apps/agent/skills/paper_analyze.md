---
name: paper_analyze
description: Deeply analyze an academic paper using LLM. Extracts topics, tags, innovation points, scores innovation and relevance to user's direction, and evaluates reference value. Also adds the paper to the RAG knowledge base.
version: "1.0"
tags: [analyze, paper, llm, innovation, relevance, rag]
required_tools: [pdf_parser, file_system]
input_schema:
  - name: paper_id
    type: string
    description: ID of the paper to analyze
    required: true
  - name: text
    type: string
    description: Optional pre-extracted paper text
    required: false
    default: ""
  - name: user_direction
    type: string
    description: User's research direction for relevance evaluation
    required: false
    default: ""
output_schema:
  topics: list of strings
  tags: list of strings
  summary: string
  innovation_score: float 1-10
  relevance_score: float 1-10
  quality_score: float 1-10
executor: skills.executors.paper_analyze:execute
---

# paper_analyze

## Purpose
Perform a comprehensive academic analysis of a paper using a deep LLM. The analysis includes topic extraction, innovation scoring, relevance evaluation against the user's research direction, and an assessment of how the paper can be referenced or built upon.

## Execution Strategy
1. Load the paper from the repository by `paper_id`
2. Extract full text from PDF using `pdf_parser`, or fall back to abstract
3. Build a structured analysis prompt including paper metadata and user direction
4. Call the **deep** model (high-quality) for the analysis
5. Parse the JSON response
6. Save the analysis to the database via `PaperRepository`
7. Update the paper record with topics, innovation score, relevance score
8. Add the paper to the RAG memory for future semantic search

## Parameters
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| paper_id | string | Yes | — | ID of the paper to analyze |
| text | string | No | "" | Pre-extracted text (optional) |
| user_direction | string | No | "" | User's research direction |

## Output Format
```json
{
  "topics": ["Computer Vision", "Deep Learning"],
  "tags": ["image classification", "CNN"],
  "summary": "This paper proposes...",
  "key_points": ["Point 1", "Point 2"],
  "methodology": "The authors use...",
  "conclusion": "The results show...",
  "innovation_score": 8.5,
  "innovation_points": ["Novel architecture", "New dataset"],
  "relevance_score": 7.0,
  "relevance_analysis": "This paper is highly relevant because...",
  "reference_value": "Can be referenced for...",
  "quality_score": 8.0,
  "related_works": ["Work A", "Work B"],
  "model_used": "gpt-4o-mini"
}
```

## Scoring Guidelines
- **innovation_score** (1-10): Higher means more novel and groundbreaking
- **relevance_score** (1-10): Higher means more relevant to user's research direction
- **quality_score** (1-10): Overall academic quality

## Examples

### Example 1: Analyze a paper
**Input:**
```json
{"paper_id": "abc123", "user_direction": "multimodal learning"}
```

**Expected Output:**
```json
{
  "topics": ["Multimodal Learning", "Vision-Language"],
  "innovation_score": 8.5,
  "relevance_score": 9.0,
  "quality_score": 8.5
}
```
