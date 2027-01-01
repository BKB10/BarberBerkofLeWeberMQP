import argparse
from datetime import datetime
import re
import torch
from pathlib import Path
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

MAX_CONTEXT_TOKENS = 32768
RTL_PLACEHOLDER = "{{PASTE_YOUR_KECCAK_CHI_RTL}}"
SOURCE_RTL_FILE = "source/chi_pre_agema.v"

PROMPT_MAX_NEW_TOKENS = {
    "01_rtl_generate_hygiene.txt": 1600,
    "02_separate_linear_nonlinear.txt": 2000,
    "03_yosys_structural_variants.txt": 5000,
    "04_preserve_synthesis_boundaries.txt": 1600,
    "05_folded_datapath.txt": 3000,
    "06_wrapper_glue_and_tb.txt": 6000,
    "07_vivado_feedback_edit.txt": 1600,
}

PROMPT_CONTEXT_FILES = {
    "01_rtl_generate_hygiene.txt": ("tb_chi_preAGEMA.sv",),
    "02_separate_linear_nonlinear.txt": ("tb_chi_preAGEMA.sv",),
    "03_yosys_structural_variants.txt": ("tb_chi_preAGEMA.sv",),
    "04_preserve_synthesis_boundaries.txt": ("tb_chi_preAGEMA.sv",),
    "05_folded_datapath.txt": ("tb_chi_preAGEMA.sv",),
    "06_wrapper_glue_and_tb.txt": ("SECURITY_CONTRACT.md",),
    "07_vivado_feedback_edit.txt": (
        "SECURITY_CONTRACT.md",
        "tb_chi_preAGEMA.sv",
        "baseline/GHPC/util_GHPC.rpt",
        "baseline/GHPC/timing_GHPC.rpt",
    ),
}

PROMPT6_INTERFACE_MODULES = (
    (
        "GHPC full-chi top",
        "AGEMA_chi/rtl/GHPC/chi_xilinx_netlist_GHPC__d1.v",
        "chi_GHPC__d1",
    ),
    (
        "GHPCLL full-chi top",
        "AGEMA_chi/rtl/GHPCLL/chi_xilinx_netlist_GHPCLL__d1.v",
        "chi_GHPCLL__d1",
    ),
    (
        "GHPC LUT3 gadget",
        "Gadget_chi/GHPC/rtl/Verilog/AGEMA_FPGA/LUT3_GHPC.v",
        "LUT3_GHPC",
    ),
    (
        "GHPCLL LUT3 gadget",
        "Gadget_chi/GHPCLL/rtl/Verilog/AGEMA_FPGA/LUT3_GHPC.v",
        "LUT3_GHPC",
    ),
)
PROMPT6_LATENCY_TESTBENCHES = (
    ("GHPC", "Gadget_chi/GHPC/tb/tb_LUT3_GHPC.v"),
    ("GHPCLL", "Gadget_chi/GHPCLL/tb/tb_LUT3_GHPCLL.v"),
)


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


def read_module_header(path: Path, module_name: str) -> str:
    lines = read_context_file(path).splitlines()
    start = next(
        (
            index
            for index, line in enumerate(lines)
            if re.match(rf"\s*module\s+{re.escape(module_name)}\b", line)
        ),
        None,
    )
    if start is None:
        raise ValueError(f"Could not find module declaration for {module_name} in {path}")

    declaration_end = next(
        (index for index in range(start, len(lines)) if lines[index].rstrip().endswith(");")),
        None,
    )
    if declaration_end is None:
        raise ValueError(f"Could not find the end of module declaration for {module_name} in {path}")

    next_content = next(
        (
            (index, lines[index].strip())
            for index in range(declaration_end + 1, len(lines))
            if lines[index].strip()
        ),
        None,
    )
    if next_content is None or not re.match(r"(input|output|inout)\b", next_content[1]):
        return "\n".join(lines[start:declaration_end + 1])

    end = next_content[0]
    while end + 1 < len(lines):
        next_line = lines[end + 1].strip()
        if not next_line or re.match(r"(input|output|inout)\b", next_line):
            end += 1
        else:
            break
    return "\n".join(lines[start:end + 1])


def read_module_source(path: Path, module_name: str) -> str:
    source = read_context_file(path)
    match = re.search(
        rf"(?ms)^module\s+{re.escape(module_name)}\b.*?^endmodule\b",
        source,
    )
    if match is None:
        raise ValueError(f"Could not find module source for {module_name} in {path}")
    return match.group(0)


def replace_required(prompt: str, placeholder: str, value: str, prompt_name: str) -> str:
    if placeholder not in prompt:
        raise ValueError(f"Expected {placeholder} in prompt template {prompt_name}")
    return prompt.replace(placeholder, value)


