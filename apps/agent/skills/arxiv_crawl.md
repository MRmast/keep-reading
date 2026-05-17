---
name: arxiv_crawl
description: Crawl academic papers from arXiv by category or search query. Downloads PDFs and extracts metadata.
version: "1.0"
tags: [crawl, arxiv, paper, fetch]
required_tools: [http_request, file_system]
input_schema:
  - name: categories
    type: list
    description: arXiv categories to crawl, e.g. ['cs.AI', 'cs.CV']
    required: false
    default: ["cs.AI"]
  - name: query
    type: string
    description: Additional search query to filter papers
    required: false
    default: ""
  - name: limit
    type: integer
    description: Maximum number of papers to fetch
    required: false
    default: 10
output_schema:
  papers: list of paper metadata
  total: integer
executor: skills.executors.arxiv_crawl:execute
---

# arxiv_crawl

## Purpose
Fetch academic papers from the arXiv API by category or search terms, download their PDFs, and extract structured metadata for ingestion into the paper database.

## Execution Strategy
1. Build the arXiv API query URL from the given parameters
2. Make an HTTP GET request to fetch the Atom XML feed
3. Parse XML entries to extract title, authors, abstract, categories, and publication date
4. Construct PDF URLs and download each PDF to `papers/{arxiv_id}.pdf`
5. Return structured paper metadata as a JSON object

## Parameters
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| categories | list | No | ["cs.AI"] | arXiv categories to search |
| query | string | No | "" | Additional search query |
| limit | integer | No | 10 | Maximum number of papers to fetch |

## Output Format
```json
{
  "papers": [
    {
      "source": "arxiv",
      "source_id": "2401.12345",
      "title": "...",
      "authors": ["..."],
      "abstract": "...",
      "published_at": "...",
      "pdf_url": "https://arxiv.org/pdf/2401.12345.pdf",
      "source_url": "https://arxiv.org/abs/2401.12345",
      "categories": [...],
      "tags": [],
      "local_pdf_path": "papers/2401.12345.pdf"
    }
  ],
  "total": 10
}
```

## Examples

### Example 1: Crawl recent AI papers
**Input:**
```json
{"categories": ["cs.AI"], "limit": 5}
```

**Expected Output:**
```json
{"papers": [...], "total": 5}
```

## Notes
- arXiv API rate limit: 1 request per 3 seconds
- PDFs are saved to `papers/{arxiv_id}.pdf`
- The `query` parameter supports arXiv search syntax
