"""The fixed lessons of the show: texts and numbers no run changes."""

from .engine import (GREY, MODEL, PY, TEXT, Tree)

#  the subject's time limit, in seconds
LIMIT = 300

#  one line in the card: the architecture field can be too wide
KINDS_SHORT = {"convolution + attention hybrid": "hybrid"}

#  the request bias, told on an example; per token: the text written so
#  far, the model's pick and why (tokens chosen to show each case)
BIAS_REQUEST = "Greet the big dog"
BIAS_STEPS = [
    ("", "the", "no push: it picks the start"),
    ("the", " big", 'pushed ↑, beats " small"'),
    ("the big", " dog", 'both pushed: " dog" and "'),
    ("the big dog", '"', "pushed: the piece ends here"),
]

#  what each mask shape means: what was written, what may come next
STRING_SITUATIONS = {
    "": "1st token of the value: the opening",
    " ": "the space: the quote next",
    ' "': "open: text, or the end quote",
    ' "a': "text: more, or the end quote",
    ' "a ': "a space last: text, no end",
    "\\": "after a lone \\: an escape",
}
#  a String shape not above is ' "' + the bytes of half a character
HALF_CHARACTER = "half a character: its rest"
#  a Number shape, by its last mark ("9" is any run of digits)
NUMBER_SITUATIONS = {
    "": "1st token of the value: the space",
    " ": "the space: a digit or a minus",
    "-": "the minus: a digit",
    "9": "digits: more, a dot, or end",
    ".": "the dot: a digit",
}
DECIMALS = "decimals: more, or end"

#  the Makefile's help art, without its frame: the stage is the frame
ART = [
    " ██████╗ █████╗ ██╗     ██╗         ███╗   ███╗███████╗",
    "██╔════╝██╔══██╗██║     ██║         ████╗ ████║██╔════╝",
    "██║     ███████║██║     ██║         ██╔████╔██║█████╗  ",
    "██║     ██╔══██║██║     ██║         ██║╚██╔╝██║██╔══╝  ",
    "╚██████╗██║  ██║███████╗███████╗    ██║ ╚═╝ ██║███████╗",
    " ╚═════╝╚═╝  ╚═╝╚══════╝╚══════╝    ╚═╝     ╚═╝╚══════╝",
    "",
    "███╗   ███╗ █████╗ ██╗   ██╗██████╗ ███████╗",
    "████╗ ████║██╔══██╗╚██╗ ██╔╝██╔══██╗██╔════╝",
    "██╔████╔██║███████║ ╚████╔╝ ██████╔╝█████╗  ",
    "██║╚██╔╝██║██╔══██║  ╚██╔╝  ██╔══██╗██╔══╝  ",
    "██║ ╚═╝ ██║██║  ██║   ██║   ██████╔╝███████╗",
    "╚═╝     ╚═╝╚═╝  ╚═╝   ╚═╝   ╚═════╝ ╚══════╝",
]

SIGNATURE = "anade-mo @42Rome"

#  the art's info lines, cut to fit the side box
ABOUT = [
    ["From natural language prompts", "to function calls in JSON."],
    ["Using constrained decoding on", "Small Byte-level LLMs."],
]

#  the Tokens slide: the usual ways to cut text, and what each gives
TOKEN_METHODS = [
    ("word-level", "one per word: rare words unknown"),
    ("character-level", "one per letter: very long texts"),
    ("byte-level", "BPE: merge the most frequent pair of bytes"),
    ("WordPiece", "close to BPE (BERT)"),
    ("Unigram", "keep the pieces that explain text best"),
]
#  how BPE merges build "␣sum" from its 4 bytes (an illustration)
MERGE_STEPS = [["20", "73", "75", "6D"], [" s", "u", "m"], [" su", "m"],
               [" sum"]]
#  ␣café: é is 2 bytes in UTF-8, C3 A9; one token in Qwen3 (with the space)
ACCENT_STEPS = [["20", "63", "61", "66", "C3", "A9"], [" ca", "f", "é"],
                [" caf", "é"], [" café"]]

#  (JSON text, what it shows); valid or not is decided by json.loads
#  machine learning: who writes the rules
CODE_VS_ML = [
    ("normal programming", "a person writes the rules",
     "rules + input → answer"),
    ("machine learning", "the computer learns them",
     "examples + answers → rules"),
]
#  the usual kind of model, generic: numbers through layers
NETWORK_FLOW = ["input as a vector", "layer", "layer", "…",
                "output as a vector"]
NETWORK_WHAT = ("Vector: a list of numbers. Matrix: a grid of them, the "
                "parameters. Each layer multiplies and adds, billions of "
                "times. Many layers = deep learning.")
#  training, in its order: (step, what it does, its formal name)
TRAIN_STEPS = [
    ("1 guess", "input in, guess out", "forward pass"),
    ("2 measure", "how far from the right answer", "loss"),
    ("3 trace back", "how much each number caused it", "backpropagation"),
    ("4 nudge", "move each number a little", "gradient descent"),
]
TRAIN_REPEAT = "then the next example: millions, many times over"
#  why it costs so much: (what, why)
TRAIN_NEEDS = [
    ("data", "it learns from examples: too few, and it memorises"),
    ("chips", "a GPU does thousands of multiplications at once"),
]
#  how LLMs write, and what made it fast: (trick, its idea)
SPEED_TRICKS = [
    ("KV cache", "keep the work on past tokens"),
    ("quantization", "smaller numbers, less to move"),
    ("speculative decoding", "a small model guesses, a big model checks"),
    ("mixture of experts", "only a few blocks per token"),
    ("batching", "many users in one call"),
    ("distillation", "small models taught by big ones"),
    ("faster chips", "memory that moves faster"),
]
INFERENCE = "After training the numbers are frozen: using them is inference."
#  models and what they turn into what; the last is ours
MODEL_KINDS = [
    ("image classifier", "photo → \"cat\""),
    ("spam filter", "email → spam?"),
    ("weather model", "today → tomorrow"),
    ("image generator", "text → picture"),
    ("speech to text", "voice → text"),
]
LANGUAGE_MODEL = ("language model", "text → next token")
JSON_EXAMPLES = [
    ('{"a": 2.0}', "a number"),
    ('{"s": "hello"}', "a string: double quotes"),
    ('{"s": "say \\"hi\\""}', 'a " inside, escaped: \\"'),
    ('{"p": "C:\\\\Users"}', "a real backslash: \\\\"),
    ('{"f": {"n": "shrek"}}', "an object inside an object: }}"),
    ("{'s': 'hello'}", "single quotes are Python"),
    ('{"a": 2, }', "a comma before }"),
    ('{"s": "say "hi""}', 'a bare " ends the string'),
    ('{"p": "C:\\Users"}', "\\U is not an escape"),
]

JSON_WHAT = ("JSON is a text format for data: keys and values, readable "
             "by people and by programs.")

