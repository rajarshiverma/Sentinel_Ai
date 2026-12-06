"""Small arithmetic check for an investigation's context budget."""


def fits_context(limit: int, instructions: int, evidence: int, output_reserve: int) -> bool:
    """Check whether mandatory input and reserved output fit together."""
    values = (limit, instructions, evidence, output_reserve)
    if any(type(value) is not int or value < 0 for value in values):
        raise ValueError("token counts must be non-negative integers")
    return instructions + evidence + output_reserve <= limit
