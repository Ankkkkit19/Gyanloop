def compute_grade(total_marks: float, max_total: float, is_absent: bool = False) -> tuple[str, float]:
    """Compute 10-point CGPA letter grade and grade points."""
    if is_absent or max_total <= 0:
        return "F", 0.0

    pct = (total_marks / max_total) * 100.0
    if pct >= 90:
        return "O", 10.0
    if pct >= 80:
        return "A+", 9.0
    if pct >= 70:
        return "A", 8.0
    if pct >= 60:
        return "B+", 7.0
    if pct >= 50:
        return "B", 6.0
    if pct >= 45:
        return "C", 5.0
    if pct >= 40:
        return "P", 4.0
    return "F", 0.0