JSON_WHY = ("Why JSON: every language reads it (Python: json.loads), "
            "and it is strict: a text parses or it does not. So every "
            "call can be checked by a program.")

#  the subject, chapter III.3 and V.3.3, word for word
#  her six verbs: how this code constrains (not on a slide now)
CONSTRAINTS = [
    ("parses", "selects only the valid inputs"),
    ("writes", "prefills the fixed parts of the answer format"),
    ("filters", "masks the tokens for each phase"),
    ("boosts", "gives a bias bonus to tokens that copy the request"),
    ("heals", "fixes some values after the model has finished"),
    ("limits", "refuses a prompt whose answer cannot fit"),
]
#  the act titles in the logo's figlet font, ANSI Shadow (copied)
TITLES = {
    "LEARN": [
        "██╗     ███████╗ █████╗ ██████╗ ███╗   ██╗",
        "██║     ██╔════╝██╔══██╗██╔══██╗████╗  ██║",
        "██║     █████╗  ███████║██████╔╝██╔██╗ ██║",
        "██║     ██╔══╝  ██╔══██║██╔══██╗██║╚██╗██║",
        "███████╗███████╗██║  ██║██║  ██║██║ ╚████║",
        "╚══════╝╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═══╝",
    ],
    "START": [
        "███████╗████████╗ █████╗ ██████╗ ████████╗",
        "██╔════╝╚══██╔══╝██╔══██╗██╔══██╗╚══██╔══╝",
        "███████╗   ██║   ███████║██████╔╝   ██║   ",
        "╚════██║   ██║   ██╔══██║██╔══██╗   ██║   ",
        "███████║   ██║   ██║  ██║██║  ██║   ██║   ",
        "╚══════╝   ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝   ",
    ],
    "DECODE": [
        "██████╗ ███████╗ ██████╗ ██████╗ ██████╗ ███████╗",
        "██╔══██╗██╔════╝██╔════╝██╔═══██╗██╔══██╗██╔════╝",
        "██║  ██║█████╗  ██║     ██║   ██║██║  ██║█████╗  ",
        "██║  ██║██╔══╝  ██║     ██║   ██║██║  ██║██╔══╝  ",
        "██████╔╝███████╗╚██████╗╚██████╔╝██████╔╝███████╗",
        "╚═════╝ ╚══════╝ ╚═════╝ ╚═════╝ ╚═════╝ ╚══════╝",
    ],
    "RESULTS": [
        "██████╗ ███████╗███████╗██╗   ██╗██╗  ████████╗███████╗",
        "██╔══██╗██╔════╝██╔════╝██║   ██║██║  ╚══██╔══╝██╔════╝",
        "██████╔╝█████╗  ███████╗██║   ██║██║     ██║   ███████╗",
        "██╔══██╗██╔══╝  ╚════██║██║   ██║██║     ██║   ╚════██║",
        "██║  ██║███████╗███████║╚██████╔╝███████╗██║   ███████║",
        "╚═╝  ╚═╝╚══════╝╚══════╝ ╚═════╝ ╚══════╝╚═╝   ╚══════╝",
    ],
}
#  what the basics explain, before any code
LEARN_TREE: Tree = [
    ("machine learning", [
        ("examples", []), ("networks", []), ("training", [])]),
    ("what an LLM is", [
        ("parameters", []), ("scores", []), ("decoder", [])]),
    ("tokens", [
        ("pieces, ids", []), ("byte-level", [])]),
    ("one token at a time", [
        ("one call", []), ("speed", [])]),
    ("valid JSON", [
        ("6 values", []), ("escapes", [])]),
    ("constrained decoding", [
        ("rules", [])]),
    ("research", [
        ("6 models", []), ("dead ends", [])]),
]
PREPARE_TREE: Tree = [
    ("read the command line", [
        ("functions", []), ("prompts", []), ("output", []),
        ("model", [])]),
    ("check the inputs", [
        ("functions", ["skip invalid"]), ("prompts", ["skip invalid"])]),
    ("load the model", [
        ("weights", []), ("token table", []), ("window", [])]),
    ("prepare the masks", [
        ("numbers", []), ("strings", [])]),
]


#  what the program does for each prompt (≤ 21 rows, ≤ 32 columns)
DECODE_TREE: Tree = [
    ("build the prompt", [
        ("frame", []), ("functions", []), ("request", [])]),
    ("choose the function", [
        ("one: Python", []), ("several: ☏ model", [])]),
    ("shorten the prompt", [
        ("best 2", []), ("chosen last", [])]),
    ("fill the values", [
        ("keys: Python", []), ("values: ☏ masked", [])]),
    ("check the call", [
        ("json.loads", [])]),
]
#  what the results part shows, by group (the numbers come after)
RESULTS_TREE: Tree = [
    ("validity", [
        ("valid JSON", []), ("schema", [])]),
    ("efficiency", [
        ("time", []), ("calls", []), ("tokens saved", [])]),
    ("robustness", [
        ("skipped", []), ("failed", [])]),
    ("output", [
        ("function_calls.json", []), ("errors.json", [])]),
]


#  ═══════════════════════════════════════════════════════════════════
#  LEARN: the lesson slides  (learn.py)
#  ═══════════════════════════════════════════════════════════════════

#  ─── welcome() ───
WELCOME_1 = "Welcome"

#  ─── legend() ───
LEGEND_1 = "■ Python wrote it"
LEGEND_2 = "■ the model chose it"

#  ─── machine_learning() ───
MACHINE_LEARNING_1 = "Machine learning"
MACHINE_LEARNING_2 = ("The models here are language models: the next slide "
                      "opens one.")

#  ─── _models_card() ───
MODELS_CARD_1 = "kinds of models"
MODELS_CARD_2 = "3M+"
MODELS_CARD_3 = "models on Hugging Face"
MODELS_CARD_4 = "All neural networks: same recipe, different examples."
MODELS_CARD_5 = "Qwen3 training"
MODELS_CARD_6 = "36 trillion tokens"

#  ─── llm_card() ───
LLM_CARD_1 = "size"
LLM_CARD_2 = "billion parameters: GPT-3, 2020"
LLM_CARD_3 = "our Qwen3"
LLM_CARD_4 = "why size matters"
LLM_CARD_5 = ("memory: each one is stored\ntime: twice the parameters, about "
              "twice the time per call")
LLM_CARD_6 = "0.6 billion"

#  ─── one_at_a_time() ───
ONE_AT_A_TIME_1 = "speed record"
ONE_AT_A_TIME_2 = "tokens a second"
ONE_AT_A_TIME_3 = "One token at a time"
ONE_AT_A_TIME_4 = "one token at a time"
ONE_AT_A_TIME_5 = "how an LLM writes"
ONE_AT_A_TIME_6 = ("Each token needs the ones before it: one model call per "
                   "token (autoregressive).")
ONE_AT_A_TIME_7 = "How big LLMs can be so fast?"
ONE_AT_A_TIME_8 = ("Speed depends on the hardware, accuracy on the model's "
                   "numbers: fast doesn't mean right.")
