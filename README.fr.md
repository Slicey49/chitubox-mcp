# CHITUBOX MCP

[English](README.md) · [Français](README.fr.md)

[![CHITUBOX MCP on Glama](https://glama.ai/mcp/servers/Slicey49/chitubox-mcp/badges/score.svg)](https://glama.ai/mcp/servers/Slicey49/chitubox-mcp)

**Demandez à votre assistant IA de préparer une impression résine.** Ce serveur MCP indépendant pour Windows analyse un STL local, l’incline, ajoute des supports et un socle, puis peut ouvrir le résultat dans CHITUBOX ou le trancher en SL1 ou CTB. Vos fichiers restent sur votre PC.

![Une tour d’échecs en STL avant et après prepare_resin : inclinée, avec 33 supports, des renforts et un socle](docs/before-after.png)

*Résultat réel de `prepare_resin` sur une petite tour : 33 contacts, 22 renforts, maillage fermé. Image de synthèse, pièce non imprimée.*

> **Expérimental** — Les supports sont fusionnés dans un nouveau STL. Vérifiez chaque couche avant impression. Le tranchage optionnel exige un profil explicite. Aucun pilotage de l’imprimante.

## Installation

Prérequis sous Windows x64 : [Python 3.13 x64](https://www.python.org/downloads/windows/), [CHITUBOX](https://www.chitubox.com/) et [Codex CLI](https://developers.openai.com/codex/cli/), ou [un autre client MCP](#autres-clients-mcp).

1. Téléchargez et décompressez le [ZIP](https://github.com/Slicey49/chitubox-mcp/archive/refs/heads/main.zip).
2. Ouvrez PowerShell dans le dossier contenant `install.ps1`.
3. Exécutez ces commandes

```powershell
python --version
codex --version
.\install.ps1 -WithSlicing
codex mcp get chitubox
```

Relancez Codex et demandez-lui d’appeler `chitubox.status`. Résultat attendu `installed: true`.

Pour des emplacements personnalisés, adaptez les deux chemins ci-dessous.

```powershell
.\install.ps1 -WithSlicing -Python 'C:\Python313\python.exe' -Chitubox 'D:\CHITUBOX\CHITUBOX.exe'
```

Si Windows bloque le script téléchargé, vérifiez son contenu avant de lancer `Unblock-File .\install.ps1`. Le programme installe un serveur stdio pour votre compte et remplace toute entrée Codex nommée `chitubox`.

### Autres clients MCP

Le serveur utilise le protocole MCP standard via stdio, Codex n’est donc pas obligatoire. L’option `-NoCodex` évite son enregistrement.

```powershell
.\install.ps1 -WithSlicing -NoCodex
```

L’installation se termine en affichant un bloc `mcpServers`. Ajoutez-le à la configuration de votre client, par exemple `%APPDATA%\Claude\claude_desktop_config.json` pour Claude Desktop, puis relancez-le. Seul Codex a été utilisé en pratique. Si vous essayez un autre client, [dites-nous ce que ça donne](https://github.com/Slicey49/chitubox-mcp/issues).

## Premier essai

> Analyse C:\Models\mini.stl. Prépare des supports depuis le plateau uniquement. Incline de −18° en X et de 8° en Y, puis tourne de 90° en Z. Utilise des pointes de 0,45 mm espacées de 3,5 mm. Vérifie le volume de 140 × 80 × 160 mm et ouvre le résultat dans CHITUBOX.

Remplacez les dimensions par celles de votre machine. L’original est conservé. Le résultat apparaît dans le même dossier sous le nom `mini_supported_<id>.stl`.

## Outils

| MCP | Fonction |
|---|---|
| `slice_resin` | Trancher un STL préparé en SL1 ou CTB v3/v4 |
| `status` | Vérifier le chemin de l’exécutable |
| `inspect_stl` | Mesurer les dimensions et le volume géométrique, vérifier les normales et la fermeture |
| `prepare_resin` | Orienter, surélever, ajouter les supports et contrôler le maillage exporté |
| `open_stl` | Demander l’ouverture sans confirmer le contenu de la fenêtre |

Exemple de paramètres pour `prepare_resin`

```json
{
  "path": "C:/Models/mini.stl",
  "tilt_x": -18,
  "tilt_y": 8,
  "yaw": 90,
  "spacing_mm": 3.5,
  "tip_mm": 0.45,
  "lift_mm": 6,
  "plate_only": true,
  "build_mm": [
    140,
    80,
    160
  ],
  "launch": true
}
```

Utilisez des STL locaux de confiance en mm, de 250 Mo maximum et de 400 mm par axe après rotation. Les angles sont en degrés dans l’ordre X, Y, Z. Espacement de 2 à 10 mm, diamètre de pointe de 0,25 à 1 mm et élévation de 4 à 20 mm. Par défaut, yaw vaut 0°, launch vaut false et le volume machine n’est pas contrôlé.

## Tranchage automatique

L’option `-WithSlicing` télécharge les archives officielles Windows x64 de [PrusaSlicer 2.9.8](https://github.com/prusa3d/PrusaSlicer/releases/tag/version_2.9.8) et [UVtools 7.2.3](https://github.com/sn4k3/UVtools/releases/tag/v7.2.3) et vérifie les empreintes SHA-256 avant extraction. Omettez ce paramètre pour une installation légère. Relancez Codex et vérifiez les deux chemins dans `status`. Le tranchage s’exécute localement en dehors de l’interface CHITUBOX.

1. Utilisez le résultat de `prepare_resin` ou un STL déjà supporté en un seul volume. Aucun support ni socle supplémentaire ne sera ajouté.
2. Copiez [demo.json](demo.json) et remplacez toutes les valeurs par les réglages validés de votre machine et de votre résine. **N’imprimez jamais avec ce profil fictif.** Utilisez les axes XY en mode paysage, les dimensions en mm, la résolution en pixels, les expositions en secondes et les vitesses en mm/min. Réglez les deux paramètres de miroir selon votre écran.
3. Passez à `slice_resin` le chemin absolu du STL dans `path` et les objets JSON comme arguments. Avec `profile` seul, PrusaSlicer produit un SL1 avec ses propres couches de transition. Ajoutez `ctb` pour convertir avec UVtools, en choisissant explicitement la version 3 ou 4. Le résultat porte un nom unique à côté de la source.

> Prépare mon STL puis appelle slice_resin sur le résultat supporté avec les paramètres profile et ctb de mon JSON validé. Indique le nombre de couches et les réglages relus. N’envoie rien à l’imprimante.

Le serveur contrôle l’intégrité de l’archive, la taille des images et le nombre de couches. Pour le CTB, il relit la version, la résolution, la hauteur de couche, les expositions, le nombre de couches de base et les réglages fournis de levage et de retour. Les temporisations et les mouvements à plusieurs vitesses ne sont pas configurés. Si votre imprimante les exige ou utilise un autre format, n’imprimez pas le résultat. Inspectez le fichier dans UVtools. Aucune impression physique n’a été validée.

## Avant le tranchage

Le calcul échantillonne les minima locaux et les faces orientées vers le bas. Des îlots peuvent subsister. Le compteur skipped indique les candidats rejetés. Avec plate_only réglé sur false, des piliers peuvent partir de la pièce, y compris à l’intérieur. Vérifiez les accès, les alésages, le drainage, les effets de ventouse, les marges et le profil de résine. Évitez une seconde génération automatique de supports. En cas d’échec, réparez l’original ou ajustez les angles et l’espacement.

## Test et maintenance

Lancez le test local sur un cube sans ouvrir CHITUBOX.

Omettez `--slice` si vous n’avez pas installé les moteurs.

```powershell
& "$env:LOCALAPPDATA\chitubox-mcp\runtime\Scripts\python.exe" .\test_stdio.py --slice
```

Pour mettre à jour, relancez le script depuis la nouvelle archive. Pour désactiver le serveur, utilisez `codex mcp remove chitubox`. Les fichiers locaux restent dans `%LOCALAPPDATA%\chitubox-mcp`.

Projet indépendant utilisant la [CHITUBOX CLI](https://docs.chitubox.com/en-US/chitubox/latest/developer-reference).

## Fiche Glama

Découvrez le serveur et consultez ses notes sur la [page CHITUBOX MCP de Glama](https://glama.ai/mcp/servers/Slicey49/chitubox-mcp). Le serveur a besoin de Windows et de vos fichiers locaux : il s’exécute donc sur votre PC, pas en ligne.

## Vos retours

Votre imprimante, votre résine et vos supports ratés nous intéressent. Ouvrez une [issue](https://github.com/Slicey49/chitubox-mcp/issues) avec les réglages utilisés. Si le projet vous aide, une étoile aide les autres à le trouver.

## Licence

Le code original de CHITUBOX MCP dans ce dépôt est distribué sous [licence MIT](LICENSE). CHITUBOX, PrusaSlicer, UVtools et les dépendances Python sont des logiciels tiers distincts qui restent soumis à leurs propres licences et conditions. Ce dépôt ne modifie pas leurs licences.
