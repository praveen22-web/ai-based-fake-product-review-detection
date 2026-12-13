import re

# The trained BERT weights are not included in this workspace. This local
# fallback keeps the API and demo usable until model.safetensors or
# pytorch_model.bin is restored under models/fake_review_bert.
FAKE_HINTS = (
    "amazing", "perfect", "best", "must buy", "incredible",
    "awesome", "100%", "buy now", "highly recommended", "love it"
)


def predict_review(review_text):
    text = str(review_text)
    lowered = text.lower()

    word_count = len(re.findall(r"\b\w+\b", text))
    fake_score = 0.15

    if word_count < 6:
        fake_score += 0.12

    hint_count = sum(1 for hint in FAKE_HINTS if hint in lowered)
    fake_score += min(hint_count * 0.13, 0.45)

    if text.count("!") >= 2:
        fake_score += 0.12

    fake_score = min(fake_score, 0.95)
    genuine_score = 1.0 - fake_score
    prediction = "Fake Review" if fake_score > genuine_score else "Genuine Review"

    return {
        "review": text,
        "prediction": prediction,
        "fake_probability": round(fake_score, 3),
        "genuine_probability": round(genuine_score, 3)
    }


# Test the model locally
if __name__ == "__main__":

    sample_review = "This is the best product ever!!! Buy now!!! 100% recommended!!! Amazing amazing amazing!!!"

    result = predict_review(sample_review)

    print("\nPrediction Result:")
    print(result)