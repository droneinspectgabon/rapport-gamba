# Rapport FOGX – site web

Site web du rapport **DROING-ASSALA-FOGX-RPT-2026-001** : relevé et caractérisation des obstacles de l'aérodrome de Gamba (FOGX), juillet 2026, réalisé par Drone Inspect Gabon pour ASSALA.

Le site reprend tout le rapport (13 chapitres et annexes C, D, F), avec ses figures, ses photos, ses tableaux et un inventaire des obstacles consultable. En fin de page, on peut télécharger le rapport en PDF et les livrables du levé (fiches, inventaire Excel, plans, orthophotographie).

## Contenu du dépôt

| Chemin | Rôle |
|---|---|
| `index.html` | Page du site (générée, ne pas modifier à la main) |
| `assets/css/style.css` | Mise en forme |
| `assets/js/main.js` | Sommaire actif, recherche dans l'inventaire, zoom sur les images |
| `assets/img/` | Images optimisées ; `assets/img/full/` contient les versions plein écran |
| `assets/pdf/` | Rapport PDF téléchargeable |
| `source/rapport.docx` | Rapport Word, source du site |
| `source/rapport.pdf` | PDF officiel utilisé pour le téléchargement |
| `source/logo.png` | Logo Drone Inspect Gabon |
| `source/logo_client.png` | Logo ASSALA Energy (client) |
| `source/livrables/` | Livrables téléchargeables (fiches, Excel, plans, orthophoto) ; liste dans `LIVRABLES` de `tools/build_site.py` |
| `tools/build_site.py` | Script qui génère le site à partir du Word |
| `tools/template.html` | Gabarit de la page |
| `.github/workflows/pages.yml` | Publication automatique sur GitHub Pages |
| `GROK_INSTRUCTIONS.md` | Procédure pour les agents Grok |

Seuls `index.html` et `assets/` sont publiés. Le dossier `source/` reste dans le dépôt mais n'est pas servi par le site.

## Publication

1. Créer le dépôt sur GitHub et y envoyer tous les fichiers.
2. Dans **Settings → Pages**, choisir **Source : GitHub Actions**.
3. Chaque envoi sur `main` reconstruit et publie le site. L'adresse est de la forme
   `https://<compte>.github.io/<depot>/`.

## Mettre à jour le rapport

1. Remplacer `source/rapport.docx` par la nouvelle version du Word.
2. Remplacer `source/rapport.pdf` par le PDF exporté depuis Word (Fichier → Exporter → PDF).
3. Si le titre, la version, la date ou les chiffres clés changent, les modifier en haut de `tools/build_site.py` (blocs `META` et `CHIFFRES`).
4. Envoyer les modifications sur `main` : le site se met à jour en 3 à 5 minutes.

Pour construire le site sur un ordinateur :

```bash
pip install beautifulsoup4 Pillow     # pandoc doit aussi être installé
python3 tools/build_site.py
# puis ouvrir index.html dans un navigateur
```

## Confidentialité

La page contient `<meta name="robots" content="noindex, nofollow">` : elle n'est pas référencée par les moteurs de recherche, mais toute personne qui a le lien peut la lire. Si le dépôt est public, le Word source l'est aussi. Pour un dépôt privé avec GitHub Pages, il faut un compte GitHub payant (Pro, Team ou Enterprise).
