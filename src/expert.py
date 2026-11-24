import numpy as np


def expert_rules(row):
    rules = []
    score = 0
    if row.amount > 1500: score += 1; rules.append("monto inusualmente alto")
    if row.distance_km > 100: score += 1; rules.append("distancia geográfica atípica")
    if row.hour <= 4 or row.hour >= 23: score += 1; rules.append("horario nocturno")
    if row.velocity_1h >= 6: score += 1; rules.append("alta velocidad de transacciones")
    if row.failed_attempts >= 2: score += 1; rules.append("intentos fallidos repetidos")
    return score, rules


def combine_risk(model_probability, row):
    rule_score, rules = expert_rules(row)
    rule_probability = min(rule_score / 5, 1)
    final = float(np.clip(.72 * model_probability + .28 * rule_probability, 0, 1))
    level = "ALTO" if final >= .70 else "MEDIO" if final >= .40 else "BAJO"
    return {"risk": final, "level": level, "rules": rules, "rule_score": rule_score}
