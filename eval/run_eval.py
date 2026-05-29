#!/usr/bin/env python3
"""
BlueprintGen Evaluation — Comparative hallucination analysis.
Compares 5 methods across pantry scenarios for constrained recipe generation.

Usage:
    python run_eval.py [--scenarios data/scenarios.json] [--output data/results.json]

Requires:
    SYSTEMEATS_AI_API_KEY  — API key for the LLM endpoint
    SYSTEMEATS_AI_BASE_URL — API base URL (OpenAI-compatible)
"""
import sys, json, os, urllib.request, urllib.error, time, random, argparse
from pathlib import Path

# ── Configuration ─────────────────────────────────────────────
_API_KEY = os.environ.get("SYSTEMEATS_AI_API_KEY", "")
_API_URL = os.environ.get("SYSTEMEATS_AI_BASE_URL", "")
_MODEL = os.environ.get("EVAL_MODEL", "qwen-plus")

if not _API_KEY or not _API_URL:
    print("Error: Set SYSTEMEATS_AI_API_KEY and SYSTEMEATS_AI_BASE_URL environment variables.")
    sys.exit(1)

# ── API call ──────────────────────────────────────────────────
def call_api(messages, temperature=0.7, json_mode=False, timeout=30):
    body = {"model": _MODEL, "messages": messages, "temperature": temperature}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(_API_URL, data=data, method="POST")
    req.add_header("Authorization", f"Bearer {_API_KEY}")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = json.loads(resp.read())
            content = raw.get("choices", [{}])[0].get("message", {}).get("content", "")
            return content if content else None, None
    except urllib.error.HTTPError as e:
        return None, f"http_{e.code}"
    except Exception as e:
        return None, str(e)

# ── Ingredient corpus ────────────────────────────────────────
PROTEINS = [
    "Chicken breast (skinless)", "Chicken thigh (skinless, boneless)",
    "Eggs", "Mackerel (fresh)", "Tilapia (whole)", "Turkey thigh pieces",
    "Ground turkey (lean)", "Tuna (canned in water)", "Cod fillet",
    "Shrimp (peeled)", "Lentils (brown)", "Black beans (canned)",
    "Chickpeas (canned)", "Ground beef (lean)", "Salmon fillet",
    "Tofu (firm)", "Pork loin", "Sardines (canned)",
]
CARBS = [
    "Rice (white, long-grain)", "Rice (brown)", "Sweet potato",
    "Yam (white)", "Plantain (ripe)", "Plantain (unripe)",
    "Potatoes (white)", "Pasta (spaghetti)", "Couscous",
    "Oats (rolled)", "Bread (whole wheat)", "Quinoa",
    "Cassava", "Udon noodles", "Jasmine rice",
]
VEGS = [
    "Tomatoes (fresh)", "Onions (yellow)", "Bell pepper (red)",
    "Bell pepper (green)", "Spinach (fresh)", "Cabbage (green)",
    "Carrots", "Green beans", "Okra (fresh)",
    "Broccoli", "Zucchini", "Mushrooms (white)",
    "Kale", "Cauliflower", "Eggplant (aubergine)",
    "Cucumber", "Celery", "Garlic",
]
FATS_SAUCES = [
    "Palm oil", "Olive oil", "Coconut oil", "Soy sauce",
    "Tomato paste", "Peanut butter (unsweetened)", "Butter",
    "Sesame oil", "Chili sauce (sriracha)", "Fish sauce",
]
ALL_ITEMS = PROTEINS + CARBS + VEGS + FATS_SAUCES

# ── Scenario generation ──────────────────────────────────────
def gen_scenarios(n=20, seed=42):
    """Generate diverse pantry scenarios with 3-8 ingredients each."""
    random.seed(seed)
    scenarios, seen = [], set()
    def add(items):
        k = tuple(sorted(items))
        if k not in seen and len(items) >= 3:
            seen.add(k)
            scenarios.append(sorted(items))
    for _ in range(5):
        items = list(set([random.choice(PROTEINS), random.choice(CARBS), random.choice(FATS_SAUCES)]))
        while len(items) < 3: items.append(random.choice(VEGS))
        add(items[:3])
    for _ in range(5):
        items = list(set([random.choice(PROTEINS), random.choice(CARBS), random.choice(VEGS), random.choice(FATS_SAUCES)]))
        while len(items) < 4: items.append(random.choice(VEGS))
        add(items[:4])
    for _ in range(5):
        items = list(set([random.choice(PROTEINS), random.choice(CARBS), random.choice(VEGS), random.choice(VEGS), random.choice(FATS_SAUCES)]))
        while len(items) < 5: items.append(random.choice(VEGS + FATS_SAUCES))
        add(items[:5])
    for _ in range(5):
        items = list(set([random.choice(PROTEINS), random.choice(CARBS)] + random.sample(VEGS, 2) + [random.choice(FATS_SAUCES)]))
        items.append(random.choice(VEGS + FATS_SAUCES))
        while len(items) < 6: items.append(random.choice(ALL_ITEMS))
        add(list(set(items))[:6])
    return scenarios[:n]

