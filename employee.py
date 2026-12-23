"""Shared employee validation used by the website."""
from decimal import Decimal, InvalidOperation
import re


def validate_employee(values):
    name = str(values["name"]).strip()
    email = str(values["email"]).strip().lower()
    if not name or len(name) > 120:
        raise ValueError("Name must contain 1 to 120 characters.")
    if len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ValueError("Enter a valid email address.")
    try:
        salary = Decimal(str(values["salary"]))
        if not salary.is_finite() or not Decimal(0) <= salary <= Decimal("9999999999.99"):
            raise ValueError
        if salary != salary.quantize(Decimal("0.01")):
            raise ValueError
    except (InvalidOperation, ValueError):
        raise ValueError("Salary must be nonnegative with at most two decimal places.") from None
    result = {"name": name, "email": email, "salary": salary}
    for field in ("effective_lines", "leaves"):
        try:
            number = Decimal(str(values[field]))
            if not number.is_finite() or not 0 <= number <= 2147483647 or number != int(number):
                raise ValueError
        except (InvalidOperation, ValueError):
            raise ValueError(f"{field} must be a nonnegative whole number up to 2147483647.") from None
        result[field] = int(number)
    return result
