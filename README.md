# CTRL-F · Jeux LRiO

Quatre extraits avec résumés et tables des matières à consulter sur cellulaire à partir des codes QR. Pour chaque document, le présentateur annonce quatre mots à voix haute. Chaque équipe discute en personne, indique quatre nombres d’occurrences estimés, puis envoie ses réponses. Utilisez un nom distinct par équipe et gardez le même nom pour les quatre documents.

## Lancer le jeu sur Windows

Ouvrir le dossier du projet dans VS Code, puis exécuter dans son terminal PowerShell (Python 3.10 ou plus récent) :

```powershell
py -3 serveur.py
```

1. Connecter l’ordinateur et les cellulaires au même réseau Wi-Fi. Si Windows demande une autorisation de pare-feu, autoriser Python sur le réseau privé utilisé pour le jeu.
2. Dans un second terminal, lancer `ipconfig` et relever l’adresse IPv4 de la carte Wi-Fi. Sur l’ordinateur, ouvrir `http://ADRESSE-IPV4:8000/` en remplaçant `ADRESSE-IPV4` par cette adresse. Choisir le texte et cliquer sur **Projeter le QR**.
3. Scanner un QR avec un cellulaire sur le réseau avant la partie. Si le réseau isole les appareils les uns des autres, utiliser un réseau qui permet aux cellulaires de joindre l’ordinateur, par exemple un point d’accès testé à l’avance.
4. Pour projeter les réponses, cliquer sur **Résultats** dans l’en-tête du jeu sur l’ordinateur qui exécute le serveur, ou ouvrir [la page organisateur](http://127.0.0.1:8000/resultats). Chaque tableau affiche, pour un auteur, une ligne par équipe avec son nom et ses quatre estimations. Cliquer sur **Actualiser les résultats** pour récupérer les nouveaux envois.

GitHub Pages sert d’aperçu public des documents. Pour recevoir les réponses, projetez les QR ouverts à partir de l’adresse IPv4 du serveur Python à l’étape 2.

## Tables des matières et données

- `/?texte=1` ouvre Béatrice Lessard-Hamel, `/?texte=2` Denis Brousseau, `/?texte=3` Gabriel Tayama et `/?texte=4` Simon Thibault. Le dossier `documents/` contient les PDF courts et leurs aperçus pour cellulaire. Les aperçus commencent au résumé.
- Les noms d’équipe et les estimations sont enregistrés dans `reponses.sqlite3`. L’accès à la page des résultats et à son API est réservé à l’ordinateur organisateur. Le fichier SQLite est exclu de Git et ne peut pas être téléchargé depuis le serveur. Les réponses de la version à texte libre restent dans leur table d’origine.
- Pour une partie d’essai ou une nouvelle partie, exécuter `py -3 serveur.py --base essai.sqlite3` avec un nom de fichier différent. Relancer avec le même fichier permet de retrouver les réponses déjà enregistrées.
- Une équipe dispose d’un envoi par document. Renvoyer les mêmes quatre estimations confirme l’enregistrement sans créer de doublon.
