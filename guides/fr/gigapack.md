# GigaPack : l'installer, y jouer, le modifier

> [English](../en/gigapack.md) · [hrvatski](../hr/gigapack.md) · [español](../es/gigapack.md) · [português](../pt/gigapack.md) · **français**

GigaPack by MatoZanato est un monde prêt pour **Football Life 2027** : 317 ligues et 5 239 clubs,
avec leurs maillots, blasons, logos et tableaux de score. Il entre dans le jeu avec **FL Mod
Studio**. Tout ce qu'il vous faut est sur cette page, dans l'ordre. **Lisez chaque étape jusqu'au
bout avant de cliquer.** Si vous voyez autre chose que **Vous devez voir**, arrêtez-vous et regardez
[7. Erreurs les plus fréquentes](#7-erreurs-les-plus-fréquentes).

> **Les trois règles les plus souvent oubliées :**
> 1. **Ne décompressez pas GigaPack.** Mod Studio lit le zip lui-même.
> 2. **Lancez une NOUVELLE Master League** (New game). Continue sur une ancienne carrière ne reçoit
>    jamais les nouvelles ligues.
> 3. **Lancez le jeu avec le bouton vert Lancer le jeu de Mod Studio** (ou le launcher de FL27), pas
>    par un double-clic sur `FL_2027.exe`.

## 1. Ce qu'il vous faut

- **Football Life 2027 avec la mise à jour 1.2**, sous Windows. Lancez-le une fois jusqu'au menu
  principal, puis fermez-le. (Mod Studio 0.4.1 a été testé sur 1.2.) GigaPack est pour FL27
  seulement, pas pour Football Life 2026.
- **Place libre :** le zip fait environ 6,3 Go, et une fois installé le monde prend environ 7,5 Go
  de plus sur le disque du jeu. Gardez au moins 15 Go libres dessus.
- **Deux téléchargements** (gratuits tous les deux) :

| Fichier | Lien | md5 |
|---|---|---|
| FL Mod Studio 0.4.1 | [Version sur GitHub](https://github.com/Matozanato/FootballLife-new-leagues/releases/tag/modstudio-0.4.1) (`FL26ModStudio-0.4.1.zip`) | `d65f0bf516d9086fe703e92e0ca387a0` |
| GigaPack 1.0 | [MediaFire](https://www.mediafire.com/file/f6vthj3k0i0gers/GigaPack-1.0.zip/file) | `bbe4637e1bf1e7e49400869fcdb812d1` |

Les seuls téléchargements officiels sont ceux-ci et le post GigaPack sur notre
[Discord](https://discord.gg/StQqtk3G3M). Si vous avez payé GigaPack, on vous a arnaqué.

**Le téléchargement est-il complet ?** Clic droit sur `GigaPack-1.0.zip` → **Propriétés** : la
taille doit être d'environ **6,28 Go** (6 750 536 745 octets). Moins veut dire que le
téléchargement s'est arrêté : téléchargez-le à nouveau. Pour être sûr, ouvrez l'**Invite de
commandes** (Command Prompt) dans le dossier du zip et tapez
`certutil -hashfile GigaPack-1.0.zip MD5` : il doit afficher `bbe4637e1bf1e7e49400869fcdb812d1`.

## 2. Installer Mod Studio

1. Fermez le jeu et son launcher.
2. Clic droit sur `FL26ModStudio-0.4.1.zip` → **Extraire tout...** → **Extraire**, dans un dossier à
   part (par exemple `Documents\FL26 Mod Studio`). Ce zip-là (Mod Studio), on le décompresse ;
   GigaPack, non.
3. Ouvrez ce dossier et double-cliquez sur `FL26ModStudio.exe`. Ne le lancez pas depuis l'intérieur
   du zip et ne sortez pas `FL26ModStudio.exe` de son dossier (`_internal` et `pack` doivent rester à
   côté).
4. Si Windows dit « Windows a protégé votre ordinateur » : **Informations complémentaires** →
   **Exécuter quand même**.

**Vous devez voir :** la fenêtre de Mod Studio s'ouvre.

**Dites à Mod Studio où est votre jeu :**

1. **5. Réglages** → **Parcourir...**.
2. Choisissez le dossier qui contient `FL_2027.exe` (le dossier principal du jeu, pas `SiderAddons`
   ni un dossier à l'intérieur) → **Utiliser ce dossier**.
3. La première fois, Mod Studio décompresse les tables du jeu : une minute ou deux. Attendez.

**Vous devez voir :** une ligne verte `Trouvé : FL_2027.exe, Sider dans ..., sider.ini.` Si vous
voyez à la place une liste avec des • devant, elle dit ce qui ne va pas avec ce dossier : vous avez
sans doute choisi le mauvais.

## 3. Installer GigaPack

1. **1. Accueil** → **Importer un zip de monde**.
2. Choisissez `GigaPack-1.0.zip` (le zip lui-même, tel que téléchargé) → **Installer le monde**.
3. Vous aviez une bêta de GigaPack ? Il demande s'il doit la remplacer : **Oui** (vos sauvegardes ne
   sont pas touchées).
4. **Attendez.** C'est un grand monde : ça prend un moment, et la fenêtre de Mod Studio peut ne plus
   répondre un instant. **Ne la fermez pas**, elle finit toute seule.

**Vous devez voir :** `✓ Prêt à jouer : appuyez sur Lancer le jeu et lancez une nouvelle Master
League`, et une fenêtre **Prêt à jouer** avec une liste de coches. Pas besoin de Build. S'il dit
**Presque prêt**, il liste ce qu'il faut corriger : faites ce qu'il dit.

Mod Studio peut aussi vous montrer ces étapes : **Aide** → **Installer un Modpack, étape par étape**.

## 4. Jouer

1. Cliquez sur le bouton vert **Lancer le jeu** en haut à droite de Mod Studio. Attendez le menu du
   jeu.
2. **Master League** → **New game** (pas Continue).
3. Dans **Select Team**, faites défiler : les nouvelles ligues sont sous leurs pays. Choisissez un
   club et jouez.

Une nouvelle carrière met environ une minute de plus à démarrer que dans le jeu sans mods, et
chaque jour quelques secondes de plus. C'est normal avec 317 ligues.

## 5. Modifier GigaPack (ligues, clubs, joueurs, maillots)

GigaPack arrive prêt : vous le rendez d'abord modifiable. Ensuite vous le changez et le construisez
de nouveau. **Faites-le dans cet ordre** : ce que vous changez avant l'étape 3 n'est pas gardé.

1. **Fermez le jeu.**
2. **2. Mon monde** : la carte de GigaPack doit être verte (dans le jeu). Sinon, cliquez sur
   **Activer** sur sa carte.
3. **Le rendre modifiable...** en haut de **2. Mon monde** → **Oui**. Mod Studio copie d'abord tout
   le monde (il faut donc à peu près autant de place libre en plus), puis vous pouvez le modifier.
4. Faites vos changements dans les onglets de **2. Mon monde** :
   - **Ligues** : retirez une ligue (choisissez-la → **Retirer** ; plusieurs à la fois : **Plus → Nom
     du monde et fichier...**, choisissez-les avec Ctrl+clic, puis **Retirer**), ajoutez-en une ou
     modifiez-en une (**Modifier la ligue...**).
   - **Clubs** : choisissez la ligue, puis **Modifier le club** (nom, blason, portrait de
     l'entraîneur, stade).
   - **Joueurs** : la **Note** et le **Nom** d'un joueur ; **Recruter des joueurs...** et
     **Transférer vers...** déplacent des joueurs d'un club à l'autre.
   - **Maillots** et **Stades**.

   Rien de tout cela n'est encore dans le jeu.
5. Onglet **Construction** → **Construire et installer**. Un monde aussi grand prend quelques
   minutes : attendez qu'il dise que c'est fini. Seulement alors vos changements sont dans le jeu.
6. **Lancer le jeu** → **Master League** → **New game**. Une carrière sauvegardée avant garde le
   monde avec lequel elle a commencé.

Mod Studio peut aussi vous montrer ces étapes : **Aide** → **Modifier un Modpack, étape par étape**.

**Vous avez changé d'avis ?** **4. Outils → Points de restauration** a GigaPack tel qu'il est
arrivé : **Restaurer cette copie** en refait le monde prêt.

Chaque page et option en détail : [guide d'utilisation](mod-studio-guide.md).

## 6. Mises à jour, un autre monde, le jeu sans mods

- **Un nouveau Mod Studio :** **Aide → Rechercher des mises à jour...** → **Télécharger et
  installer**. Puis **1. Accueil → Installer maintenant**.
- **Une nouvelle version de GigaPack :** faites [3. Installer GigaPack](#3-installer-gigapack) avec
  le nouveau zip. Il demande s'il remplace l'ancien : **Oui**. Puis une **nouvelle** Master League.
- **Un autre monde dans le jeu :** chaque monde est une carte dans **2. Mon monde** ; la verte est
  dans le jeu. **Activer** sur une autre carte met ce monde-là dans le jeu. Chaque monde garde ses
  carrières.
- **Revenir au jeu sans mods :** **Jeu** → **Remettre Sider comme avant Mod Studio...** Rien n'est
  supprimé. Vos carrières restent avec le monde où elles ont été faites.

## 7. Erreurs les plus fréquentes

| Ce qui s'est passé | Que faire |
|---|---|
| Vous avez décompressé GigaPack et copié ses dossiers dans le jeu | Supprimez les dossiers que vous avez décompressés et copiés (Mod Studio ne les connaît pas), gardez `GigaPack-1.0.zip` et faites [3. Installer GigaPack](#3-installer-gigapack). Pas sûr de ce que vous avez copié où ? Ouvrez un ticket (section 8) avant de supprimer quoi que ce soit. |
| Pas de nouvelles ligues dans Select Team | Vous avez continué une ancienne carrière. Lancez une **nouvelle** Master League (**New game**). Une carrière commencée avant GigaPack (ou sur une bêta de GigaPack) ne reçoit jamais les nouvelles ligues. |
| Vous avez double-cliqué sur `FL_2027.exe` | Fermez le jeu et lancez-le avec le bouton vert **Lancer le jeu** de Mod Studio (ou le launcher de FL27). |
| `... n'est ni un zip de monde, ni un paquet de ligues, ni la NewLife Database` | Vous avez choisi le mauvais fichier, ou le zip est abîmé. Vérifiez sa taille et son md5 ([1. Ce qu'il vous faut](#1-ce-quil-vous-faut)) et retéléchargez-le s'ils ne correspondent pas. |
| `Pas assez de place pour la copie de ...` | Libérez de la place sur le disque qu'il nomme, puis réessayez. |
| `Il n'y a pas de sider.ini dans SiderAddons.` | Mod Studio regarde le mauvais dossier. Dans **5. Réglages**, choisissez le dossier avec `FL_2027.exe` ([2. Installer Mod Studio](#2-installer-mod-studio)). |
| La fenêtre de Mod Studio ne répond plus pendant l'installation | Ne la fermez pas. Un monde aussi grand prend du temps ; elle continue toute seule. |
| Vos changements ne sont pas dans le jeu | Avez-vous cliqué d'abord sur **Le rendre modifiable...** et à la fin sur **Construire et installer** ? Puis une **nouvelle** Master League ([5. Modifier GigaPack](#5-modifier-gigapack-ligues-clubs-joueurs-maillots)). |
| **1. Accueil** dit qu'un autre mod ou une DLL a arrêté un de nos modules | Faites ce qu'il dit : il nomme le module ou la DLL (par exemple `dinput8.dll`) et ce qu'il faut sortir du dossier du jeu. |
| Le jeu plante au démarrage | Lancez-le encore une fois avec **Lancer le jeu**. S'il plante toujours : **Jeu** → **Lancer le jeu sans mods (mode sans échec)...** pour voir si le jeu lui-même marche, puis ouvrez un ticket (section 8). |
| Votre ancienne carrière (d'avant GigaPack) a disparu | Elle est gardée avec le monde où elle a été faite : **2. Mon monde** → **Activer** sur la carte de ce monde la ramène. |

## 8. Toujours bloqué ?

1. Dans Mod Studio : **4. Outils → Diagnostic → Lancer les vérifications → Copier un rapport.**
2. Sur notre [Discord](https://discord.gg/StQqtk3G3M) : **#support** → **Open a support ticket**
   dans le message épinglé. Envoyez le rapport, une capture d'écran, `sider.log` et `sider.ini` (le
   menu **Jeu** ouvre les deux). Lisez d'abord le message épinglé : la plupart des réponses y sont.

Ce que GigaPack ne fait pas encore, ses problèmes connus, ce qui a été testé et qui l'a fait :
[GigaPack : détails et crédits](../../docs/gigapack.md) (en anglais).
