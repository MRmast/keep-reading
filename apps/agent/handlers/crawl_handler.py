"""Crawl Handler - 论文抓取/比较/推荐（薄适配层）"""
from core.request import Request, Response


def make_handlers(agent_service):
    async def crawl_papers(request: Request) -> Response:
        data = request.json()
        try:
            agent_id = await agent_service.run_agent_async(
                "crawler",
                {
                    "source": data.get("source", "arxiv"),
                    "categories": data.get("categories", []),
                    "query": data.get("query", ""),
                    "limit": data.get("limit", 10),
                },
                event_type="paper.crawled",
            )
            return Response.json({"message": "Crawling started", "agent_id": agent_id})
        except Exception as e:
            return Response.error(str(e), 500)

    async def compare_papers(request: Request) -> Response:
        data = request.json()
        paper_ids = data.get("paperIds", [])
        if len(paper_ids) < 2:
            return Response.bad_request("Need at least 2 papers to compare")
        try:
            agent_id = await agent_service.run_agent_async(
                "comparer",
                {"paper_ids": paper_ids},
            )
            return Response.json({"message": "Comparison started", "agent_id": agent_id})
        except Exception as e:
            return Response.error(str(e), 500)

    async def recommend_papers(request: Request) -> Response:
        data = request.json()
        try:
            agent_id = await agent_service.run_agent_async(
                "recommender",
                {
                    "user_id": data.get("userId", ""),
                    "categories": data.get("categories", []),
                    "limit": data.get("limit", 10),
                },
            )
            return Response.json({"message": "Recommendation started", "agent_id": agent_id})
        except Exception as e:
            return Response.error(str(e), 500)

    async def get_citation(request: Request) -> Response:
        paper_id = request.path_params.get("id", "")
        fmt = request.query_params.get("format", "bibtex")
        try:
            result = await agent_service.run_agent_task(
                "citation",
                {"paper_id": paper_id, "format": fmt},
            )
            return Response.json(result.get("result", {}))
        except Exception as e:
            return Response.error(str(e), 500)

    return {
        "crawl_papers": crawl_papers,
        "compare_papers": compare_papers,
        "recommend_papers": recommend_papers,
        "get_citation": get_citation,
    }
