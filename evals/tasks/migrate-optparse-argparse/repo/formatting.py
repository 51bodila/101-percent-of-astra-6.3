"""Output formats for wordstat."""
import json


def format_text(rows, total, unique):
    lines = ["%5d  %s" % (count, word) for word, count in rows]
    lines.append("total: %d words, %d unique" % (total, unique))
    return "\n".join(lines)


def format_json(rows, total, unique):
    data = {
        "total": total,
        "unique": unique,
        "top": [{"word": word, "count": count} for word, count in rows],
    }
    return json.dumps(data, indent=2)
