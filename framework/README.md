# Framework de sécurité IA — Stark Industries

Modules réutilisables pour sécuriser des applications LLM/agents, 
validés contre le cas d'étude S.H.I.E.L.D. (voir /demo-app).

## Modules
- **pii_filter** — détection/masquage PII en sortie (Presidio)
- **prompt_guard** — détection d'injection de prompt en entrée (LLM Guard)
- **access_control** — vérification de rôle indépendante du prompt
- **sql_safety** — validation de requêtes contre l'injection SQL
- **security_tests** — templates Garak/Promptfoo alignés OWASP LLM Top 10

## Utilisation rapide
[exemples d'import minimal par module]

## Limites connues
Validé sur un seul cas d'étude ; ne couvre pas nativement les jailbreaks 
conversationnels élargis ni la dérive thématique (voir rapport, section 3.3.6).