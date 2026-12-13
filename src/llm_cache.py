"""The model and its token table, built once per run."""

import json
from pathlib import Path
from typing import Any

from llm_sdk import Small_LLM_Model
from pydantic import BaseModel, ConfigDict, PrivateAttr

from .byte_table import bytes_to_unicode
from .errors import FileError, ModelError
from .models import LLMModel

# How many texts encode() remembers: a run asks for the same ones again
ENCODED_KEPT = 256


class LLMCache(BaseModel):
    """The loaded model and its token table.

    Attributes:
        table: each token id's text (table[2629] is " sum"), "" if none.
        by_text: the reverse (by_text[" sum"] = [2629]).
        special: tags around turns, not text (151644 is "<|im_start|>").
        longest: the length of the longest token, in bytes.
        _encoded: texts already turned into ids, kept to reuse.
        model_config: lets pydantic store the model object it cannot check.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    model: LLMModel
    llm: Small_LLM_Model
    table: list[str]
    by_text: dict[str, list[int]]
    special: dict[int, str]
    longest: int
    _encoded: dict[str, tuple[int, ...]] = PrivateAttr(default_factory=dict)

    @classmethod
    def build(cls, model: LLMModel) -> "LLMCache":
        """Load the model and build its token table.

        Args:
            model: the model to load.
        Returns:
            the loaded model with its token table.
        Raises:
            FileError: the tokenizer file is missing.
            ModelError: the tokenizer cannot be used.
        """
        llm = Small_LLM_Model(model.path)
        data = _read_tokenizer_json(llm)
        vocab = _get_normal_tokens(data)
        special = _get_special_tokens(data)
        mask_size = _read_mask_size(llm)
        table = _token_table(vocab, special, mask_size)
        return cls(model=model, llm=llm, table=table,
                   by_text=_ids_by_text(table), special=special,
                   longest=_longest(table))

    def encode(self, text: str) -> list[int]:
        """Return the token ids of text, as plain ints (a new list)."""
        if text not in self._encoded:
            if len(self._encoded) >= ENCODED_KEPT:
                self._encoded.clear()
            ids: list[int] = self.llm.encode(text)[0].tolist()
            self._encoded[text] = tuple(ids)
        return list(self._encoded[text])


# Byte-level tokenizers store a space as Ġ (Ġsum = " sum") and
# _decode_token turns it back; other kinds are refused, that would fail.
def _read_tokenizer_json(llm: Small_LLM_Model) -> dict[str, Any]:
    """Read tokenizer.json; refuse it if not byte-level."""
    tokenizer_path = llm.get_path_to_tokenizer_file()
    if not Path(tokenizer_path).is_file():
        raise FileError(f"Tokenizer file not found at {tokenizer_path}")
    with open(tokenizer_path, "r", encoding="utf-8") as f:
        data: dict[str, Any] = json.load(f)
    if "ByteLevel" not in str(data.get("pre_tokenizer")):
        raise ModelError(
            "Unsupported tokenizer: only byte-level ones are supported."
        )
    return data


def _get_normal_tokens(data: dict[str, Any]) -> dict[str, int]:
    """Every normal token with its id number."""
    try:
        vocab: dict[str, int] = data["model"]["vocab"]
    except KeyError as error:
        raise ModelError("tokenizer.json has no model.vocab") from error
    return vocab


def _get_special_tokens(data: dict[str, Any]) -> dict[int, str]:
    """Return the added tokens (<|im_start|>, </think>...) by id."""
    try:
        added: list[dict[str, Any]] = data["added_tokens"]
    except KeyError as error:
        raise ModelError("tokenizer.json has no added_tokens") from error
    special = {}
    for token in added:
        special[token["id"]] = token["content"]
    return special


def _read_mask_size(llm: Small_LLM_Model) -> int:
    """Count the tokens the model can output, by running it once."""
    ids: list[int] = llm.encode("a")[0].tolist()
    return len(llm.get_logits_from_input_ids(ids))


def _token_table(
    vocab: dict[str, int], special: dict[int, str], mask_size: int
) -> list[str]:
    """Return each token id's real text, or "" if it has none."""
    char_to_byte = {char: byte for byte, char in bytes_to_unicode().items()}
    #  "" = no text: the special tags (skipped below) and the spare
    #  slots the model has beyond its vocabulary
    table = [""] * mask_size
    for token, token_id in vocab.items():
        if token_id < mask_size and token_id not in special:
            table[token_id] = _decode_token(token, char_to_byte)
    return table


def _decode_token(token: str, char_to_byte: dict[str, int]) -> str:
    """Return a token's real characters; half of one as a stand-in."""
    try:
        raw = bytes(char_to_byte[char] for char in token)
    except KeyError:
        return ""
    #  a token may hold half a character (🦖 = 4 bytes, often 2 tokens):
    #  surrogateescape keeps those bytes as stand-ins, nothing lost
    return raw.decode("utf-8", "surrogateescape")


def _ids_by_text(table: list[str]) -> dict[str, list[int]]:
    """Each token text and the ids that spell it (empty ones left out)."""
    by_text: dict[str, list[int]] = {}
    for token_id, text in enumerate(table):
        if text:
            by_text.setdefault(text, []).append(token_id)
    return by_text


def _longest(table: list[str]) -> int:
    """The byte length of the longest token text."""
    #  surrogateescape: turns the stand-ins back into their exact bytes
    return max(len(text.encode("utf-8", "surrogateescape")) for text in table)
