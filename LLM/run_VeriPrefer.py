import argparse
from datetime import datetime
import torch
from pathlib import Path
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

MAX_NEW_TOKENS = 256


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate one VeriPrefer response for one prompt template."
    )
    parser.add_argument(
        "--prompt",
        required=True,
        help="Name of one .txt prompt file directly under LLM/prompts/",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Directory for this run's response (defaults to a timestamped directory).",
    )
    return parser.parse_args()


def read_context_file(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        if path.suffix.lower() == ".vhd":
            return path.read_text(encoding="iso-8859-1")
        raise UnicodeError(f"Context file is not valid UTF-8: {path}") from error


def context_file_priority(path: Path, context_dir: Path) -> tuple[int, str]:
    relative_path = path.relative_to(context_dir).as_posix()
    if relative_path == "chi_prompt.txt":
        priority = 0
    elif relative_path == "SECURITY_CONTRACT.md":
        priority = 1
    elif relative_path == "README.md":
        priority = 2
    elif relative_path == "source/chi_pre_agema.v":
        priority = 3
    elif relative_path.startswith("modules/GHPC/verilog/"):
        priority = 4
    elif relative_path.startswith("modules/GHPC/vhdl/"):
        priority = 5
    elif relative_path == "tests/tb_LUT3_GHPC.v":
        priority = 6
    elif relative_path == "netlists/chi_xilinx_netlist_GHPC__d1.v":
        priority = 7
    elif relative_path == "Library.txt":
        priority = 8
    elif relative_path.startswith("baseline/GHPC/"):
        priority = 9
    elif relative_path == "tb_chi_preAGEMA.sv":
        priority = 10
    else:
        priority = 11
    return priority, relative_path


args = parse_args()
script_dir = Path(__file__).resolve().parent
context_dir = script_dir / "context"
prompt_dir = script_dir / "prompts"

# model id from Hugging Face
model_id = "LLM-EDA/VeriPrefer-Qwen2.5-Coder-7B"

if not context_dir.is_dir():
    raise FileNotFoundError(f"Context directory does not exist: {context_dir}")
if not prompt_dir.is_dir():
    raise FileNotFoundError(f"Prompt directory does not exist: {prompt_dir}")

prompt_name = Path(args.prompt)
if prompt_name.name != args.prompt or prompt_name.suffix.lower() != ".txt":
    raise ValueError("--prompt must be a .txt filename directly under LLM/prompts/")
prompt_file = prompt_dir / prompt_name
if not prompt_file.is_file():
    raise FileNotFoundError(f"Prompt file does not exist: {prompt_file}")

context_files = sorted(path for path in context_dir.rglob("*") if path.is_file())
if not context_files:
    raise FileNotFoundError(f"No context files found under: {context_dir}")

context = "\n\n".join(
    f"--- {path.relative_to(context_dir).as_posix()} ---\n{read_context_file(path)}"
    for path in sorted(
        context_files,
        key=lambda path: context_file_priority(path, context_dir),
    )
)

if args.output_dir is None:
    run_timestamp = datetime.now().strftime("%Y%m%dT%H%M%S_%f")
    output_dir = (
        script_dir
        / "model_outputs"
        / prompt_file.stem
        / run_timestamp
    )
else:
    output_dir = args.output_dir.resolve()
output_dir.mkdir(parents=True, exist_ok=True)

tokenizer = AutoTokenizer.from_pretrained(model_id)

bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_compute_dtype=torch.bfloat16,
    bnb_4bit_quant_type="nf4"
)

model = AutoModelForCausalLM.from_pretrained(
    model_id,
    quantization_config=bnb_config,
    device_map="auto"
)

prompt = read_context_file(prompt_file)
user_content = (
    "Use the complete project context below together with this task prompt.\n\n"
    f"PROJECT CONTEXT\n{context}\n\n"
    f"TASK PROMPT ({prompt_file.name})\n{prompt}"
)
messages = [
    {"role": "system", "content": "You are a helpful Verilog hardware design assistant."},
    {"role": "user", "content": user_content}
]

text = tokenizer.apply_chat_template(
    messages,
    tokenize=False,
    add_generation_prompt=True
)

model_inputs = tokenizer([text], return_tensors="pt")
print(
    f"{prompt_file.name}: full context prompt contains "
    f"{model_inputs.input_ids.shape[1]} tokens.",
    flush=True,
)
model_inputs = model_inputs.to(model.device)

generated_ids = model.generate(
    **model_inputs,
    max_new_tokens=MAX_NEW_TOKENS
)

generated_ids = [
    output_ids[len(input_ids):]
    for input_ids, output_ids in zip(model_inputs.input_ids, generated_ids)
]
response = tokenizer.batch_decode(generated_ids, skip_special_tokens=True)[0]

output_file = output_dir / "response.txt"
output_file.write_text(response, encoding="utf-8")
print(f"Generated response stored in {output_file}", flush=True)