ONE_AT_A_TIME_9 = ("That's why constrained decoding is relevant: small, fast "
                   "models can still give reliable output.")
ONE_AT_A_TIME_10 = "by"
ONE_AT_A_TIME_11 = "Cerebras, 2025"
ONE_AT_A_TIME_12 = "model"
ONE_AT_A_TIME_13 = "Llama 4 Maverick"
ONE_AT_A_TIME_14 = "measured by"
ONE_AT_A_TIME_15 = "Artificial Analysis"
ONE_AT_A_TIME_16 = "our Qwen, 42 PC"
ONE_AT_A_TIME_17 = ("About 1,000 times slower: a school CPU, and the whole "
                    "text read again at every call.")
ONE_AT_A_TIME_18 = "about 2"

#  ─── tokens() ───
TOKENS_1 = "Tokens"
TOKENS_2 = "text → tokens"
TOKENS_3 = "how a model reads text"
TOKENS_4 = ("A token is a piece of text with an id from a fixed list, the "
            "vocabulary. The model only sees the ids.")

#  ─── _tokens_card() ───
TOKENS_CARD_1 = "vocabulary"
TOKENS_CARD_2 = "thousand tokens in Qwen3"
TOKENS_CARD_3 = "common word"
TOKENS_CARD_4 = "1 token"
TOKENS_CARD_5 = "rare word"
TOKENS_CARD_6 = "several"
TOKENS_CARD_7 = "a space"
TOKENS_CARD_8 = "glued on: ␣sum"
TOKENS_CARD_9 = "any text"
TOKENS_CARD_10 = "never unknown"
TOKENS_CARD_11 = "Each model has its own vocabulary, so its own ids."
TOKENS_CARD_12 = "Qwen3 learned from 119 languages and dialects."

#  ─── _json_card() ───
JSON_CARD_1 = "JSON knows"
JSON_CARD_2 = "kinds of value"
JSON_CARD_3 = "inside a string"
JSON_CARD_4 = "{\"a\": 1}"
JSON_CARD_5 = "ends the string"
JSON_CARD_6 = "starts an escape"
JSON_CARD_7 = "a quote inside"
JSON_CARD_8 = "one backslash"
JSON_CARD_9 = "a line break"

#  ─── constrained() ───
CONSTRAINED_1 = "Constrained decoding"
CONSTRAINED_2 = "in simple words"
CONSTRAINED_3 = ("Rules decide which tokens may come next. The decoder picks "
                 "only among those, so the answer always follows the format.")
CONSTRAINED_4 = "how it works"
CONSTRAINED_5 = ("No retraining: the model stays the same, only the choosing "
                 "changes.")
#  the loop, one step a line
CONSTRAINED_STEPS = [
    ("rules", "a format says what may come next"),
    ("block", "every token that breaks the rules is removed"),
    ("pick", "the best allowed token wins"),
    ("repeat", "until the answer is complete"),
]

#  ─── _constrained_card() ───
CONSTRAINED_CARD_1 = "example, not this project"
CONSTRAINED_CARD_2 = "with rules"
CONSTRAINED_CARD_3 = "by"
CONSTRAINED_CARD_4 = "OpenAI, 2024"
CONSTRAINED_CARD_5 = "test"
CONSTRAINED_CARD_6 = "complex JSON formats"
CONSTRAINED_CARD_7 = "GPT-4o, rules"
CONSTRAINED_CARD_8 = "GPT-4, no rules"
CONSTRAINED_CARD_9 = "under 40%"
CONSTRAINED_CARD_10 = ("OpenAI's own test of their Structured Outputs: "
                       "the rules took the format from a guess to a promise.")

#  ─── research() ───
RESEARCH_1 = "Performance and Accuracy Investigations"

RESEARCH_2 = ("The learning process of this project was empirical: ideas "
              "were researched, tested and analysed. Each improvement was "
              "weighed against the complexity of implementing it, and any "
              "change that was neutral, small or worse was discarded. So "
              "was any improvement that was too deterministic or too "
              "specialised.")
RESEARCH_4 = "what worked"
#  ideas that proved to help, by phase: (name, what it does, what improved)
#  from the Notion case studies (cases 1-38), plus the December decoder work
WORKED = [
    ("prompting", [
        ("chat tags", "each model gets the tags it was trained with",
         "accuracy"),
        ("tools", "each model gets the tool prompt that tested best",
         "accuracy"),
        ("signatures", "functions as signatures: 104 tokens, not 255",
         "speed"),
        ("shortlist", "values read the chosen + 2 best functions", "speed"),
    ]),
    ("decoding", [
        ("prefill", "Python writes the fixed parts, no model call", "speed"),
        ("one-way skip", "no model call when only one token fits", "speed"),
        ("mask cache", "masks keyed by shape, built once", "speed"),
        ("own token ids", "the model gets its ids back, no re-tokenizing",
         "speed"),
        ("request bias", "+2 logits bonus to tokens that copy the prompt",
         "accuracy"),
    ]),
    ("healing", [
        ("space after", "the model's glued space removed afterwards",
         "accuracy"),
        ("near copies", "a near copy gets the request's exact words",
         "accuracy"),
    ]),
]

RESEARCH_6 = "what didn't work"
#  ideas that did not help, by phase: (name, what was measured, result)
FAILED = [
    ("prompting", [
        ("Qwen <tools>", "Qwen's own format: 344 tokens, not 136", "slower"),
        ("functions JSON", "functions as JSON: 255 tokens, not 104",
         "slower"),
        ("two prompts", "the function first, values in a second prompt",
         "worse"),
        ("symbols rule", "a phrase asking for symbols: 3/6 → 1/6", "worse"),
        ("cut descriptions", "no descriptions: 11/11 → 9/11", "worse"),
        ("shortlist + cut", "shortlist with 4-word descriptions: 10/11",
         "worse"),
        ("chosen first", "the chosen function on top: 3/6 → 1/6", "worse"),
        ("more detail", "a longer, more detailed request", "worse"),
        ("no-match tool", "a function for no fit: 2/6 caught", "no gain"),
    ]),
    ("decoding", [
        ("fn_ prefill", 'Python writes "fn_": names 11/11 → 8/11', "worse"),
        ("ban space", 'no space before a string: it wrote "asterisk"',
         "worse"),
    ]),
    ("retrying", [
        ("self-check", "feedback, a judge or a review: 0/3 fixed",
         "no gain"),
    ]),
]

#  ─── _research_card() ───
RESEARCH_CARD_1 = "before the code"
RESEARCH_CARD_2 = "investigations"
RESEARCH_CARD_3 = "Measure before tuning."
RESEARCH_CARD_4 = "One change at a time."
RESEARCH_CARD_5 = "A fix can move the mistake."
RESEARCH_CARD_6 = ("Every test is written up: the question, the measure, the "
                   "result, the decision.")

