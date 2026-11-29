# Signaler une faille

*Reporting a vulnerability — English summary at the bottom.*

## Où écrire

**contact@complexity-lab.org** — merci de ne pas ouvrir de ticket public pour
une faille exploitable.

Réponse sous **7 jours**. Si vous n'avez rien reçu passé ce délai, relancez :
ce dépôt est tenu par une association, pas par une équipe d'astreinte.

## Ce qui compte comme faille ici

Ce paquet n'est ni un service, ni un serveur : il n'expose aucun port, ne lit
aucune entrée distante et ne détient aucune donnée d'autrui. Les failles qui
nous intéressent sont donc d'un autre ordre.

**Grave — un contrôle qui ment :**

- une façon de modifier un maillon de la chaîne sans que `verify_chain.py` la
  déclare CASSÉE ;
- une façon de faire passer le chien de garde sur un chiffre faux ;
- une façon d'antidater un pré-enregistrement, ou d'écrire un verdict avant la
  mesure qu'il juge ;
- une recette qui relit un résumé au lieu de recalculer, et qui passe les tests.

**Grave aussi :**

- une exécution de code arbitraire déclenchée par un fichier `affirmations.json`
  ou une recette, au-delà de ce que l'utilisateur a lui-même écrit ;
- un secret présent dans le dépôt ou dans son historique.

**Hors périmètre :**

- le fait qu'un scellé local ne prouve pas l'antériorité face à un tiers — ce
  n'est pas une faille, c'est écrit dans le README et c'est la raison d'être de
  l'ancrage extérieur ;
- la clé `data/secret.key` : elle est locale, générée au premier certificat, et
  n'authentifie rien d'autre que « ce certificat vient de cette installation » ;
- le fait que le jeu de `demo/` décrive un effet écrit en dur dans son propre
  fabricant : c'est délibéré, et le README le dit.

## Si vous trouvez un secret dans l'historique

Écrivez-nous **avant** d'en publier la valeur, même partielle. La clé sera
révoquée et remplacée, puis le signalement sera rendu public une fois la
révocation faite.

## Versions suivies

La branche `main` uniquement. Il n'y a pas de rétroportage : le dépôt est petit
et se met à jour en entier.

---

## In English

Write to **contact@complexity-lab.org**; please do not open a public issue for
an exploitable flaw. Expect a reply within 7 days.

This package is not a service: no port, no remote input, no third-party data.
What counts as a vulnerability here is **a check that lies** — a way to alter a
link in the chain without `verify_chain.py` reporting BROKEN, to get a wrong
figure past the watchdog, to backdate a preregistration or write a verdict
before the measurement it judges, or a recipe that re-reads a summary instead of
recomputing and still passes the tests. Arbitrary code execution triggered by a
claims file, and any secret in the repository or its history, also count.

Out of scope: the fact that a local seal proves integrity and not priority
(documented, and the reason the external anchor exists), the locally generated
`data/secret.key`, and the hard-coded effect in the demo generator.

If you find a secret in the history, contact us **before** publishing its value.
Only `main` is supported.
