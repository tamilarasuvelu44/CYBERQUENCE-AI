
from app.modules.multiscan.urlbert_detector import predict_url

test_urls = [
    "https://www.google.com",
    "https://github.com",
    "https://www.microsoft.com",
    "https://accounts-google-security.example.invalid/login",
    "https://microsoft-verify-account.example.invalid/secure"
]

for url in test_urls:
    try:
        result = predict_url(url)

        print("\nURL:", result["url"])
        print("Detection:", result["label"])
        print("Confidence:", result["confidence_percent"], "%")
        print("Scores:", result["scores"])
        print("Model:", result["model"])

    except Exception as error:
        print("\nERROR:", str(error))
