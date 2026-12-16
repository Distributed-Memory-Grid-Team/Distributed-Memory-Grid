from typing import Any, Dict, Optional


class TokenGenerator:
    """
    Adapts a Hugging Face-style model and tokenizer.

    Expected model interface:
        model.generate(input_ids, ...)
    """

    def __init__(
        self,
        model: Optional[Any] = None,
        tokenizer: Optional[Any] = None,
    ):
        self.model = model
        self.tokenizer = tokenizer

    def set_model(self, model, tokenizer=None):
        self.model = model
        self.tokenizer = tokenizer

    def generate(
        self,
        prompt: str,
        max_tokens: int = 100,
        temperature: float = 0.7,
        top_p: float = 0.9,
    ) -> Dict[str, Any]:

        if self.model is None:
            raise RuntimeError("No inference model is configured.")

        if self.tokenizer is None:
            raise RuntimeError("No tokenizer is configured.")

        if not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        import torch

        inputs = self.tokenizer(
            prompt,
            return_tensors="pt",
        )

        input_ids = inputs["input_ids"]

        attention_mask = inputs.get("attention_mask")

        generation_args = {
            "max_new_tokens": max_tokens,
            "do_sample": temperature > 0,
            "pad_token_id": self.tokenizer.eos_token_id,
        }

        if temperature > 0:
            generation_args["temperature"] = temperature
            generation_args["top_p"] = top_p

        with torch.inference_mode():
            output_ids = self.model.generate(
                input_ids=input_ids,
                attention_mask=attention_mask,
                **generation_args,
            )

        prompt_length = input_ids.shape[-1]
        generated_ids = output_ids[0][prompt_length:]

        generated_text = self.tokenizer.decode(
            generated_ids,
            skip_special_tokens=True,
        )

        return {
            "generated_text": generated_text,
            "prompt_tokens": int(prompt_length),
            "generated_tokens": int(generated_ids.shape[-1]),
            "finish_reason": "stop",
        }