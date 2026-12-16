from typing import Optional, Any

from transformers import AutoTokenizer


class TokenizerManager:
    """
    Loads and manages Hugging Face tokenizers.
    """

    def __init__(self):
        self.tokenizers = {}

    def load(
        self,
        model_id: str,
        model_path: Optional[str] = None,
        trust_remote_code: bool = False,
        local_files_only: bool = False,
    ) -> Any:

        if model_id in self.tokenizers:
            return self.tokenizers[model_id]

        source = model_path or model_id

        tokenizer = AutoTokenizer.from_pretrained(
            source,
            trust_remote_code=trust_remote_code,
            local_files_only=local_files_only,
        )

        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token

        self.tokenizers[model_id] = tokenizer

        return tokenizer

    def get(self, model_id: str):
        return self.tokenizers.get(model_id)

    def unload(self, model_id: str):
        self.tokenizers.pop(model_id, None)

    def encode(
        self,
        model_id: str,
        text: str,
        **kwargs,
    ):
        tokenizer = self.get(model_id)

        if tokenizer is None:
            raise RuntimeError(
                f"Tokenizer '{model_id}' is not loaded."
            )

        return tokenizer.encode(text, **kwargs)

    def decode(
        self,
        model_id: str,
        token_ids,
        skip_special_tokens: bool = True,
    ):
        tokenizer = self.get(model_id)

        if tokenizer is None:
            raise RuntimeError(
                f"Tokenizer '{model_id}' is not loaded."
            )

        return tokenizer.decode(
            token_ids,
            skip_special_tokens=skip_special_tokens,
        )

    def list_loaded(self):
        return list(self.tokenizers.keys())