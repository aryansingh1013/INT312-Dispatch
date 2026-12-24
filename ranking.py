from collections import Counter


def rank(rows, mode, interests, history, focus=None):
    """Rows arrive newest first. Stable sorting keeps that order for ties."""
    if not rows or mode == "Latest":
        return rows
    if focus is not None:
        story = rows[focus - 1]
        return [r for r in rows if r["category"] == story["category"]
                and r["id"] != story["id"]]
    if mode == "Trending":
        counts = Counter(r["category"] for r in rows)
        return sorted(rows, key=lambda r: counts[r["category"]], reverse=True)

    opened = Counter(r["category"] for r in rows if r["id"] in history)

    def priority(row):
        category = row["category"]
        return (row["id"] in history, category not in interests, -opened[category])

    return sorted(rows, key=priority)
