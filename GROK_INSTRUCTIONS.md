# Instructions pour les agents Grok – publication du site du rapport FOGX

Ce document décrit le travail à confier aux agents Grok. Le chapitre 1 se copie tel quel dans Grok. Les chapitres suivants détaillent chaque étape et servent de référence aux agents.

---

## 1. Consigne à coller dans Grok

```
Tu es chargé de publier sur GitHub Pages le site web du rapport technique
DROING-ASSALA-FOGX-RPT-2026-001 (relevé des obstacles de l'aérodrome de Gamba – FOGX).

Données d'entrée : l'archive fogx-rapport-web.zip, qui contient le site déjà construit
(index.html, assets/), sa source (source/rapport.docx, source/rapport.pdf), le script
de construction (tools/build_site.py) et le workflow GitHub Actions (.github/workflows/pages.yml).

Objectif : le site doit être en ligne à l'adresse https://<COMPTE>.github.io/<DEPOT>/
et le bouton « Télécharger le PDF » doit fonctionner.

Suis exactement la procédure du fichier GROK_INSTRUCTIONS.md (chapitres 2 à 6).
Règles :
- Ne modifie ni le texte du rapport, ni les chiffres, ni les images.
- Ne modifie pas index.html à la main : il est généré par tools/build_site.py.
- Ne supprime pas la balise <meta name="robots" content="noindex, nofollow"> sauf demande écrite de Grégory Debeure.
- N'écris aucun mot de passe ni jeton d'accès dans un fichier du dépôt.
- Si une étape échoue deux fois, arrête-toi et rends compte de l'erreur exacte.
À la fin, rends compte avec le modèle du chapitre 6.

Paramètres :
COMPTE = <compte ou organisation GitHub>
DEPOT  = fogx-rapport-obstacles
VISIBILITE = public   (ou private si le compte GitHub est payant)
```

---

## 2. Préparer le dépôt

**Agent avec terminal, `git` et GitHub CLI (`gh`) authentifié :**

```bash
unzip fogx-rapport-web.zip
cd fogx-rapport-web
git init -b main
git add .
git commit -m "Site web du rapport FOGX – version V0 juillet 2026"
gh repo create <COMPTE>/fogx-rapport-obstacles --public --source=. --push
```

Remplacer `--public` par `--private` si VISIBILITE = private.

**Agent sans terminal (interface web de GitHub) :**

1. Sur github.com : **New repository** → nom `fogx-rapport-obstacles` → visibilité choisie → **Create repository** (sans README).
2. **Add file → Upload files** : glisser **le contenu** du dossier `fogx-rapport-web` (pas le dossier lui-même), puis **Commit changes** sur `main`.
3. Vérifier que le dossier caché `.github/workflows/` est bien présent dans le dépôt. Sinon, le créer : **Add file → Create new file**, nom `.github/workflows/pages.yml`, puis coller le contenu du fichier de l'archive.
4. Vérifier aussi la présence du fichier `.nojekyll` à la racine. Sinon, le créer vide.

---

## 3. Activer GitHub Pages

1. Dépôt → **Settings → Pages**.
2. **Build and deployment → Source : GitHub Actions**.
3. Onglet **Actions** : le workflow « Publier le site du rapport » démarre. S'il ne démarre pas, l'ouvrir et cliquer **Run workflow** sur `main`.
4. Attendre la coche verte (3 à 5 minutes). L'adresse du site s'affiche dans **Settings → Pages** et dans le résumé du job `deploy`.

Avec GitHub CLI :

```bash
gh api -X POST repos/<COMPTE>/fogx-rapport-obstacles/pages -f build_type=workflow
gh workflow run pages.yml -R <COMPTE>/fogx-rapport-obstacles
gh run watch -R <COMPTE>/fogx-rapport-obstacles
```

---

## 4. Vérifier le site en ligne

Ouvrir `https://<COMPTE>.github.io/fogx-rapport-obstacles/` et contrôler chaque point :

