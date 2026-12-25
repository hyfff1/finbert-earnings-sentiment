"""Score sentences with FinBERT (ProsusAI/finbert) and average them into one tone per release."""
import numpy as np

MODEL = "ProsusAI/finbert"


class FinBert:
    """Returns P(positive) and P(negative) for each sentence. Runs on a CPU."""

    def __init__(self, batch_size: int = 64):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self.torch, self.batch_size = torch, batch_size
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL)
        self.model = AutoModelForSequenceClassification.from_pretrained(MODEL).eval()
        labels = {name.lower(): i for i, name in self.model.config.id2label.items()}
        self.columns = [labels["positive"], labels["negative"]]

    def __call__(self, sentences: list[str]) -> np.ndarray:
        out = np.zeros((len(sentences), 2))
        order = np.argsort([len(s) for s in sentences])   # similar lengths together: less padding
        with self.torch.no_grad():
            for start in range(0, len(order), self.batch_size):
                pick = order[start:start + self.batch_size]
                batch = self.tokenizer([sentences[i] for i in pick], padding=True, truncation=True,
                                       max_length=96, return_tensors="pt")
                probs = self.torch.softmax(self.model(**batch).logits, dim=-1).numpy()
                out[pick] = probs[:, self.columns]
        return out


def tone_of_release(probabilities: np.ndarray) -> dict:
    """Tone = mean over sentences of P(positive) - P(negative), between -1 and 1."""
    net = probabilities[:, 0] - probabilities[:, 1]
    return dict(
        n_sentences=len(net),
        tone=float(net.mean()),
        tone_first5=float(net[:5].mean()),
        share_positive=float((probabilities[:, 0] > 0.5).mean()),
        share_negative=float((probabilities[:, 1] > 0.5).mean()),
    )