#  ─── prompting() ───
PROMPTING_1 = "Prompting Engineering"
PROMPTING_2 = "goal: find the most accurate and short prompt for each model"
PROMPTING_3 = ("Each model learned its own tool format in training. Each "
               "format was tried on the failures, then kept only if it won "
               "on all the sets and stayed fast.")
PROMPTING_4 = "the prompt kept"
PROMPTING_5 = ("mine = \"Call the function that answers the request.\" "
               "+ signatures")
#  model, the prompt it gets, what the tests said
PROMPTS_KEPT = [
    ("qwen", "mine", "its <tools> format: 5 tries, none better"),
    ("smol", "mine", "its JSON format: +3 -2, 4.6x slower"),
    ("granite", "its <tools> words + signatures", "33 -> 37 of 44"),
    ("lfm", "its tool tokens + JSON functions", "24 -> 30 of 44"),
    ("olmo", "mine", "no tool format to try"),
    ("llama", "mine", "its format: -2 on the moulinette, 1.3x slower"),
]
PROMPTING_6 = "one letter can change the answer"
PROMPTING_7 = "Granite, \"How many per box?\""
#  the egg prompt, Granite's pick
EGGS = [
    ("split equaly 20 eggs in 4 boxes", "divide", True),
    ("split equally 20 eggs in 4 boxes", "subtract", False),
    ("split equally 24 eggs in 8 boxes", "divide", True),
    ("split equally 10 eggs in 2 boxes", "wrong, Qwen too", False),
]
PROMPTING_8 = ("Why: a small model gives the right function and a wrong one "
               "almost the same score. A typo or another number cuts the text "
               "into other tokens, and that is enough to tip the choice: it "
               "follows tokens, not meaning.")
PROMPTING_CARD_1 = "Fragility"
PROMPTING_CARD_2 = "letter flipped Granite"
PROMPTING_CARD_3 = "Renaming one function flipped Qwen on another prompt."
PROMPTING_CARD_4 = "The official format is not always the best."
PROMPTING_CARD_5 = "Longer prompt: slower on every request."

#  ─── llm_stage() ───
LLM_STAGE_1 = "a Large Language Model"
LLM_STAGE_2 = "predicts the next token"
LLM_STAGE_3 = ("The model only scores. Choosing is the decoding, and "
               "that is when constrained decoding happens.")


#  ─── about_card() ───
ABOUT_CARD_1 = "Models"

#  ─── _token_parts() ───
TOKEN_PARTS_1 = "byte-level"
TOKEN_PARTS_2 = ("Start from the 256 bytes, not letters: any text fits, even "
                 "an emoji or a typo.")
TOKEN_PARTS_3 = "common methods"
TOKEN_PARTS_4 = "grouping"
TOKEN_PARTS_5 = "BPE merges, learned once from lots of text"
TOKEN_PARTS_6 = ("Bytes in hex: 20 is the space, 73 the s. é is 2 bytes, C3 "
                 "A9: 1 token if the pair was common in training.")


#  ─── decode_title() ───
DECODE_TITLE_1 = "× {prompts} prompts"

#  ─── _learning_parts() ───
LEARNING_PARTS_1 = "a neural network"
LEARNING_PARTS_2 = "training"
LEARNING_PARTS_3 = "how the numbers get set"
LEARNING_PARTS_4 = "why it costs so much"

#  ─── valid_json() ───
VALID_JSON_1 = "what is JSON"

#  ─── _json_groups() ───
JSON_GROUPS_1 = "allowed"
JSON_GROUPS_2 = "json.loads accepts it"
JSON_GROUPS_3 = "not allowed"
JSON_GROUPS_4 = "json.loads refuses it"

#  ─── fixed texts ───
#  the 3 parts every model here has, in a token's order
LLM_INSIDE = [
    ("embedding", "the id picks the token's starting vector"),
    ("layers", "move each vector by the words around it"),
    ("output", "the last vector gives a score to every token"),
]
#  ways a decoder can pick: ours, then the others
PICK_WAYS = [
    ("ours", "greedy: the highest score, same input, same output"),
    ("others", "sampling, temperature, top-k, nucleus, beam search"),
]
#  what an LLM does, step by step: word, its line, its colour
#  the 2 steps with a list under them (the model's parts, the ways to pick)
STEP_MODEL = "the model"
STEP_PICK = "pick"
LLM_STEPS = [
    ("text", "the input in human language", TEXT),
    ("tokens", "the text cut into pieces, each one an id", GREY),
    (STEP_MODEL, "parameters: numbers learned in training", MODEL),
    ("scores", "one score (logit) for every token in its vocabulary", MODEL),
    (STEP_PICK, "the decoder chooses one token", PY),
    ("repeat", "add the token to the text, call the model again", PY),
]
#  per act: its title in block letters, its one line, its side box
ACTS: dict[str, tuple[list[str], str, Tree]] = {
    "LEARN": (TITLES["LEARN"],
              "machine learning, LLMs, JSON, constrained decoding",
              LEARN_TREE),
    "START": (TITLES["START"],
              "read the inputs, load the model, prepare the masks",
              PREPARE_TREE),
    "DECODE": (TITLES["DECODE"], "a LOOP to solve each prompt", DECODE_TREE),
    "RESULTS": (TITLES["RESULTS"],
                "time the run, count the calls, write the output",
                RESULTS_TREE),
}

#  ─── act_title() ───
ACT_TITLE_1 = "Part {0} of {1}"

#  ─── llm_intro() ───
LLM_INTRO_1 = "What is an LLM"


#  ═══════════════════════════════════════════════════════════════════
#  START: inputs, model, masks  (prepare.py)
#  ═══════════════════════════════════════════════════════════════════

#  ─── input_totals() ───
INPUT_TOTALS_1 = "input file"
INPUT_TOTALS_2 = "loaded {kind}s"
INPUT_TOTALS_3 = "skipped {kind}s"
INPUT_TOTALS_4 = "File loaded "

#  ─── model_card() ───
MODEL_CARD_1 = "tokens in its vocabulary"
MODEL_CARD_2 = "✓ chosen model"
MODEL_CARD_3 = "not loaded"

#  ─── masks() ───
MASKS_1 = "Masks"

#  ─── mask_card() ───
MASK_CARD_1 = "allowed of {0:,}"
MASK_CARD_2 = "banned, for example"
#  tokens a string mask really bans (checked on Qwen3's vocabulary)
MASK_BANNED = [
    ("\\n  \\t", "raw control characters"),
    ('">  ")  ":', "the end quote, then a wrong mark"),
    ('""', "closes, then opens again"),
]
MASK_CARD_3 = "rule"
MASK_CARD_4 = "shape"
MASK_CARD_5 = "masked"
MASK_CARD_6 = "tokens it allows"

#  ─── strings() ───
STRINGS_1 = "Strings: the request bias"
STRINGS_2 = "the request bias"
STRINGS_3 = "a push toward the request's own words"
STRINGS_4 = "request  "
STRINGS_5 = "its pieces"
STRINGS_6 = "from a word's start to a word's end"

