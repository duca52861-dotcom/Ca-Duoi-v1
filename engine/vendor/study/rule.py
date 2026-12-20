"""Rule validation from editwithme, MIT © tanwithme studio. See engine/licenses/editwithme-MIT.txt."""
from .plan import keys,label

def checked_rule(rule):
    keys(rule, "when do because", "unless", "taste rule")
    return {k: label(v, k).strip() for k, v in rule.items()}
