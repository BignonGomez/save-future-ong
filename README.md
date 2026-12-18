# Site Save Future ONG

Site vitrine de l’ONG **Save Future** — *Save the next Generation*.
Version de **validation (maquette)** : les éléments entre crochets `[...]` sont à compléter, et les formulaires et le don fonctionnent en mode démonstration (rien n’est envoyé ni débité).

**Aperçu en ligne :** https://bignongomez.github.io/save-future-ong/

## Pages

| Rubrique | Pages |
|---|---|
| Accueil | `index.html` |
| À propos | `a-propos.html` (mission, vision, valeurs, approche, histoire), `equipe.html`, `partenaires.html`, `rapports.html`, `contact.html` |
| Enjeux | `enjeux.html` (biodiversité, forêts, eau et sols, climat) |
| Nos actions | `nos-actions.html` (5 domaines), `projets.html` (filtrable), `galerie.html` (visionneuse) |
| Actualités | `actualites.html` (filtrable) + 6 articles `article-*.html` |
| Agir | `agir.html`, `benevolat.html` (formulaire), `don.html` (formulaire en 4 étapes, FAQ) |
| Légal | `mentions-legales.html`, `confidentialite.html` (données personnelles et cookies), `accessibilite.html` |
| Utilitaires | `recherche.html` (recherche interne), `404.html`, `sitemap.xml`, `robots.txt` |

## Cookies et confidentialité

- Bandeau au premier passage : **Tout refuser / Personnaliser / Tout accepter** (le refus est aussi simple que l’acceptation).
- Catégories : nécessaires (toujours actifs), mesure d’audience, contenus externes (carte OpenStreetMap).
- Choix conservé 6 mois puis redemandé, modifiable à tout moment via **« Gérer les cookies »** en pied de page.
- Polices hébergées localement : aucun appel à un service tiers avant consentement.
- Pour ajouter un outil de statistiques (Matomo, Plausible…) sans le charger avant accord :
  ```html
  <script type="text/plain" data-consent="analytics" src="https://…"></script>
  ```

## Modifier le site

Les pages HTML à la racine sont **générées**. Les sources sont dans `_src/` :

```
_src/pages/*.html        contenu de chaque page (bloc META en tête : titre, description, image d’en-tête…)
_src/articles/*.html     articles d’actualité (date, catégorie, image, résumé, texte)
_src/partials/           blocs réutilisés (formulaire de don)
build.py                 menu, pied de page, bandeau cookies, SEO, index de recherche, sitemap
assets/css/              style.css (charte du template) + pages.css (pages intérieures, cookies)
assets/js/               main.js (interactions), consent.js (cookies), search-index.js (généré)
assets/img/photos/       photos (version 1600 px + version 800 px)
```

Après une modification : `python build.py` (nécessite Python 3 et `pip install pillow`).
Pour ajouter un article, il suffit de créer un fichier dans `_src/articles/` sur le modèle des existants.

## Avant la mise en ligne définitive

1. Dans `build.py` : `SITE["url"]` (domaine définitif) et `SITE["maquette"] = False` (autorise l’indexation par les moteurs de recherche).
2. Dans `assets/js/main.js` : `CONFIG.demo = false`, puis renseigner
   - `CONFIG.formEndpoint` pour les formulaires (ex. Formspree, Getform ou API maison) ;
   - `CONFIG.processDonation` pour le paiement (FedaPay, CinetPay, KkiaPay, Stripe…). La clé secrète du prestataire doit rester côté serveur.
3. Compléter les `[...]` : adresse précise à Abomey-Calavi, n° d’enregistrement, mention fiscale des dons, IBAN, équipe, partenaires, historique, liens des réseaux sociaux, PDF des rapports.
4. Faire relire les pages légales (mentions, confidentialité) au regard de la législation applicable.

## Crédits

Photos Unsplash : Ajzal Ahmed Ali, Alex B, Greg Keelen, John Cameron, Markus Spiske, Yegor Makarenko.
Polices : Barlow, Barlow Condensed, Source Serif 4 (SIL Open Font License).