def build_prompt_text(
    prompt_name: str,
    prompt: str,
    context_dir: Path,
    repo_dir: Path,
) -> str:
    source_rtl = read_module_source(context_dir / SOURCE_RTL_FILE, "chi")
    if RTL_PLACEHOLDER in prompt:
        prompt = replace_required(prompt, RTL_PLACEHOLDER, source_rtl, prompt_name)

    if prompt_name == "06_wrapper_glue_and_tb.txt":
        declarations = "\n\n".join(
            f"// {label} ({relative_path})\n"
            f"{read_module_header(repo_dir / relative_path, module_name)}"
            for label, relative_path, module_name in PROMPT6_INTERFACE_MODULES
        )
        latency_and_randomness = """The GHPC top netlist (AGEMA_chi/rtl/GHPC/chi_xilinx_netlist_GHPC__d1.v) declares two register stages, 1600 Fresh bits, and two 1600-bit input/output shares. Its LUT3 gadget takes one fresh bit; Gadget_chi/GHPC/tb/tb_LUT3_GHPC.v checks after two rising edges.
The GHPCLL top netlist (AGEMA_chi/rtl/GHPCLL/chi_xilinx_netlist_GHPCLL__d1.v) declares one register stage, 12800 Fresh bits, and two 1600-bit input/output shares. Its LUT3 gadget takes eight fresh bits; Gadget_chi/GHPCLL/tb/tb_LUT3_GHPCLL.v checks after one rising edge.
Use these as separate compile-time variants: their LUT3 module has the same name but different Fresh port widths. The wrapper must accept Fresh as an external input and pass it through unchanged; do not generate, reuse, resize, or reorder randomness."""
        reference = (
            "Unmasked RTL reference (context/source/chi_pre_agema.v):\n"
            f"{source_rtl}\n\n"
            "Reference model, bit-index mapping, vectors, and testbench conventions "
            "(context/tb_chi_preAGEMA.sv):\n"
            f"{read_context_file(context_dir / 'tb_chi_preAGEMA.sv')}\n\n"
            + "\n\n".join(
                f"{variant} gadget latency testbench ({relative_path}):\n"
                f"{read_context_file(repo_dir / relative_path)}"
                for variant, relative_path in PROMPT6_LATENCY_TESTBENCHES
            )
        )
        prompt = replace_required(
            prompt,
            "{{TOP_AND_GADGET_PORT_DECLARATIONS}}",
            declarations,
            prompt_name,
        )
        prompt = replace_required(
            prompt,
            "{{LATENCY_AND_RANDOMNESS_INTERFACE}}",
            latency_and_randomness,
            prompt_name,
        )
        prompt = replace_required(
            prompt,
            "{{REFERENCE_MODEL_OR_TEST_VECTORS_AND_CONVENTIONS}}",
            reference,
            prompt_name,
        )

    unresolved = re.findall(r"\{\{[^{}]+\}\}", prompt)
    if unresolved:
        fields = ", ".join(unresolved)
        raise ValueError(
            f"{prompt_name} has required user inputs that are still placeholders: "
            f"{fields}. Fill them in before submitting this prompt."
        )
    return prompt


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

if args.prompt not in PROMPT_CONTEXT_FILES:
    raise ValueError(f"No per-prompt context configuration exists for {args.prompt}")

selected_context_files = PROMPT_CONTEXT_FILES[args.prompt]
max_new_tokens = PROMPT_MAX_NEW_TOKENS[args.prompt]
context_sections = []
for relative_path in selected_context_files:
    context_path = context_dir / relative_path
    if not context_path.is_file():
        raise FileNotFoundError(f"Selected context file does not exist: {context_path}")
    context_sections.append(
        f"--- context/{relative_path} ---\n{read_context_file(context_path)}"
    )
context = "\n\n".join(context_sections)
task_prompt = build_prompt_text(
    args.prompt,
    read_context_file(prompt_file),
    context_dir,
    script_dir.parent,
)

user_content = (
    "Use only the task-specific context files listed below and the task prompt. "
    "Do not assume omitted project files are available.\n\n"
    f"SELECTED PROJECT CONTEXT\n{context}\n\n"
    f"TASK PROMPT ({prompt_file.name})\n{task_prompt}"
)
messages = [
    {"role": "system", "content": "You are a helpful Verilog hardware design assistant."},
    {"role": "user", "content": user_content}
]

tokenizer = AutoTokenizer.from_pretrained(model_id)
text = tokenizer.apply_chat_template(
    messages,
    tokenize=False,
    add_generation_prompt=True
)
model_inputs = tokenizer([text], return_tensors="pt")
input_tokens = model_inputs.input_ids.shape[1]
print(
    f"{prompt_file.name}: selected {len(selected_context_files)} supporting context file(s); "
    f"input contains {input_tokens} tokens; generation budget is {max_new_tokens}.",
    flush=True,
)
if input_tokens + max_new_tokens > MAX_CONTEXT_TOKENS:
    raise ValueError(
        f"Input plus {max_new_tokens} new-token allowance exceeds the model's "
        f"{MAX_CONTEXT_TOKENS}-token context limit ({input_tokens} input tokens). "
        "Reduce this prompt's selected context."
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

model_inputs = model_inputs.to(model.device)

generated_ids = model.generate(
    **model_inputs,
    max_new_tokens=max_new_tokens
)

generated_ids = [
    output_ids[len(input_ids):]
    for input_ids, output_ids in zip(model_inputs.input_ids, generated_ids)
]
if len(generated_ids[0]) >= max_new_tokens:
    raise RuntimeError(
        f"The response reached its {max_new_tokens}-token generation limit; "
        "review the task output budget before treating it as complete."
    )
response = tokenizer.batch_decode(generated_ids, skip_special_tokens=True)[0]
if not response.strip():
    raise RuntimeError("The model returned an empty response; refusing to save an empty result.")

output_file = output_dir / "response.txt"
output_file.write_text(response, encoding="utf-8")
print(f"Generated response stored in {output_file}", flush=True)

