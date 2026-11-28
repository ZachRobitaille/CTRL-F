# CTRL-F � Jeux LRiO

Cinq tables des mati�res � projeter sous forme de codes QR. Chaque �quipe discute en personne, puis envoie une hypoth�se par texte depuis un cellulaire. Utilisez un nom distinct pour chaque �quipe et gardez le m�me nom pour les cinq textes.

## Lancer le jeu sur Windows

Ouvrir le dossier du projet dans VS Code, puis ex�cuter dans son terminal PowerShell (Python 3.10 ou plus r�cent) :

```powershell
py -3 serveur.py
```

1. Connecter l'ordinateur et les cellulaires au m�me r�seau Wi-Fi. Si Windows demande une autorisation de pare-feu, autoriser Python sur le r�seau priv� utilis� pour le jeu.
2. Dans un second terminal, lancer `ipconfig` et relever l'adresse IPv4 de la carte Wi-Fi. Sur l'ordinateur, ouvrir `http://ADRESSE-IPV4:8000/` en rempla�ant `ADRESSE-IPV4` par cette adresse. Choisir le texte et cliquer sur **Projeter le QR**.
3. Scanner un QR avec un cellulaire sur le r�seau avant la partie. Si le r�seau isole les appareils les uns des autres, utiliser un r�seau qui permet aux cellulaires de joindre l'ordinateur, par exemple un point d'acc�s test� � l'avance.
4. Pour projeter les r�sultats, ouvrir [la page organisateur](http://127.0.0.1:8000/resultats) sur l'ordinateur qui ex�cute le serveur. Cliquer sur **Actualiser les r�sultats** pour afficher les nouvelles r�ponses. Les propositions identiques � la casse et aux espaces pr�s sont regroup�es, puis tri�es par nombre d'�quipes.

## Tables des mati�res et donn�es

- Remplacer les cinq listes de chapitres du tableau `documents` dans `index.html`, puis passer `demonstration` � `false`. Les cinq liens `/?texte=1` � `/?texte=5` servent de cibles pour les QR. Le site affiche des num�ros de texte pour garder les titres � deviner.
- Les noms d'�quipe et les hypoth�ses sont enregistr�s dans `reponses.sqlite3`. La page de r�sultats et son API renvoient uniquement les hypoth�ses et les num�ros de texte. Le fichier SQLite est exclu de Git et ne peut pas �tre t�l�charg� depuis le serveur.
- Pour une partie d'essai ou une nouvelle partie, ex�cuter `py -3 serveur.py --base essai.sqlite3` avec un nom de fichier diff�rent. Relancer avec le m�me fichier permet de retrouver les r�ponses d�j� enregistr�es.
- Une �quipe dispose d'une r�ponse par texte. Renvoyer la m�me hypoth�se confirme l'enregistrement sans cr�er de doublon.