#  ─── strings_card() ───
STRINGS_CARD_1 = "strings"
STRINGS_CARD_2 = "rules"

#  ─── string_next() ───
STRING_NEXT_1 = "\ntheir first tokens: pushed"
STRING_NEXT_2 = "nothing to compare yet"

#  ─── string_result() ───
STRING_RESULT_1 = "result   "
STRING_RESULT_2 = "   {0} model calls"

#  ─── prompt_rows() ───
PROMPT_ROWS_1 = "prompt"

#  ─── cache_stage() ───
CACHE_STAGE_1 = "special tokens"

#  ─── masks_stage() ───
MASKS_STAGE_1 = "masked_table"
MASKS_STAGE_2 = "shape → the tokens allowed"
MASKS_STAGE_3 = ("Masks are for the values only: numbers and strings. Names "
                 "and true/false are a choice, not a mask.")
MASKS_STAGE_4 = ("The shape is what the model wrote of this value so far. "
                 "Before it, the prompt and Python's JSON (… \"a\": ) never "
                 "change: '' = the value's first token.")
MASKS_STAGE_5 = "digits fold into one 9: ' 26' and ' 345' share ' 9'"

#  ─── function_rows() ───
FUNCTION_ROWS_1 = "function"

#  ─── chip_lines() ───
CHIP_LINES_1 = " {count} byte pieces → "


#  ─── fixed texts ───
#  every step of a string, in order: always in view in the box
STRING_RULES = [("the first token", "the model alone: no push"),
                ("every next token", "a push if it copies"),
                ("after the string", "healing: slips fixed")]
EXAMPLES = ['{"name": "fn_greet", "parameters": {"name": "shrek"}}', "🦖!"]

#  ─── inputs() ───
INPUTS_1 = "Input functions"
INPUTS_2 = "Input prompts"

#  ─── cache() ───
CACHE_1 = "Small LLMs"

#  ─── model_facts() ───
MODEL_FACTS_1 = "{0:,.0f} M"
MODEL_FACTS_2 = "{0:,} tokens"

#  ─── model_list() ───


#  ─── string_steps() ───


#  ═══════════════════════════════════════════════════════════════════
#  DECODE: the prompt slides  (decode.py)
#  ═══════════════════════════════════════════════════════════════════

#  ─── choice() ───
CHOICE_1 = "⏎ next prompt"
CHOICE_2 = "      r jump to the results"
CHOICE_3 = "⏎ results"

#  ─── token_card() ───
TOKEN_CARD_1 = "token id"
TOKEN_CARD_2 = "tokens per part"
TOKEN_CARD_3 = "{0} of {1}"

#  ─── kept_line() ───
KEPT_LINE_1 = "kept      "
KEPT_LINE_2 = "  chosen, last"

#  ─── shortlist_card() ───
SHORTLIST_CARD_1 = "functions"
SHORTLIST_CARD_2 = "tokens"
SHORTLIST_CARD_3 = ("The chosen function goes last, right before the "
                    "request: never worse in any test, worse at the top.")
SHORTLIST_CARD_4 = "Every value call reads this shorter prompt."
SHORTLIST_CARD_5 = "shortlist"
SHORTLIST_CARD_6 = "prompt tokens"

#  ─── fixed texts ───
FREE = ("0 model calls", "no mask needed")
#  the 2 lines over the top 3 of a model call, and of a free step
LOGITS = ("the best allowed logits:", "the highest wins (argmax)")
PART_NAME = {"frame": "chat frame", "system": "instruction",
             "functions": "functions", "user": "request",
             "prefill": "prefill"}
#  one colour and one name per prompt part (only the prompt slides)
PART_STYLE = {"frame": GREY, "system": "#c3a6ff", "functions": "#56d6c2",
              "user": "bold #ff8fb1", "prefill": TEXT}

#  ─── prompt_tokens() ───
PROMPT_TOKENS_1 = "Prompt: choose function"

#  ─── fill_prompt() ───
FILL_PROMPT_1 = "Prompt: fill values"

#  ─── tokens_stage() ───


#  ─── short_text() ───
SHORT_TEXT_1 = "\", \"parameters\": {"

#  ─── name_steps() ───
NAME_STEPS_1 = "{\"name\": \""


#  ═══════════════════════════════════════════════════════════════════
#  DECODE: choosing the function  (choice.py)
#  ═══════════════════════════════════════════════════════════════════

#  ─── choice_stage() ───
CHOICE_STAGE_1 = "answer   "

#  ─── cost_line() ───
COST_LINE_1 = "cost     "
COST_LINE_2 = "{calls} model call"
COST_LINE_3 = "{0} free steps"

#  ─── start_card() ───
START_CARD_1 = "the choice"
START_CARD_2 = "function names"
START_CARD_3 = "{count} options, each cut into tokens"
START_CARD_4 = "they all start with {0}:"
START_CARD_5 = "Python writes it, no model call"
START_CARD_6 = "then, token by token:"
START_CARD_7 = "one option left → Python writes"
START_CARD_8 = "several → ☏ the model decides"

#  ─── call_card_name() ───
CALL_CARD_NAME_1 = "☏ model call · step {0}"
CALL_CARD_NAME_2 = "tokens allowed"
CALL_CARD_NAME_3 = "the model, unconstrained"
CALL_CARD_NAME_4 = "our {0} options"
CALL_CARD_NAME_5 = "max over {0} of {1:,} logits"
CALL_CARD_NAME_6 = "picks {0}"

#  ─── free_card() ───
FREE_CARD_1 = "Python step {0}"
FREE_CARD_2 = "model calls"
FREE_CARD_3 = "one option left here"
FREE_CARD_4 = "Python writes {0}"
FREE_CARD_5 = "no model call, no logits"

#  ─── won_card() ───
WON_CARD_1 = "function chosen in"
WON_CARD_2 = "seconds"

#  ─── function_choice() ───
FUNCTION_CHOICE_1 = "Function choice"

#  ─── option_line() ───


#  ─── option_cell() ───


#  ═══════════════════════════════════════════════════════════════════
#  DECODE: filling the values  (values.py)
#  ═══════════════════════════════════════════════════════════════════

#  ─── values_stage() ───
VALUES_STAGE_1 = "tokens per value"

#  ─── answer_line() ───
ANSWER_LINE_1 = " dropped"

#  ─── call_card() ───
CALL_CARD_1 = "{0:,} of {1:,}"
CALL_CARD_2 = "☏ call {0} · {1}"
CALL_CARD_3 = "logit of {0}"
CALL_CARD_4 = "2 options: one model call"
CALL_CARD_5 = "☏ choose · {0}"
CALL_CARD_6 = "true, false"
CALL_CARD_7 = "none: a choose"

#  ─── values() ───
VALUES_1 = "Values fill"
VALUES_2 = "\", \"parameters\": {"

#  ─── value_pictures() ───
VALUE_PICTURES_1 = "Python writes {0}:"