| # | Contrôle | Résultat attendu |
|---|---|---|
| 1 | Page d'accueil | Photo de la piste, titre « Relevé et caractérisation des obstacles », logo ASSALA Energy en blanc dans la rubrique « Client », six chiffres clés (39, 21, 10, 600 ha, 1 802,9 m, 12/30) |
| 2 | Navigation | Barre du haut avec les logos Drone Inspect Gabon et ASSALA Energy ; barre d'onglets 1 à 13 puis A ; sommaire à gauche ; le chapitre lu est surligné |
| 3 | Figures | Figures 1 à 11, photos 1 à 7 et plans E-1 à E-3 visibles ; un clic agrandit l'image |
| 4 | Tableau 4 (inventaire) | 39 obstacles ; la recherche « GX0915 » affiche 1 / 39 |
| 5 | Chapitre 4.2 | Déclinaison 1,59° Ouest, azimuts magnétiques 124,0° / 304,0°, désignation calculée 12/30 |
| 6 | Chapitre 13 | Recommandations 13.1 et 13.2 avec les tableaux 6 et 7 |
| 7 | Bouton « Télécharger le PDF » (en haut et en bas de page) | Télécharge `FOGX_Rapport_Releve_Obstacles_Juillet2026.pdf` (environ 7 Mo) |
| 7 bis | Annexes et livrables | Dans « Annexes », les liens A, B, E et G fonctionnent ; la section « Livrables du levé » propose 5 fichiers : fiches des obstacles (20,7 Mo), inventaire Excel, plans E-1 (orthophoto), E-2 (MNS) et E-3 (MNT) |
| 8 | Téléphone | La page s'affiche sans débordement ; le bouton « Sommaire » ouvre le menu |

Si une image ou le PDF ne s'affiche pas, vérifier dans le dépôt que le fichier existe dans `assets/` avec exactement le même nom, majuscules comprises.

---

## 5. Mettre à jour le rapport (nouvelle version)

1. Recevoir de Grégory Debeure le nouveau Word et le PDF exporté depuis Word.
2. Remplacer `source/rapport.docx` et `source/rapport.pdf` par ces fichiers, en gardant exactement ces noms.
3. Si la version, la date ou les chiffres clés changent, modifier uniquement les blocs `META` et `CHIFFRES` en haut de `tools/build_site.py`, avec les valeurs fournies par Grégory Debeure.
4. Envoyer sur `main` avec un message clair, par exemple `Rapport V1 – août 2026`.
5. Le workflow reconstruit le site à partir du Word et le republie. Refaire les contrôles du chapitre 4.

Ne jamais modifier `index.html` ni les fichiers de `assets/img/` à la main : ils sont remplacés à chaque construction.

En cas d'échec du workflow, ouvrir le job `build`, copier les 30 dernières lignes du journal et les transmettre dans le compte rendu. Erreurs fréquentes :

- `source/rapport.docx introuvable` : le fichier est mal nommé ou mal placé.
- `StopIteration` dans `convert` : le Word n'a plus de titre de niveau 1 commençant par « 1. ».
- Image absente : la légende sous l’image doit commencer par « Figure N – », « Photo N – », « Tableau N – » ou « Plan E-N – ».

---

## 6. Modèle de compte rendu

```
Site publié : oui / non
Adresse : https://...
Dépôt : https://github.com/<COMPTE>/fogx-rapport-obstacles
Dernier workflow : réussi / échoué (lien)
Contrôles du chapitre 4 : 1 ✓ 2 ✓ 3 ✓ 4 ✓ 5 ✓ 6 ✓ 7 ✓ 8 ✓
Problèmes rencontrés : ...
Actions qui restent à faire par un humain : ...
```

---

## 7. Option : nom de domaine personnalisé

Uniquement sur demande de Grégory Debeure, par exemple `rapport-fogx.droneinspectgabon.com` :

1. Chez le gestionnaire du domaine, créer un enregistrement **CNAME** `rapport-fogx` vers `<COMPTE>.github.io`.
2. Dépôt → **Settings → Pages → Custom domain** : saisir le domaine, enregistrer, puis cocher **Enforce HTTPS** dès que c'est possible.
