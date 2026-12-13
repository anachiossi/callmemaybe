"""The language models this program can drive."""

from pydantic import BaseModel, Field


class LLMModel(BaseModel):
    """One model: where to download it, facts, and its chat tags.

    Attributes:
        keys: the names --model accepts.
        country: where the maker is based.
        curiosity: what sets it apart here, then a fun fact. (for the show)
        parameters: its size in learned numbers.
        context: most tokens it can read at once, prompt + answer.
        system_open: the tag that opens the instructions' turn.
        user_open: the tag that opens the user's turn.
        turn_close: the tag that closes a turn.
        assistant_open: the tag that opens the model's turn.
        tools_open: its own tool-calling words before the functions,
            "" for the shared instruction (only where they measured better).
        tools_close: its own words after the functions.
        tools_json: the functions as JSON, not signatures.
    """

    keys: list[str]
    name: str
    path: str
    maker: str
    country: str
    curiosity: tuple[str, str]
    licence: str
    architecture: str
    parameters: int = Field(gt=0)
    context: int = Field(gt=0)

    system_open: str
    user_open: str
    turn_close: str
    assistant_open: str
    tools_open: str = ""
    tools_close: str = ""
    tools_json: bool = False


# The mandatory model for this project
QWEN3 = LLMModel(
    keys=["qwen", "qwen3"],
    name="Qwen3-0.6B",
    path="Qwen/Qwen3-0.6B",
    maker="Alibaba",
    country="China",
    curiosity=("The subject's model, a thinking one.",
               "Trained on 36 trillion tokens of text."),
    licence="apache-2.0",
    architecture="transformer",
    parameters=751_632_384,
    context=40_960,
    system_open="<|im_start|>system\n",
    user_open="<|im_start|>user\n",
    turn_close="<|im_end|>\n",
    assistant_open="<|im_start|>assistant\n<think>\n\n</think>\n\n",
)

# Bonus models.


SMOLLM2 = LLMModel(
    keys=["smol", "smollm2"],
    name="SmolLM2-360M",
    path="HuggingFaceTB/SmolLM2-360M-Instruct",
    maker="Hugging Face",
    country="France / USA",
    curiosity=("Fewest tokens (49k): 5 per name, slow.",
               "Its training data and recipe are open."),
    licence="apache-2.0",
    architecture="transformer",
    parameters=361_821_120,
    context=8_192,
    system_open="<|im_start|>system\n",
    user_open="<|im_start|>user\n",
    turn_close="<|im_end|>\n",
    assistant_open="<|im_start|>assistant\n",
)


GRANITE4 = LLMModel(
    keys=["granite", "granite4"],
    name="Granite-4.0-350M",
    path="ibm-granite/granite-4.0-350m",
    maker="IBM",
    country="USA",
    curiosity=("Its own chat tags, unlike the others.",
               "IBM's open models for business use."),
    licence="apache-2.0",
    architecture="transformer",
    parameters=352_379_904,
    context=32_768,
    system_open="<|start_of_role|>system<|end_of_role|>",
    user_open="<|start_of_role|>user<|end_of_role|>",
    turn_close="<|end_of_text|>\n",
    assistant_open="<|start_of_role|>assistant<|end_of_role|>",
    #  its trained tool format, around our signatures: 33 -> 37 of 44
    tools_open=("You are a helpful assistant with access to the following "
                "tools. You may call one or more tools to assist with the "
                "user query.\n\nYou are provided with function signatures "
                "within <tools></tools> XML tags:\n<tools>\n"),
    tools_close=("\n</tools>\n\nFor each tool call, return a json object "
                 "with function name and arguments within "
                 "<tool_call></tool_call> XML tags:\n<tool_call>\n"
                 '{"name": <function-name>, "parameters": '
                 "<args-json-object>}\n</tool_call>."),
)


LFM2 = LLMModel(
    keys=["lfm", "lfm2"],
    name="LFM2-350M",
    path="LiquidAI/LFM2-350M",
    maker="Liquid AI",
    country="USA",
    curiosity=("Not a pure transformer: the fastest.",
               "Born at MIT, inspired by worm nerves."),
    licence="lfm1.0",
    architecture="convolution + attention hybrid",
    parameters=354_483_968,
    context=128_000,
    system_open="<|startoftext|><|im_start|>system\n",
    user_open="<|im_start|>user\n",
    turn_close="<|im_end|>\n",
    assistant_open="<|im_start|>assistant\n",
    #  its trained tool format, JSON functions: subject 5 -> 9 of 11
    tools_open="List of tools: <|tool_list_start|>",
    tools_close="<|tool_list_end|>\nOutput function calls as JSON.",
    tools_json=True,
)

# Bigger bonus models (over 1 billion).
OLMO2 = LLMModel(
    keys=["olmo", "olmo2"],
    name="OLMo-2-1B",
    path="allenai/OLMo-2-0425-1B-Instruct",
    maker="Allen AI",
    country="USA",
    curiosity=("The biggest here: 1.5 billion numbers.",
               "Fully open: even its training data."),
    licence="apache-2.0",
    architecture="transformer",
    parameters=1_484_916_736,
    context=4_096,
    system_open="<|endoftext|><|system|>\n",
    user_open="<|user|>\n",
    turn_close="\n",
    assistant_open="<|assistant|>\n",
)


LLAMA32 = LLMModel(
    keys=["llama", "llama32"],
    name="Llama-3.2-1B",
    path="unsloth/Llama-3.2-1B-Instruct",
    maker="Meta",
    country="USA",
    curiosity=("Longest context: 131,072 tokens.",
               "Meta made it small enough for phones."),
    licence="llama3.2",
    architecture="transformer",
    parameters=1_235_814_400,
    context=131_072,
    system_open=(
        "<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\n"
    ),
    user_open="<|start_header_id|>user<|end_header_id|>\n\n",
    turn_close="<|eot_id|>",
    assistant_open="<|start_header_id|>assistant<|end_header_id|>\n\n",
)

# The one list of models: --model accepts each key (qwen, qwen3, ...).
ALL_MODELS = (QWEN3, SMOLLM2, GRANITE4, LFM2, OLMO2, LLAMA32)
MODELS: dict[str, LLMModel] = {}
for model in ALL_MODELS:
    for key in model.keys:
        MODELS[key] = model

DEFAULT_MODEL = QWEN3
