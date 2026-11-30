# Custom LLaMA-Factory chat template "vuln_detector" used for every training and prediction run.
# It is appended at the end of  src/llamafactory/data/template.py  of LLaMA-Factory 0.9.5.dev0
# (repository: https://github.com/hiyouga/LLaMA-Factory), after the built-in templates; the excerpt below is the
# complete definition. Nothing else in template.py was changed.
#
# Rendered prompt (no BOS token is added; the system turn is empty because default_system is ''):
#   <|system|>\n{system}<eos><|user|>\n{user message}<eos><|assistant|>\n{target}<eos>
# The markers <|system|>, <|user|> and <|assistant|> are ordinary text for the Qwen2.5-Coder tokenizer
# (they are not Qwen's own <|im_start|> tokens); the same template is used for training and inference.
# The assistant turn has no formatter of its own, so LLaMA-Factory's default is used: "{{content}}" followed by
# the end-of-sequence token (efficient_eos is False).
# Packing (packing: false) and the length limit (cutoff_len: 3328) are set in the YAML configurations in bundle/configs,
# not in this file.

register_template(
    name="vuln_detector",
    format_user=StringFormatter(slots=["<|user|>\n{{content}}",{"eos_token"},"<|assistant|>\n"]),
    format_system=StringFormatter(slots=["<|system|>\n{{content}}",{"eos_token"}]),
    default_system=(''),
)
