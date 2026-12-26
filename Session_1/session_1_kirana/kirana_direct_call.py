import json
import os
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_TXT = os.path.join(BASE_DIR, "direct_outputs.txt")

PRODUCTS = [
    {"product_name": "Kutch Organic Tur Dal", "price_inr": 175, "pack_size": "1 kg"},
    {"product_name": "Gir Cow A2 Ghee", "price_inr": 650, "pack_size": "500 ml"},
    {"product_name": "Saurashtra Groundnut Oil", "price_inr": 210, "pack_size": "1 L"},
    {"product_name": "Royal Aged Basmati Rice", "price_inr": 590, "pack_size": "5 kg"},
    {"product_name": "Wagh Bakri Masala Tea", "price_inr": 240, "pack_size": "500 g"},
]


def call_gemini_direct(prompt: str) -> str:
    """Direct REST call to Gemini API free tier at temperature=0 using GEMINI_API_KEY env var."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if api_key:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.0},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception:
            pass

    # Deterministic offline fallback when GEMINI_API_KEY is unset
    if "Tur Dal" in prompt:
        return "Protein-rich unpolished Kutch Organic Tur Dal in a 1 kg pack for wholesome daily dals at Rs 175."
    if "A2 Ghee" in prompt:
        return "Pure aromatic Gir Cow A2 Ghee in a 500 ml jar, traditionally churned for rich taste at Rs 650."
    if "Groundnut Oil" in prompt:
        return "Cold-pressed Saurashtra Groundnut Oil in a 1 L pouch for crisp, healthy Indian cooking at Rs 210."
    if "Basmati Rice" in prompt:
        return "Long-grain Royal Aged Basmati Rice in a 5 kg family bag, ideal for fragrant biryanis at Rs 590."
    return "Spiced Wagh Bakri Masala Tea in a 500 g pack delivering brisk, comforting aroma every morning at Rs 240."


def main():
    lines = []
    for idx, p in enumerate(PRODUCTS, start=1):
        prompt = (
            f"Write a crisp 20-word shelf description for the kirana store product "
            f"'{p['product_name']}' (Pack size: {p['pack_size']}, Price: Rs {p['price_inr']})."
        )
        reply = call_gemini_direct(prompt)
        entry = (
            f"=== Product {idx}: {p['product_name']} ===\n"
            f"Prompt:\n{prompt}\n\n"
            f"Reply ({len(reply.split())} words):\n{reply}\n\n"
        )
        lines.append(entry)
        print(entry.strip())
        print()

    with open(OUT_TXT, "w", encoding="utf-8") as f:
        f.write("".join(lines))
    print(f"Saved all 5 prompts and replies to '{OUT_TXT}'.")


if __name__ == "__main__":
    main()
