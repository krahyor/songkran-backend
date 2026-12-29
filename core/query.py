from rest_framework.request import Request


def read_search_query(request: Request) -> str:
    """Use the first q in the URL, matching URLSearchParams.get('q') on the web."""
    if request.method != "GET":
        return ""
    terms = request.query_params.getlist("q")
    return terms[0].strip() if terms else ""