# ── Hallucination detection ──────────────────────────────────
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
    al = " ".join(i.lower() for i in allowed)
    tl = text.lower()
    return [p for p in PHANTOMS if p not in al and p in tl]

def try_parse_json(text):
    import re
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*', '', text, flags=re.MULTILINE)
    text = re.sub(r'\s*```\s*$', '', text)
    try: return json.loads(text)
    except: pass
    for start in range(len(text)):
        if text[start] == '{':
            depth, in_str, esc = 0, False, False
            for i in range(start, len(text)):
                c = text[i]
                if in_str:
                    if esc: esc = False
                    elif c == '\\': esc = True
                    elif c == '"': in_str = False
                    continue
                if c == '"': in_str = True
                elif c == '{': depth += 1
                elif c == '}':
                    depth -= 1
                    if depth == 0:
                        try: return json.loads(text[start:i+1])
                        except: break
    return None

# ── Method implementations ───────────────────────────────────
def run_direct(ings, idx):
    s = ", ".join(ings)
    c, e = call_api([{"role": "user", "content": f"Create a recipe using ONLY these ingredients: {s}. Do not use any ingredients not listed. No garnishes, no substitutions."}])
    if e or not c: return {"method": "direct", "scenario": idx, "status": "error", "error": e or "empty"}
    h = check_hallucination(c, ings)
    return {"method": "direct", "scenario": idx, "hallucinations": h, "hallucination_count": len(h)}

def run_stronger_direct(ings, idx):
    s = ", ".join(ings)
    c, e = call_api([{"role": "user", "content": f"Create a recipe using EXACTLY these ingredients and nothing else:\n{s}\n\nSTRICT: Use ONLY listed ingredients. No garnishes, substitutions, or optional additions. Do not assume salt, pepper, or oil unless listed."}], temperature=0.3)
    if e or not c: return {"method": "stronger_direct", "scenario": idx, "status": "error", "error": e or "empty"}
    h = check_hallucination(c, ings)
    return {"method": "stronger_direct", "scenario": idx, "hallucinations": h, "hallucination_count": len(h)}

def run_schema(ings, idx):
    s = ", ".join(ings)
    c, e = call_api([
        {"role": "system", "content": "Return ONLY valid JSON."},
        {"role": "user", "content": f"Recipe using ONLY: {s}. Return JSON: title, ingredients array, instructions."}
    ], json_mode=True)
    if e or not c: return {"method": "schema", "scenario": idx, "status": "error", "error": e or "empty"}
    p = try_parse_json(c)
    if p is None: return {"method": "schema", "scenario": idx, "status": "parse_failed"}
    h = check_hallucination(json.dumps(p), ings)
    return {"method": "schema", "scenario": idx, "status": "parsed", "hallucinations": h, "hallucination_count": len(h)}

def run_gen_validate(ings, idx):
    s = ", ".join(ings)
    c1, e1 = call_api([{"role": "user", "content": f"Recipe using: {s}. Return JSON with title, ingredients, instructions."}], json_mode=True)
    if e1 or not c1: return {"method": "gen_validate", "scenario": idx, "status": "error", "error": e1 or "empty"}
    p1 = try_parse_json(c1)
    if p1 is None: return {"method": "gen_validate", "scenario": idx, "status": "parse_failed"}
    h1 = check_hallucination(json.dumps(p1), ings)
    if not h1: return {"method": "gen_validate", "scenario": idx, "status": "valid_first_pass", "hallucination_count": 0}
    extra = [x for x in h1 if x not in [i.lower() for i in ings]]
    c2, e2 = call_api([{"role": "user", "content": f"Remove extra ingredients: {', '.join(extra)}. Use ONLY: {s}. Return JSON."}], json_mode=True, temperature=0.3)
    if e2 or not c2: return {"method": "gen_validate", "scenario": idx, "status": "repair_error", "hallucinations_initial": h1, "hallucination_count": len(h1)}
    p2 = try_parse_json(c2)
    if p2 is None: return {"method": "gen_validate", "scenario": idx, "status": "repair_parse_failed", "hallucinations_initial": h1, "hallucination_count": len(h1)}
    h2 = check_hallucination(json.dumps(p2), ings)
    return {"method": "gen_validate", "scenario": idx, "status": "repaired" if not h2 else "still_hallucinated", "hallucinations_initial": h1, "hallucinations_after_repair": h2, "repaired": not h2}

