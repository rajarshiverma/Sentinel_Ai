"""Small arithmetic check for an investigation's context budget."""


def fits_context(limit: int, instructions: int, evidence: int, output_reserve: int) -> bool:
    """Check whether mandatory input and reserved output fit together."""
    values = (limit, instructions, evidence, output_reserve)
    if any(type(value) is not int or value < 0 for value in values):
        raise ValueError("token counts must be non-negative integers")
    return instructions + evidence + output_reserve <= limit


def count_prompt_tokens(models, model: str, prompt: str) -> int:
    """Count the supplied prompt using a Gemini-compatible models client."""
    count = models.count_tokens(model=model, contents=prompt).total_tokens
    if type(count) is not int or count < 0:
        raise ValueError("token counter returned an invalid count")
    return count


def check_prompt_budget(models, model: str, prompt: str, *, limit: int, output_reserve: int, margin: int) -> None:
    """Reject prompts that cannot fit the supplied practice budget."""
    count = count_prompt_tokens(models, model, prompt)
    if not fits_context(limit, count, margin, output_reserve):
        raise ValueError("context budget exceeded")
