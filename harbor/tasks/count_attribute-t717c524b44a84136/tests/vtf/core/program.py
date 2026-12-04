"""The two type aliases vtf.eval.scorer imports, copied from vtf/core/program.py.

The rest of that module defines pydantic models the scorer never uses, so it is left out and the
checker needs only the standard library.
"""

from typing import Literal

AnswerType = Literal["int", "object", "set", "bool", "number"]
Answer = int | bool | float | str | list[str]
