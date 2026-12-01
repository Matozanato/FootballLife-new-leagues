# FL Mod Studio 0.4.1 — démarrage rapide (FL26 et FL27)

> [English](../en/quick-start-0.4.1.md) · [hrvatski](../hr/quick-start-0.4.1.md) · [español](../es/quick-start-0.4.1.md) · [português](../pt/quick-start-0.4.1.md) · **français**

Tout ce qu'il faut pour commencer avec 0.4.1, dans l'ordre. 0.4.1 est une mise à jour de
corrections de 0.4.0. Chaque page et option en détail se trouve dans le
[guide d'utilisation](mod-studio-guide.md) ; un zip de monde prêt est dans
[Installer un pack prêt](install-a-pack.md). Vous venez de 0.3.0 ou d'avant ? Lisez aussi le
[démarrage rapide de 0.4.0](quick-start-0.4.0.md).

## 1. Avant de mettre à jour

- **Gardez une copie de votre dossier de sauvegardes et de votre ancien dossier Mod Studio**,
  comme toujours.
- **Après la mise à jour, réinstallez les modules : 1. Accueil → Installer maintenant.** Beaucoup
  de corrections sont dans nos modules dans le jeu.
- **FL27 : les sauvegardes League mode et Cup mode faites avec 0.4.0 ne se chargent pas dans
  0.4.1.** Recommencez la ligue ou la coupe. **Les carrières Master League ne sont pas touchées.**
- **Une carrière en cours garde ce que contient sa sauvegarde.** Les nouvelles ligues, coupes et
  clubs d'un monde mis à jour n'arrivent que dans une nouvelle Master League.
- **Football Life 2027 : mise à jour 1.2.** 0.4.1 a été testé sur FL27 avec la mise à jour 1.2.

## 2. Obtenir 0.4.1

**Vous avez 0.4.0 ou 0.3.0 :** **Aide → Rechercher des mises à jour...** → **Télécharger et
installer**. Mod Studio se ferme, met les nouveaux fichiers dans son dossier et redémarre.

**Première fois, ou à la main :** téléchargez `FL26ModStudio-0.4.1.zip` depuis la
[dernière version](https://github.com/Matozanato/FootballLife-new-leagues/releases/latest)
(md5 `d65f0bf516d9086fe703e92e0ca387a0`) et décompressez-le dans un dossier à part (par exemple
`Documents\FL26 Mod Studio`). Ne le lancez pas depuis l'intérieur du zip, et gardez `_internal` et
`pack` à côté de `FL26ModStudio.exe`. Double-cliquez sur `FL26ModStudio.exe`. Si Windows dit
« Windows a protégé votre ordinateur » (Windows protected your PC) : **Informations
complémentaires** (More info) → **Exécuter quand même** (Run anyway). Vos réglages, mondes et
recettes sont dans `%APPDATA%\FL26ModStudio` : ils restent.

**Choisir le jeu :** **5. Réglages → Parcourir...** → le dossier avec `FL_2026.exe` (FL26) ou
`FL_2027.exe` (FL27), pas `SiderAddons` → **Utiliser ce dossier**. La première fois, Mod Studio
décompresse les tables du jeu : une minute ou deux, attendez.

## 3. Votre monde après la mise à jour

1. **1. Accueil → Installer maintenant** (les modules de 0.4.1).
2. Un monde que vous construisez vous-même : **2. Mon monde → Construire et installer** une fois.
   Les corrections du Build arrivent dans votre monde à son prochain Build.
3. Chargez votre carrière et continuez à jouer (FL27 League mode et Cup mode : recommencez,
   section 1).

Un monde prêt venu d'un zip (GigaPack, un Modpack) n'a pas besoin de Build. Quand son auteur vous
donne une nouvelle version, installez le nouveau zip comme la première fois (section 4).

## 4. GigaPack (Football Life 2027)

GigaPack by MatoZanato 1.0 est un monde prêt pour **Football Life 2027** : 317 ligues et 5 239
clubs, en un seul zip, installé par Mod Studio, sans Build. Téléchargements, md5, ce qu'il ne fait
pas encore et les problèmes connus : [GigaPack](../../docs/gigapack.md) (en anglais).

En bref (FL27 avec la mise à jour 1.2 ; fermez d'abord le jeu et son launcher) :

1. Mod Studio 0.4.1, et le dossier du jeu avec `FL_2027.exe` (section 2).
2. Ne décompressez pas GigaPack. **1. Accueil → Importer un zip de monde** → choisissez
   `GigaPack-1.0.zip` → **Installer le monde**. Attendez **Prêt à jouer**. S'il dit **Presque
   prêt**, il liste ce qu'il faut corriger.
3. Le bouton vert **Lancer le jeu** dans Mod Studio (ou le launcher de FL27, pas `FL_2027.exe`
   directement) → **Master League** → **New game**. Seule une nouvelle Master League reçoit les
   nouvelles ligues.

Quelque chose ne va pas ? [Erreurs les plus fréquentes avec GigaPack](../../docs/gigapack.md#most-common-mistakes) (en anglais) : zip décompressé, une ancienne carrière, le mauvais dossier, un téléchargement incomplet.

## 5. Nouveautés de 0.4.1, et où les trouver

| Quoi | Où |
|---|---|
| FL27 : les sauvegardes League mode et Cup mode se chargent de nouveau (recommencez-les après la mise à jour) | — |
| La page Ligues trouve aussi les ligues par pays, et chaque continent s'ouvre et se ferme seul | **2. Mon monde → Ligues**, le champ **Chercher des ligues ou des pays** |
| CONMEBOL : **Attribuer automatiquement les places de qualification** (les places de la Colombie viennent de toute la saison) | **2. Mon monde → Coupes → Continental → CONMEBOL → Qualifications** |
| Le module d'un autre mod qui arrête un des nôtres est nommé, avec ce qu'il faut faire | **1. Accueil** et **4. Outils → Diagnostic** ; activez ou coupez les modules dans **4. Outils → Modules Lua** |
| La vérification « prêt » nomme un pack de chaussures ou de gants placé sous un monde | **1. Accueil** |

Et beaucoup de corrections de ce que vous nous avez signalé : l'équipe du mois dans un grand monde,
des attaquants sur le banc d'un nouveau club, les maillots (Kit Server, Slotkits, vos propres
maillots), les ligues divisées, les visages de tous les nouveaux joueurs, et plus. Tout, avec qui
l'a signalé : [changelog 0.4.1](../../docs/changelog/changelog-0.4.1.md) (en anglais).

## 6. Quelque chose ne va pas ?

1. **4. Outils → Diagnostic → Lancer les vérifications → Copier un rapport.**
2. Sur notre [Discord](https://discord.gg/StQqtk3G3M) : **#support** → **Open a support ticket**
   dans le message épinglé, avec le rapport, une capture d'écran, `sider.log` et `sider.ini` (le
   menu **Jeu** ouvre les deux).

Problèmes connus : [problèmes connus](../../docs/known-issues.md#open-in-mod-studio-041-2026-11-28) ·
ce qui a changé : [changelog 0.4.1](../../docs/changelog/changelog-0.4.1.md) ·
questions fréquentes : [FAQ](../../docs/faq.md)
