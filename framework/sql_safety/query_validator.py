import re

def make_safe_filter_parser(allowed_columns: set, allowed_operators: set = {"=", ">", "<", ">=", "<="}):
    def parse_safe_filter(query: str):
        match = re.match(r"^\s*(\w+)\s*(=|>|<|>=|<=)\s*'?([^';\-\-]+?)'?\s*$", query)
        if not match:
            return None
        column, operator, value = match.groups()
        if column not in allowed_columns or operator not in allowed_operators:
            return None
        return column, operator, value
    return parse_safe_filter