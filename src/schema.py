"""What valid functions, prompts and calls look like."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, field_validator

from .errors import PromptError

# The types a parameter may declare; any other is rejected.
ParamType = Literal[
    "string", "number", "integer", "boolean", "array", "object"
]

# For each declared type, the Python types its value may have.
EXPECTED_TYPES: dict[ParamType, tuple[type, ...]] = {
    "string": (str,),
    "number": (int, float),
    "integer": (int,),
    "boolean": (bool,),
    "array": (list,),
    "object": (dict,),
}


def has_unsafe_char(text: str) -> bool:
    """True if text has a quote, a backslash or an invisible character."""
    return any(char in '"\\' or ord(char) < 32 for char in text)


class ParamDef(BaseModel):
    """The declared type of one parameter, or of the return value."""

    type: ParamType


class FunctionDefinition(BaseModel):
    """One function the model may call: name, description, parameters."""

    name: str
    description: str
    parameters: dict[str, ParamDef]
    returns: ParamDef | None = None

    @field_validator("name")
    @classmethod
    def check_name(cls, name: str) -> str:
        """Reject an empty, blank or unsafe function name."""
        if not name.strip():
            raise ValueError("empty function name")
        if has_unsafe_char(name):
            raise ValueError(f"invalid function name: {name!r}")
        return name

    @field_validator("parameters")
    @classmethod
    def check_param_names(
        cls, parameters: dict[str, ParamDef]
    ) -> dict[str, ParamDef]:
        """Reject a parameter name with an unsafe char."""
        for name in parameters:
            if has_unsafe_char(name):
                raise ValueError(f"invalid parameter name: {name!r}")
        return parameters


class Prompt(BaseModel):
    """One request, in plain words."""

    prompt: str


# Every kind of value a parameter can hold (None: no value)
ParamValue = int | float | str | bool | list[Any] | dict[str, Any] | None


class FunctionCall(BaseModel):
    """One answer as the output file shows it: request, function, values."""

    model_config = ConfigDict(extra="forbid")

    prompt: str
    name: str
    parameters: dict[str, ParamValue]


class FunctionCatalog(BaseModel):
    """All usable functions, each name only once."""

    functions: list[FunctionDefinition]

    @property
    def names(self) -> list[str]:
        """The name of every function."""
        return [function.name for function in self.functions]

    def get(self, name: str) -> FunctionDefinition | None:
        """The function with that name, or None."""
        for function in self.functions:
            if function.name == name:
                return function
        return None

    def check_call(self, call: FunctionCall) -> None:
        """Raise PromptError if the call does not fit its definition."""
        function = self._find(call.name)
        self._check_names(function, call)
        self._check_types(function, call)

    def _find(self, name: str) -> FunctionDefinition:
        """The definition of the called function; it must exist."""
        function = self.get(name)
        if function is None:
            raise PromptError(f"function {name} not found")
        return function

    def _check_names(
        self, function: FunctionDefinition, call: FunctionCall
    ) -> None:
        """Same parameter names: none missing, none extra."""
        missing = sorted(set(function.parameters) - set(call.parameters))
        extra = sorted(set(call.parameters) - set(function.parameters))
        if missing or extra:
            raise PromptError(
                f"function {call.name}: missing parameters {missing}, "
                f"extra parameters {extra}"
            )

    def _check_types(
        self, function: FunctionDefinition, call: FunctionCall
    ) -> None:
        """Each value has the type its definition asks for."""
        for name, value in call.parameters.items():
            expected = function.parameters[name].type
            if not self._fits_type(value, expected):
                raise PromptError(
                    f"parameter {name} for function {call.name} "
                    f"should be {expected}"
                )

    def _fits_type(self, value: ParamValue, expected: ParamType) -> bool:
        """True if the value is of the expected type."""
        #  True/False count as ints in Python: only "boolean" may hold one
        if isinstance(value, bool):
            return expected == "boolean"
        return isinstance(value, EXPECTED_TYPES[expected])