#  ─── heal_picture() ───
HEAL_PICTURE_1 = "a slip of the request's text: Python heals it to {0}"

#  ─── fix_picture() ───
FIX_PICTURE_1 = "Python writes .0 → {0}"

#  ─── chip_style() ───


#  ─── note() ───
NOTE_1 = "the mask sets −∞ on every"
NOTE_2 = "token the rule forbids"
NOTE_3 = "{bias}: the request's token beat"
NOTE_4 = "the model's own {0} {1:.2f}"
NOTE_5 = "{bias}: it copies the request"
NOTE_6 = "(the model's own pick anyway)"
NOTE_7 = "{0} kept, Python closes it"
NOTE_8 = "dropped, Python closes it"
NOTE_9 = "{0} closes {1}:"

#  ─── python_card() ───
PYTHON_CARD_1 = "only a model call needs a mask:"
PYTHON_CARD_2 = "Python knows this part"
PYTHON_CARD_3 = "Python step"
PYTHON_CARD_4 = "model calls"
PYTHON_CARD_5 = "no choice to make"

#  ─── done_card() ───
DONE_CARD_1 = "values filled in"


#  ═══════════════════════════════════════════════════════════════════
#  RESULTS: the run, compare, finale  (results.py)
#  ═══════════════════════════════════════════════════════════════════

#  ─── benchmarks() ───
BENCHMARKS_1 = "per prompt"
BENCHMARKS_2 = "{0:.1f} s"
BENCHMARKS_3 = "Benchmarks"
BENCHMARKS_4 = "all {0} prompts"

#  ─── compare() ───
COMPARE_1 = "all solved"
COMPARE_2 = "of {0} models"
COMPARE_3 = "Compare models"
COMPARE_4 = "none"

#  ─── compare_cell() ───
COMPARE_CELL_1 = "{mark} {0:.0f}s"

#  ─── compare_card() ───
COMPARE_CARD_1 = "prompt {0}"
COMPARE_CARD_2 = "of {0} models gave a valid call"
COMPARE_CARD_3 = "✘ failed"
COMPARE_CARD_4 = "not run"

#  ─── model_card() ───
MODEL_CARD_4 = "prompts solved"
MODEL_CARD_5 = "valid calls"

#  ─── thinking() ───
THINKING_1 = "right with thinking"
THINKING_2 = "Thinking first"
THINKING_3 = ("Better answers, but far past the subject's {LIMIT} s: "
              "thinking stays out of the program.")
THINKING_4 = "{0} in {plain:.0f} s"
THINKING_5 = "{0} in {think:.0f} s"

#  ─── thinking_stage() ───
THINKING_STAGE_1 = ("Qwen can think before it answers. Here it writes its "
                    "reasoning first (up to 512 tokens), then the masks "
                    "write the call as usual.")
THINKING_STAGE_2 = "{0:.0f} s"
THINKING_STAGE_3 = "right answers"
THINKING_STAGE_4 = "thinking first"
THINKING_STAGE_5 = "{0} · {1} set"

#  ─── thought_card() ───
THOUGHT_CARD_1 = "seconds with thinking"
THOUGHT_CARD_2 = "its thinking"

#  ─── output_calls() ───
OUTPUT_CALLS_1 = "valid JSON"
OUTPUT_CALLS_2 = "checked"
OUTPUT_CALLS_3 = "every call passed json.loads and check_call"
OUTPUT_CALLS_4 = "calls written"
OUTPUT_CALLS_5 = "Output: function calls"

#  ─── output_errors() ───
OUTPUT_ERRORS_1 = "skipped entries never stop the run: the other prompts go on"
OUTPUT_ERRORS_2 = "errors.json"
OUTPUT_ERRORS_3 = "problems listed"
OUTPUT_ERRORS_4 = "Output: error report"

#  ─── finale() ───
FINALE_1 = "Time"
FINALE_2 = "under the limit"
FINALE_3 = "seconds to spare"
FINALE_4 = "over the limit"
FINALE_5 = "seconds too many"
FINALE_6 = "seconds, the whole run · limit {LIMIT}s"
FINALE_7 = "the real run"
FINALE_8 = "performance improvements"
FINALE_9 = "measured in this run, or in the docs"

#  ─── run_tests() ───
RUN_TESTS_1 = "your turn"
RUN_TESTS_2 = "sets to run"
RUN_TESTS_3 = "Run the tests"
RUN_TESTS_4 = ("This show replayed what the code did: valid JSON, fits the "
               "schema, the error report. It did not check whether the "
               "answers are right.")
RUN_TESTS_5 = "For accuracy, please run the tests!"
RUN_TESTS_6 = "then make show-tests: the results as slides"
RUN_TESTS_7 = "make test CASES=all MODEL=all"
RUN_TESTS_8 = "then make show-tests"

#  ─── compare_stage() ───
COMPARE_STAGE_1 = "valid"
COMPARE_STAGE_2 = "compare models"
COMPARE_STAGE_3 = "make run MODEL=all"
COMPARE_STAGE_4 = "{0:.0f}s"

#  ─── compare_legend() ───
COMPARE_LEGEND_1 = "12s: the seconds that prompt took"
COMPARE_LEGEND_2 = "valid JSON, the answer most models agree on"
COMPARE_LEGEND_3 = "flagged: valid JSON, but another answer, or no agreement"
COMPARE_LEGEND_4 = "invalid: no valid JSON call"

#  ─── cat_lines() ───
CAT_LINES_1 = "$ cat {path}"

#  ─── benchmarks.stage() ───
STAGE_5 = "total"
STAGE_6 = "{seconds:.1f} s"
STAGE_7 = "this run"

#  ─── prompt_card() ───
PROMPT_CARD_1 = "☏ calls"
PROMPT_CARD_2 = "answer"
PROMPT_CARD_3 = "prompt {0}"

#  ─── fixed texts ───
#  each command to type, and what it will measure
TEST_COMMANDS = [
    ("make test CASES=errors", "17 broken inputs: a message, never a crash"),
    ("make test CASES=subject", "the subject's 11 prompts: right answers"),
    ("make test CASES=moulinette", "the private set, strict types"),
    ("make test CASES=peers", "6 functions I did not design"),
    ("make test CASES=hard", "11 tricky prompts, per category"),
    ("make test UNCONSTRAINED=true", "the same, with and without "
     "constraints"),
]

