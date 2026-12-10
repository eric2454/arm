"""Strict input validation shared by all JSON write routes."""

from datetime import date
import math
import re

from flask import request
from werkzeug.exceptions import BadRequest, UnsupportedMediaType


class ValidationError(ValueError):
    pass


def json_object():
    try:
        value = request.get_json()
    except (BadRequest, UnsupportedMediaType) as error:
        raise ValidationError("A valid JSON object is required") from error
    if not isinstance(value, dict) or not value:
        raise ValidationError("A non-empty JSON object is required")
    return value


def text(value, label, maximum=200):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= maximum:
        raise ValidationError(f"{label} must contain 1 to {maximum} characters")
    if any(ord(character) < 32 for character in value):
        raise ValidationError(f"{label} contains invalid characters")
    return value.strip()


def integer(value, label, minimum=1, maximum=9007199254740991):
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise ValidationError(f"{label} must be an integer between {minimum} and {maximum}")
    return value


def validate_password(value):
    if (
        not isinstance(value, str)
        or not 10 <= len(value) <= 128
        or not any(character.islower() for character in value)
        or not any(character.isupper() for character in value)
        or not any(character.isdigit() for character in value)
        or any(ord(character) < 32 for character in value)
    ):
        raise ValidationError("Password must contain 10 to 128 characters, uppercase, lowercase and a digit")
    return value


def credentials(data, registration=False):
    login = text(data.get("login"), "Login", 64)
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,64}", login):
        raise ValidationError("Login must contain 3 to 64 letters, digits, dots, underscores or hyphens")
    password = data.get("password")
    if registration:
        validate_password(password)
    elif not isinstance(password, str) or not password or len(password) > 128:
        raise ValidationError("Password is required")
    return login, password


def license_record(data):
    name = text(data.get("name"), "Name")
    kind = data.get("type")
    if kind not in ("Подписка", "Бессрочная"):
        raise ValidationError("Type must be Подписка or Бессрочная")
    total = integer(data.get("total"), "Total")
    price = data.get("price")
    if (
        isinstance(price, bool)
        or not isinstance(price, (int, float))
        or not 0 <= price <= 1_000_000_000_000
        or not math.isfinite(price)
    ):
        raise ValidationError("Price must be a finite non-negative number at most 1000000000000")
    expires = data.get("expires", "")
    if not isinstance(expires, str):
        raise ValidationError("Expiry must be an ISO date or an empty string")
    if kind == "Подписка":
        try:
            if len(expires) != 10 or date.fromisoformat(expires).isoformat() != expires:
                raise ValueError
        except ValueError as error:
            raise ValidationError("A valid ISO expiry date is required for subscriptions") from error
    elif expires:
        raise ValidationError("Perpetual licenses must have an empty expiry")
    return name, kind, total, price, expires


def installation_record(data):
    return integer(data.get("lic"), "License ID"), text(data.get("room"), "Room", 80), integer(data.get("count"), "Count")