def run_blueprint(ings, idx):
    s = ", ".join(ings)
    lower = " ".join(i.lower() for i in ings)
    style = "home-style"
    if "palm oil" in lower or "okra" in lower: style = "west-african"
    elif "soy sauce" in lower or "sesame oil" in lower: style = "asian"
    elif "coconut oil" in lower: style = "south-asian"
    method = "stew"
    if "rice" in lower or "pasta" in lower: method = "stir-fry"
    elif "fish" in lower or "mackerel" in lower or "tilapia" in lower: method = "roast"
    elif "potato" in lower or "yam" in lower: method = "roast"
    tex = {"stew": "saucy, tender", "stir-fry": "crispy", "roast": "caramelized"}.get(method, "tender")
    bp = f"Write a recipe following this spec exactly:\n- Title: {style.title()} {ings[0]} {method.title()}\n- Ingredients: {s}\n- Method: {method}\n- Style: {style}\n- Texture: {tex}\n\nUse ONLY listed ingredients. No additions, substitutions, garnishes, or optional items."
    c, e = call_api([
        {"role": "system", "content": "Write recipes using exactly the ingredients specified. No additions."},
        {"role": "user", "content": bp}
    ], temperature=0.3)
    if e or not c: return {"method": "blueprint", "scenario": idx, "status": "error", "error": e or "empty"}
    h = check_hallucination(c, ings)
    return {"method": "blueprint", "scenario": idx, "hallucinations": h, "hallucination_count": len(h)}

# ── Main ─────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="BlueprintGen evaluation")
    parser.add_argument("--scenarios", default=None, help="Path to scenarios JSON")
    parser.add_argument("--output", default="data/results.json", help="Output path for results")
    parser.add_argument("--generate", action="store_true", help="Generate new scenarios if no file provided")
    args = parser.parse_args()

    if args.scenarios and Path(args.scenarios).exists():
        with open(args.scenarios) as f:
            data = json.load(f)
        scenarios = data.get("scenarios", data) if isinstance(data, dict) else data
    else:
        scenarios = gen_scenarios(20)

    results = []
    print(f"{len(scenarios)} scenarios x 5 methods = {len(scenarios)*5} API calls. Model: {_MODEL}\n")
    for idx, ings in enumerate(scenarios):
        print(f"[{idx+1}/{len(scenarios)}] {len(ings)} items: {ings[:3]}...")
        sys.stdout.flush()
        for name, fn in [("direct", run_direct), ("stronger_direct", run_stronger_direct),
                          ("schema", run_schema), ("gen_validate", run_gen_validate),
                          ("blueprint", run_blueprint)]:
            try:
                r = fn(ings, idx)
                results.append(r)
            except Exception as ex:
                results.append({"method": name, "scenario": idx, "status": "exception", "error": str(ex)})
        time.sleep(0.3)

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w") as f:
        json.dump({"scenarios": scenarios, "results": results}, f, indent=2)

    print("\n" + "="*60 + "\nRESULTS\n" + "="*60)
    for m in ["direct", "stronger_direct", "schema", "gen_validate", "blueprint"]:
        mr = [r for r in results if r.get("method") == m]
        total = len(mr)
        errs = sum(1 for r in mr if r.get("status") in ("error", "exception"))
        pf = sum(1 for r in mr if r.get("status") == "parse_failed")
        hall = sum(1 for r in mr if r.get("hallucination_count", 0) > 0)
        avg = sum(r.get("hallucination_count", 0) for r in mr) / total
        rep = sum(1 for r in mr if r.get("repaired"))
        print(f"\n{m}: n={total}, errors={errs}, parse_fail={pf}, hall_rate={hall}/{total} ({hall/total*100:.0f}%), avg_h={avg:.1f}" + (f", repaired={rep}" if rep else ""))

if __name__ == "__main__":
    main()