#  ─── improvements() ───
IMPROVEMENTS_1 = "Python writes"
IMPROVEMENTS_2 = "braces, keys, quotes: no model call"
IMPROVEMENTS_3 = "names by choice"
IMPROVEMENTS_4 = "{names} model calls for {0} names, {free} steps free"
IMPROVEMENTS_5 = "true or false: one choice, never a typo"
IMPROVEMENTS_6 = "−{0:.0%} prompt tokens on every value call"
IMPROVEMENTS_7 = "masks cached"
IMPROVEMENTS_8 = "{reused} of {calls} masks reused"
IMPROVEMENTS_9 = "numpy masks"
IMPROVEMENTS_10 = "one array step sets −∞, no loop per call"
IMPROVEMENTS_11 = "token table"
IMPROVEMENTS_12 = "ids → text read once, at load"
IMPROVEMENTS_13 = "one load"
IMPROVEMENTS_14 = "the model loads once for every prompt"
IMPROVEMENTS_15 = "stop early"
IMPROVEMENTS_16 = "{closers} closing tokens dropped"
IMPROVEMENTS_17 = "compact list"
IMPROVEMENTS_18 = "signatures, not JSON: 344 → 136 tokens"
IMPROVEMENTS_19 = "thinking off"
IMPROVEMENTS_20 = "an empty <think>: it answers at once"
IMPROVEMENTS_21 = "value caps"
IMPROVEMENTS_22 = "a loop stops at the cap, the run goes on"


#  ═══════════════════════════════════════════════════════════════════
#  TESTS and UNHINGED: the slides  (tests.py)
#  ═══════════════════════════════════════════════════════════════════

#  ─── opening() ───
OPENING_1 = ("These tests ran on {when}. The show reads "
             "the saved results.json.")
OPENING_2 = ""
OPENING_3 = "About the test run"
OPENING_4 = "This show the test:"
OPENING_5 = "The tests runs:"
OPENING_6 = "a run tests one model in one mode"

#  ─── _mode_line() ───
MODE_LINE_1 = "  sets: {0}"
MODE_LINE_2 = "with the masks"
MODE_LINE_3 = "without the masks"
MODE_LINE_4 = " (stopped)"

#  ─── _opening_card() ───
OPENING_CARD_1 = "replayed run"
OPENING_CARD_2 = "model tested"
OPENING_CARD_3 = "models tested"
OPENING_CARD_4 = "machine"
OPENING_CARD_5 = "ran on"
OPENING_CARD_6 = "whole run"

#  ─── the_sets() ───
THE_SETS_1 = "The test sets"
THE_SETS_2 = "{0} sets of tests"
THE_SETS_3 = "in the order they ran"
THE_SETS_4 = "in the tables"

#  ─── _marks_legend() ───
MARKS_LEGEND_1 = " right answer      "
MARKS_LEGEND_2 = " wrong answer, or none      "
MARKS_LEGEND_3 = " not run"

#  ─── _target_card() ───
TARGET_CARD_1 = "the target"
TARGET_CARD_2 = "percent right, each set"
TARGET_CARD_3 = "each set in under 5 minutes"
TARGET_CARD_4 = "errors: every case handled"

#  ─── strengths() ───
STRENGTHS_1 = "Best at"
STRENGTHS_2 = "what each model is best at"
STRENGTHS_3 = "computed from the categories"
STRENGTHS_4 = ("Each area is won by the model with the most right answers "
               "there, if at most two share the top.")

#  ─── _strengths_card() ───
STRENGTHS_CARD_1 = "speed"
STRENGTHS_CARD_2 = "{0}, {seconds:.0f} s a prompt"
STRENGTHS_CARD_3 = "areas won"
STRENGTHS_CARD_4 = "of {0} areas"
STRENGTHS_CARD_5 = "a tie"

#  ─── takeaways() ───
TAKEAWAYS_1 = "What the run shows"
TAKEAWAYS_2 = "what the run shows"
TAKEAWAYS_3 = "computed from results.json"

#  ─── _errors_line() ───
ERRORS_LINE_1 = ("Broken inputs: not every run handled all {size}. Handled "
                 "out of {size}: {0}.")
ERRORS_LINE_2 = ("Broken inputs: every run handled all {size}. Always a "
                 "clear message, never a crash.")

#  ─── _best_line() ───
BEST_LINE_1 = ("Best runs, a tie: {0}. Each reached the target in {good} of "
               "{done} sets.")
BEST_LINE_2 = "Best run: {0}. It reached the target in {good} of {done} sets."

#  ─── _fastest_line() ───
FASTEST_LINE_1 = "Fastest: {0}, {1} per prompt."

#  ─── _gap_line() ───
GAP_LINE_1 = ("The runs differ most in {0}: from {1} {2}/{total} to {3} "
              "{4}/{total}.")
GAP_LINE_2 = "Every run got the same score in every set."

#  ─── _best_card() ───
BEST_CARD_1 = "of {done} {0} at the target"

#  ─── test_title() ───
TEST_TITLE_1 = "TEST"
TEST_TITLE_2 = "Unhinged"
TEST_TITLE_3 = "comparing models with and without contraining decoding"
TEST_TITLE_4 = "with and without the masks"
TEST_TITLE_5 = "a replay of make test"

#  ─── _strength_row() ───
STRENGTH_ROW_1 = "best at: "
STRENGTH_ROW_2 = "closest to the top: "

#  ─── _format_line() ───
FORMAT_LINE_1 = ("{side} the masks: every answer was valid JSON, with the "
                 "right keys and types.")
FORMAT_LINE_2 = "{side} the masks: the format broke in {0} of "
FORMAT_LINE_3 = "With"
FORMAT_LINE_4 = "Without"
FORMAT_LINE_5 = " Broken: {0}."

#  ─── fixed texts ───
#  each area's (set, category) pairs to count (None for the whole set)
AREAS: dict[str, list[tuple[str, str | None]]] = {
    "the subject's prompts": [("subject", None)],
    "the moulinette's prompts": [("moulinette", None)],
    "look-alike names": [("peers", "look-alike names")],
    "many parameters": [("peers", "many parameters")],
    "reminders, smart home": [("peers", "minutes or days")],
    "simple arithmetic": [("hard", "word order"), ("hard", "number formats"),
                          ("hard", "plain words")],
    "strings and text": [("hard", "strings"), ("hard", "counting"),
                         ("hard", "regex")],
}

#  ─── _closest() ───
CLOSEST_1 = "{area} {0} (best {1})"

#  ─── set_slide() ───
SET_SLIDE_1 = "Set {0} of {1}"
SET_SLIDE_2 = "broken input"

#  ─── _set_line() ───
SET_LINE_1 = "broken inputs"

#  ─── _conclusion() ───
CONCLUSION_1 = "The format broke even with the masks."
CONCLUSION_2 = "In this run, {0} did best."
CONCLUSION_3 = "The masks guarantee the format."
CONCLUSION_4 = "The model decides the answer."
CONCLUSION_5 = "In this run, {0} did best."

#  ─── _slides_tree() ───
SLIDES_TREE_1 = "the run"
SLIDES_TREE_2 = "the sets"
SLIDES_TREE_3 = "every run, every set"
SLIDES_TREE_4 = "one slide per set"
SLIDES_TREE_5 = "best at"
SLIDES_TREE_6 = "what the run shows"

#  ─── _masks_tree() ───
MASKS_TREE_1 = "info about the test run"
MASKS_TREE_2 = "valid JSON"
MASKS_TREE_3 = "valid answers"

