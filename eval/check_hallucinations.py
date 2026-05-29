#!/usr/bin/env python3
"""
Hallucination detection utility for BlueprintGen evaluation.
Checks LLM output for ingredients not in the allowed set.
"""
import json, sys, argparse

# Common phantom ingredients that LLMs add without being asked
PHANTOMS = [
    "olive oil", "avocado", "butter", "garlic", "lemon", "lime",
    "salt", "pepper", "parsley", "thyme", "basil", "oregano",
    "cumin", "paprika", "ginger", "chili flakes", "sesame seeds",
    "vinegar", "honey", "sugar", "flour", "cornstarch",
    "onion powder", "garlic powder", "bay leaf",
    "cilantro", "coriander", "rosemary", "sage",
    "cream", "milk", "cheese", "parmesan", "yogurt",
    "broth", "stock", "wine", "beer",
]

def check_hallucination(text, allowed):
    """Find phantom ingredients in text that aren't in the allowed list."""
    al = " ".join(i.lower() for i in allowed)
    tl = text.lower()
    return [p for p in PHANTOMS if p not in al and p in tl]

def main():
    parser = argparse.ArgumentParser(description="Check for hallucinated ingredients")
    parser.add_argument("text", help="Recipe text to check")
    parser.add_argument("--ingredients", required=True, help="Comma-separated allowed ingredients")
    args = parser.parse_args()

    ings = [i.strip() for i in args.ingredients.split(",")]
    hallucinations = check_hallucination(args.text, ings)

    if hallucinations:
        print(f"⚠ Found {len(hallucinations)} hallucinated ingredients:")
        for h in hallucinations:
            print(f"  - {h}")
    else:
        print("✓ No hallucinated ingredients detected")

if __name__ == "__main__":
    main()
