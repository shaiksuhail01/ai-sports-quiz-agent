from datetime import datetime

from ddgs import DDGS


def get_live_news_context(
    sport_name,
    max_results=6
):
    """
    Retrieve diverse and recent sports information
    using multiple targeted web-search queries.
    """

    current_year = datetime.now().year

    search_queries = [
        (
            f"{sport_name} latest tournament "
            f"winners championship results "
            f"{current_year}"
        ),
        (
            f"{sport_name} recent records "
            f"achievements statistics "
            f"{current_year}"
        ),
        (
            f"{sport_name} latest major events "
            f"news competitions "
            f"{current_year}"
        )
    ]

    collected_results = []

    seen_urls = set()

    try:

        with DDGS() as ddgs:

            for query in search_queries:

                print(
                    f"\nSearching web for: "
                    f"{query}\n"
                )

                results = ddgs.text(
                    query,
                    max_results=3
                )

                for result in results:

                    url = result.get(
                        "href",
                        ""
                    )

                    # Skip duplicate URLs.

                    if (
                        not url
                        or url in seen_urls
                    ):

                        continue

                    seen_urls.add(
                        url
                    )

                    collected_results.append(
                        result
                    )

                    if (
                        len(collected_results)
                        >= max_results
                    ):

                        break

                if (
                    len(collected_results)
                    >= max_results
                ):

                    break

    except Exception as error:

        print(
            f"Web search failed: {error}"
        )

        return (
            "No relevant recent web results found."
        )

    if not collected_results:

        return (
            "No relevant recent web results found."
        )

    formatted_results = []

    for index, result in enumerate(
        collected_results,
        start=1
    ):

        title = result.get(
            "title",
            "No title"
        )

        snippet = result.get(
            "body",
            "No description available."
        )

        url = result.get(
            "href",
            "No URL available."
        )

        formatted_results.append(
            f"Web Source {index}\n"
            f"Title: {title}\n"
            f"Snippet: {snippet}\n"
            f"URL: {url}"
        )

    return "\n\n".join(
        formatted_results
    )


if __name__ == "__main__":

    context = get_live_news_context(
        sport_name="Cricket",
        max_results=6
    )

    print(
        "\nRetrieved Live Web Context:\n"
    )

    print(
        context
    )