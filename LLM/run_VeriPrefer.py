import torch
from pathlib import Path
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

MAX_NEW_TOKENS = 256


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


#context directory
context_dir =  "context"

#model id from huggingface
model_id = "LLM-EDA/VeriPrefer-Qwen2.5-14B"

#Config
tokenizer = AutoTokenizer.from_pretrained(model_id)

bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_compute_dtype=torch.bfloat16,
    bnb_4bit_quant_type="nf4"
)

# Read all context files in a stable order.
context_dir = Path(__file__).resolve().parent / context_dir
if not context_dir.is_dir():
    raise FileNotFoundError(f"Context directory does not exist: {context_dir}")

context_files = sorted(path for path in context_dir.rglob("*") if path.is_file())
if not context_files:
    raise FileNotFoundError(f"No context files found under: {context_dir}")

prompt = "\n\n".join(
    f"--- {path.relative_to(context_dir).as_posix()} ---\n{read_context_file(path)}"
    for path in sorted(
        context_files,
        key=lambda path: context_file_priority(path, context_dir),
    )
)

messages = [
    {"role": "system", "content": "You are a helpful Verilog hardware design assistant."},
    {"role": "user", "content": prompt}
]

text = tokenizer.apply_chat_template(
    messages,
    tokenize=False,
    add_generation_prompt=True
)

model_inputs = tokenizer([text], return_tensors="pt")
print(f"Full context prompt contains {model_inputs.input_ids.shape[1]} tokens.")

model = AutoModelForCausalLM.from_pretrained(
    model_id,
    quantization_config=bnb_config,
    device_map="auto"
)
model_inputs = model_inputs.to(model.device)

#Generate the result
generated_ids = model.generate(
    **model_inputs,
    max_new_tokens=MAX_NEW_TOKENS
)

# Trim the input prompt tokens from the output
generated_ids = [
    output_ids[len(input_ids):] for input_ids, output_ids in zip(model_inputs.input_ids, generated_ids)
]

response = tokenizer.batch_decode(generated_ids, skip_special_tokens=True)[0]
print("Generated response, stored in model_output.txt:", response)
Path("./model_output.txt").write_text(response, encoding="utf-8")