#  ─── load() ───
LOAD_1 = "no runs in it: the test stopped before any set"

#  ─── main() ───
MAIN_1 = "no test run yet: run make test first, then make show-tests"
MAIN_2 = ("no run without the masks yet: make test UNCONSTRAINED=true "
          "CASES=\"subject moulinette\" first")
MAIN_3 = ("no test results in {folder}: run make test first, then make "
          "show-tests")
MAIN_4 = "error: {folder}: {error}"


#  ═══════════════════════════════════════════════════════════════════
#  TESTS and UNHINGED: the tables and bars  (testtables.py)
#  ═══════════════════════════════════════════════════════════════════

#  ─── masks_add() ───
MASKS_ADD_1 = "Valid answers"

#  ─── valid_calls() ───
VALID_CALLS_1 = "Valid JSON"

#  ─── grid() ───
GRID_1 = "Right answers per set"

#  ─── Grid._key() ───
KEY_1 = "green"
KEY_2 = ": 90% or more    "
KEY_3 = "red"
KEY_4 = ": under 50%    "
KEY_5 = ": not run"
KEY_6 = "white"
KEY_7 = ": 50% or more    "

#  ─── Grid.row_card() ───
ROW_CARD_1 = "of {0} {1} at the target"
ROW_CARD_9 = "not run: "

#  ─── Grid._sets_table() ───
SETS_TABLE_1 = "right"
SETS_TABLE_2 = "time"

#  ─── SetTable._heading() ───
HEADING_1 = "{0} {1}s   "
HEADING_2 = " right  "
HEADING_3 = " wrong"
HEADING_4 = "   dim: not scored"

#  ─── SetTable._set_card() ───
SET_CARD_1 = "{0} set"
SET_CARD_2 = "time per run"
SET_CARD_3 = ", {0} not scored"

#  ─── SetTable.row_card() ───
ROW_CARD_2 = "{0} · {1} {2} of {3}"
ROW_CARD_3 = "of {0} {1} right"
ROW_CARD_7 = "what the program said"
ROW_CARD_8 = "each run's answer"

#  ─── MasksAdd._model_lines() ───
MODEL_LINES_1 = "  {mine}/{size}  with the masks"
MODEL_LINES_2 = "  {alone}/{size}  without"

#  ─── MasksAdd.row_card() ───
#  under the big accuracy with the masks ("95%")
PERCENT_UP = "{0}x better with the masks"
PERCENT_FROM_0 = "from none right without the masks"
#  the box's heading over its 2 tables (counts, then percents, red < 50%)
ACCURACY = "accuracy"
VALID_OUTPUTS = "valid JSON"
ACCURACY_TOTAL = "total"
#  under the Valid answers bars: every model, every set, with the masks
ACCURACY_END = "With the masks: overall accuracy on all tests was {share}%."
ROW_CARD_5 = "with"
ROW_CARD_6 = "without"

#  ─── Grid.stage() ───
STAGE_1 = "run"
STAGE_3 = "right answers per set"
STAGE_4 = "↑↓ one run at a time in the box"

#  ─── SetTable._explain() ───
EXPLAIN_1 = "\nThe {0} runs without the masks are on the slide Valid answers."

#  ─── MasksAdd.stage() ───
STAGE_2 = "same model, same prompts"

#  ─── ValidCalls._end() ───
END_1 = "With the masks: {share}% valid JSON on {which}."
END_2 = "all models"
END_3 = "the models"

#  ─── SetTable._add_page() ───
ADD_PAGE_1 = "{0:{indent}}{above} more above"
ADD_PAGE_2 = "{0:{indent}}{below} more below"

#  ─── SetTable._answers() ───
ANSWERS_1 = "{left} more {0}, see the table"

#  ─── SetTable._about() ───
ABOUT_1 = "tests: {0}"
ABOUT_2 = "expected"

#  ─── MasksAdd() ───
MASKSADD_2 = ("A valid answer is the right function and the right values. "
              "Each test set of prompts and functions list had an expected "
              "answer set.")
MASKSADD_3 = "valid answers"

#  ─── ValidCalls() ───
VALIDCALLS_2 = ("Valid JSON a program can use: it parses and names a real "
                "function. Being valid format does not mean being the right "
                "answer.")
VALIDCALLS_3 = "valid JSON"

#  ─── SetTable._target() ───
TARGET_1 = "target: {0} of {scored} right, under 5 min"
TARGET_2 = "target: all {scored} handled"


#  ─── Grid._why() ───
WHY_1 = "errors (it runs only with the masks)"

#  ─── SetTable._shown() ───
SHOWN_1 = "not reached"
SHOWN_2 = "no message"


#  ═══════════════════════════════════════════════════════════════════
#  TESTS and UNHINGED: set texts, title  (testdata.py)
#  ═══════════════════════════════════════════════════════════════════

#  ─── header_lines() ───
HEADER_LINES_1 = "no masks"
HEADER_LINES_2 = "stopped"

#  ─── fixed texts ───
#  the word: the door off its hinges, then the slang sense
UNHINGED_MEANS = "unhinged: unbalanced, unrestrained, wild, insane"
#  per set: what it proves (one line), then what it checks and why
SET_TEXTS = {
    "errors": ("a clear message, never a crash",
               "Each case breaks one input on purpose: a missing file, bad "
               "JSON, an empty list, an unknown option. The program must "
               "stop with a clear message. It must never crash."),
    "subject": ("the subject's own example prompts",
                "The example prompts of the subject: the evaluation starts "
                "with them."),
    "moulinette": ("the moulinette's private set",
                   "The moulinette's prompts, on functions the subject "
                   "does not show. The types are strict: a number must be "
                   "a float (2.0), an integer an int (2)."),
    "peers": ("functions in other naming styles",
              "Functions in other styles: other parameter names, up to "
              "5 parameters, a name inside another name. The program "
              "must not depend on its own examples."),
    "hard": ("everyday wording, tricky values",
             "Everyday wording with tricky values: \"take 17 from 90\", "
             "1,000, \"half of\", apostrophes, emoji, text patterns."),
}

#  ─── clock() ───
CLOCK_1 = "{hours}h {minutes:02d}m"
CLOCK_2 = "{minutes}m {rest:02d}s"

#  ─── mode_text() ───
MODE_TEXT_1 = "with the masks"
MODE_TEXT_2 = "without the masks"
MODE_TEXT_3 = ", stopped before the end"

#  ─── call_text() ───
CALL_TEXT_1 = "no call"

#  ─── answer_text() ───
ANSWER_TEXT_1 = "the expected call"
ANSWER_TEXT_2 = "other values: "

#  ─── and_list() ───
AND_LIST_1 = " and "

#  ─── table headers and counted labels ───
BEST_RUN = "best run"
MODEL_CALL = "☏ model call"
MATCHING_HEADER = "the matching pieces go on with"
THINKING_HEADER = "time thinking"
