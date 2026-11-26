import re

# <column> <op> <value>, where value is a number, a single-quoted string without
# quotes inside, or a single bare word. Anything else (OR/AND chains, comments,
# subqueries, stacked statements) is rejected. Multi-char operators come first
# so ">=" is not read as ">" followed by "= value".
_FILTER = re.compile(
    r"^\s*(\w+)\s*(>=|<=|=|>|<)\s*"
    r"(?:'([^';]*)'|(-?\d+(?:\.\d+)?)|([A-Za-z_]\w*))\s*$"
)


def make_safe_filter_parser(allowed_columns: set, allowed_operators: set = {"=", ">", "<", ">=", "<="}):
    def parse_safe_filter(query: str):
        match = _FILTER.match(query)
        if not match:
            return None
        column, operator, quoted, number, word = match.groups()
        if column not in allowed_columns or operator not in allowed_operators:
            return None
        if number is not None:
            value = float(number) if "." in number else int(number)
        else:
            value = quoted if quoted is not None else word
        return column, operator, value
    return parse_safe_filter
